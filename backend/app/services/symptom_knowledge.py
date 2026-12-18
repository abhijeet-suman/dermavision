"""Single-source-of-truth symptom & clinical knowledge loader backed by
backend/app/data/indian_skin_conditions.json.

Builds O(1) in-memory hash maps (by slug, name, alias, category, urgency) and
inverted indexes (symptoms, treatments, natural remedies, full-text) at startup.
"""

from collections import defaultdict
from difflib import SequenceMatcher
import json
from pathlib import Path
import re
import threading
from typing import Any, Dict, List, Optional, Set

STANDARD_YNU_OPTIONS = ["Yes", "No", "Not sure"]

_KB_JSON_PATH = Path(__file__).resolve().parent.parent / "data" / "indian_skin_conditions.json"

_STOPWORDS = {
    "a", "an", "the", "and", "or", "of", "in", "on", "to", "for", "with", "by", "from",
    "is", "are", "was", "were", "be", "been", "as", "at", "that", "this", "it", "its",
    "can", "may", "not", "no", "if", "when", "than", "into", "over", "under", "after",
    "skin", "area", "affected", "possible", "common", "mild", "severe",
}


def _tokenize(text: str) -> List[str]:
    tokens = re.findall(r"[a-z0-9]{2,}", (text or "").lower())
    return [t for t in tokens if t not in _STOPWORDS]


def _normalize_entry(raw: Dict[str, Any]) -> Dict[str, Any]:
    """Normalize a condition from indian_skin_conditions.json into the unified backend schema."""
    slug = str(raw.get("slug") or "").strip().lower()
    name = str(raw.get("name") or "").strip()
    aliases = [str(a).strip() for a in raw.get("aliases", []) if str(a).strip()]
    urgency = raw.get("urgency") or {}
    sources = raw.get("sources") or []
    primary_source = sources[0] if sources and isinstance(sources[0], dict) else {}

    questions: List[Dict[str, Any]] = []
    for q in raw.get("questions", []):
        if isinstance(q, dict) and q.get("id") and q.get("prompt"):
            questions.append({
                "id": str(q["id"]),
                "prompt": str(q["prompt"]),
                "answer_type": str(q.get("answer_type") or "yes_no_unsure"),
                "options": list(q.get("options") or STANDARD_YNU_OPTIONS),
                "is_red_flag": bool(q.get("is_red_flag", False)),
            })

    return {
        "slug": slug,
        "condition_slug": slug,
        "name": name,
        "condition_name": name,
        "aliases": aliases,
        "model_class_labels": [name, *aliases],
        "category": str(raw.get("category") or "Dermatological Condition"),
        "overview": str(raw.get("overview") or raw.get("indian_context") or f"Clinical reference entry for {name}."),
        "indian_context": str(raw.get("indian_context") or ""),
        "common_symptoms": list(raw.get("symptoms") or []),
        "warning_signs": list(urgency.get("red_flags") or []),
        "when_to_consult": list(raw.get("when_to_consult") or urgency.get("red_flags") or []),
        "is_cancer_or_precancerous": bool(raw.get("is_cancer_or_precancerous", False)),
        "urgency": urgency,
        "treatments": raw.get("treatments") or {},
        "natural_remedies": raw.get("natural_remedies") or {},
        "questions": questions,
        "sources": sources,
        "source_name": str(primary_source.get("title") or "Indian Dermatology KB"),
        "source_url": str(primary_source.get("url") or "https://stw.icmr.org.in/"),
        "review_status": str(raw.get("review_status") or "verified_kb"),
        "last_reviewed": str(raw.get("last_updated") or "2026-12-18"),
    }


def _load_kb_entries() -> List[Dict[str, Any]]:
    if not _KB_JSON_PATH.is_file():
        return []
    payload = json.loads(_KB_JSON_PATH.read_text(encoding="utf-8"))
    raw_items = payload.get("conditions", payload) if isinstance(payload, dict) else payload
    if not isinstance(raw_items, list):
        return []
    return [_normalize_entry(item) for item in raw_items if isinstance(item, dict) and item.get("slug") and item.get("name")]


class SkinKnowledgeIndex:
    """In-memory hash maps and inverted index over indian_skin_conditions.json."""

    def __init__(self) -> None:
        self._loaded = False
        self._lock = threading.Lock()
        self.conditions: List[Dict[str, Any]] = []
        self.by_slug: Dict[str, Dict[str, Any]] = {}
        self.by_name: Dict[str, Dict[str, Any]] = {}
        self.by_alias: Dict[str, Dict[str, Any]] = {}
        self.by_category: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        self.by_urgency: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        self.symptom_index: Dict[str, Set[str]] = defaultdict(set)
        self.treatment_index: Dict[str, Set[str]] = defaultdict(set)
        self.remedy_index: Dict[str, Set[str]] = defaultdict(set)
        self.fulltext_index: Dict[str, Dict[str, float]] = defaultdict(dict)

    def _ensure_loaded(self) -> None:
        if self._loaded:
            return
        with self._lock:
            if not self._loaded:
                self.reload()

    def reload(self) -> None:
        self._loaded = True
        self.conditions = _load_kb_entries()
        self.by_slug.clear()
        self.by_name.clear()
        self.by_alias.clear()
        self.by_category.clear()
        self.by_urgency.clear()
        self.symptom_index.clear()
        self.treatment_index.clear()
        self.remedy_index.clear()
        self.fulltext_index.clear()

        for entry in self.conditions:
            slug = entry["slug"]
            self.by_slug[slug] = entry
            self.by_name[entry["name"].lower()] = entry
            self.by_alias[slug] = entry
            self.by_alias[entry["name"].lower()] = entry

            for alias in entry["aliases"]:
                low = alias.lower()
                if low not in self.by_alias:
                    self.by_alias[low] = entry
                self._index_weighted(alias, slug, weight=3.0)

            self.by_category[entry["category"].lower()].append(entry)
            urg_level = str((entry["urgency"] or {}).get("level") or "moderate").lower()
            self.by_urgency[urg_level].append(entry)

            self._index_weighted(entry["name"], slug, weight=3.5)
            self._index_weighted(entry["indian_context"], slug, weight=1.5)

            for sym in entry["common_symptoms"]:
                self._add_tokens(sym, slug, self.symptom_index)
                self._index_weighted(sym, slug, weight=2.0)

            for rf in entry["warning_signs"]:
                self._add_tokens(rf, slug, self.symptom_index)
                self._index_weighted(rf, slug, weight=1.5)

            tr = entry["treatments"]
            for key in ("allopathic", "skincare", "things_to_avoid"):
                for t in tr.get(key, []):
                    self._add_tokens(str(t), slug, self.treatment_index)
                    self._index_weighted(str(t), slug, weight=1.2)

            nr = entry["natural_remedies"]
            for rem in nr.get("remedies", []):
                blob = f"{rem.get('name', '')} {rem.get('system', '')} {rem.get('helps_with', '')} {rem.get('usage', '')}" if isinstance(rem, dict) else str(rem)
                self._add_tokens(blob, slug, self.remedy_index)
                self._index_weighted(blob, slug, weight=1.4)

    @staticmethod
    def _add_tokens(text: str, slug: str, idx: Dict[str, Set[str]]) -> None:
        for tok in _tokenize(text):
            idx[tok].add(slug)

    def _index_weighted(self, text: str, slug: str, weight: float) -> None:
        for tok in _tokenize(text):
            if weight > self.fulltext_index[tok].get(slug, 0.0):
                self.fulltext_index[tok][slug] = weight

    def get(self, label: str) -> Optional[Dict[str, Any]]:
        self._ensure_loaded()
        key = (label or "").strip().lower()
        if not key:
            return None
        return self.by_slug.get(key) or self.by_name.get(key) or self.by_alias.get(key)

    def search_by_symptoms(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        self._ensure_loaded()
        tokens = _tokenize(query)
        if not tokens:
            return []
        scores: Dict[str, int] = defaultdict(int)
        for tok in tokens:
            for slug in self.symptom_index.get(tok, ()):
                scores[slug] += 1
        ranked = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))[:limit]
        return [self.by_slug[slug] for slug, _ in ranked if slug in self.by_slug]

    def search(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        self._ensure_loaded()
        tokens = _tokenize(query)
        if not tokens:
            return []
        scores: Dict[str, float] = defaultdict(float)
        for tok in tokens:
            for slug, w in self.fulltext_index.get(tok, {}).items():
                scores[slug] += w
        ranked = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))[:limit]
        return [self.by_slug[slug] for slug, _ in ranked if slug in self.by_slug]

    def fuzzy_search(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        """Return top-N similar conditions using fuzzy name/alias matching + inverted-index token overlap."""
        self._ensure_loaded()
        q = (query or "").strip().lower()
        if not q:
            return []

        tokens = _tokenize(q)
        token_scores: Dict[str, float] = defaultdict(float)
        for tok in tokens:
            for slug, w in self.fulltext_index.get(tok, {}).items():
                token_scores[slug] += w

        scored: List[tuple[float, Dict[str, Any]]] = []
        for entry in self.conditions:
            slug = entry["slug"]
            name_low = entry["name"].lower()
            candidates = [name_low, *(a.lower() for a in entry.get("aliases", []))]

            best_sim = 0.0
            for cand in candidates:
                if cand == q:
                    best_sim = 1.0
                    break
                if q in cand or cand in q:
                    best_sim = max(best_sim, 0.88)
                else:
                    ratio = SequenceMatcher(None, q, cand).ratio()
                    if ratio > best_sim:
                        best_sim = ratio

            tok_score = token_scores.get(slug, 0.0)
            combined = best_sim * 10.0 + tok_score * 0.4
            if best_sim >= 0.42 or tok_score > 0:
                scored.append((combined, entry))

        scored.sort(key=lambda item: (-item[0], item[1]["name"].lower()))
        return [entry for _, entry in scored[:limit]]


KNOWLEDGE_INDEX = SkinKnowledgeIndex()
_LABEL_INDEX = KNOWLEDGE_INDEX.by_alias


def load_all_conditions() -> List[Dict[str, Any]]:
    """Return all normalized skin conditions loaded from indian_skin_conditions.json."""
    KNOWLEDGE_INDEX._ensure_loaded()
    return KNOWLEDGE_INDEX.conditions


def split_and_normalize_labels(labels: List[str]) -> List[str]:
    """Split combined '+' labels, trim whitespace, and deduplicate case-insensitively."""
    seen: set[str] = set()
    result: List[str] = []
    for raw in labels:
        for part in str(raw or "").split("+"):
            cleaned = part.strip()
            low = cleaned.lower()
            if cleaned and low not in seen:
                seen.add(low)
                result.append(cleaned)
    return result


def get_symptom_knowledge_for_label(label: str) -> Optional[Dict[str, Any]]:
    """Return knowledge entry for a condition name, slug, alias, or '+'-combined label."""
    direct = KNOWLEDGE_INDEX.get(label)
    if direct is not None:
        return direct
    if "+" in (label or ""):
        for part in split_and_normalize_labels([label]):
            found = KNOWLEDGE_INDEX.get(part)
            if found is not None:
                return found
    return None


async def curate_questions_with_llm(
    supported_conditions: List[Dict[str, Any]],
    max_questions: int = 12,
) -> Optional[List[Dict[str, Any]]]:
    """Optionally curate up to `max_questions` grounded questions via configured LLM.

    Returns None when LLM_API_KEY is unset, request fails, or output is invalid.
    """
    import httpx
    from ..core.config import settings

    api_key = (settings.LLM_API_KEY or "").strip()
    if not api_key or not supported_conditions:
        return None

    grounded_items = []
    for cond in supported_conditions:
        for q in cond.get("questions", []):
            grounded_items.append({
                "id": q["id"],
                "condition": cond["condition_name"],
                "prompt": q["prompt"],
                "is_red_flag": bool(q.get("is_red_flag", False)),
            })

    if not grounded_items:
        return None

    base_url = (settings.LLM_BASE_URL or "https://api.openai.com/v1").rstrip("/")
    prompt = (
        "Select and concisely phrase at most 12 patient-friendly yes/no questions from ONLY the "
        "provided grounded items to help distinguish the candidate conditions. "
        "Return a JSON array of objects with keys: id, prompt, is_red_flag.\n\n"
        f"Grounded items:\n{json.dumps(grounded_items)}"
    )

    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.post(
                f"{base_url}/chat/completions",
                headers={"Authorization": f"Bearer {api_key}"},
                json={
                    "model": settings.LLM_MODEL,
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.1,
                },
            )
            resp.raise_for_status()
            content = resp.json()["choices"][0]["message"]["content"]
            parsed = json.loads(content)
            if not isinstance(parsed, list) or not parsed:
                return None
            curated: List[Dict[str, Any]] = []
            for item in parsed[:max_questions]:
                if not isinstance(item, dict) or not item.get("id") or not item.get("prompt"):
                    return None
                curated.append({
                    "id": str(item["id"]),
                    "prompt": str(item["prompt"]).strip(),
                    "answer_type": "yes_no_unsure",
                    "options": STANDARD_YNU_OPTIONS,
                    "is_red_flag": bool(item.get("is_red_flag", False)),
                })
            return curated
    except Exception:
        return None
