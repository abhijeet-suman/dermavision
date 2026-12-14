"""Grounded Medical Knowledge Retrieval (RAG) Service for DermaVision.

Indexes verified medical records from SQLite (DermNet NZ, NHS, AAD, MedlinePlus,
Healthline, Medical News Today) into category-tagged chunks and retrieves
relevant context for Treatment & Care and Natural Remedies queries.

If `LLM_API_KEY` is configured in `backend/.env`, retrieved chunks are passed
to the configured OpenAI-compatible LLM with strict medical safety guardrails.
If `LLM_API_KEY` is not configured, the service returns the grounded retrieved
evidence directly and clearly reports `llm_configured: false`.
"""

import json
import re
from typing import Any, Dict, List, Optional

import httpx
from sqlalchemy.orm import Session

from ..core.config import settings
from ..models.db_models import DiseaseInformation
from .skin_classifier_service import URGENT_PATTERNS

CRITICAL_SAFETY_CONDITIONS: List[Dict[str, Any]] = [
    {
        "name": "Cellulitis",
        "aliases": ["cellulitis"],
        "safety_level": "prompt_medical_evaluation",
        "message": (
            "Home or natural remedies are NOT appropriate for Cellulitis. "
            "Bacterial skin infections require prompt evaluation by a healthcare professional."
        ),
    },
    {
        "name": "Herpes Zoster (Shingles)",
        "aliases": ["herpes zoster", "shingles", "varicella zoster", "herpes zoster (shingles) + varicella zoster"],
        "safety_level": "prompt_medical_evaluation",
        "message": (
            "Home or natural remedies are NOT appropriate as treatment for Herpes Zoster (Shingles). "
            "Prompt medical evaluation is recommended."
        ),
    },
    {
        "name": "Kaposi Sarcoma",
        "aliases": ["kaposi sarcoma"],
        "safety_level": "cancer_or_precancerous",
        "message": (
            "Home or natural remedies are NOT appropriate for Kaposi Sarcoma. "
            "Prompt evaluation by a qualified dermatologist or oncologist is required."
        ),
    },
    {
        "name": "Mycosis Fungoides",
        "aliases": ["mycosis fungoides"],
        "safety_level": "cancer_or_precancerous",
        "message": (
            "Home or natural remedies are NOT appropriate for Mycosis Fungoides. "
            "Prompt evaluation by a qualified dermatologist is required."
        ),
    },
    {
        "name": "Pemphigus vulgaris",
        "aliases": ["pemphigus vulgaris", "pemphigus"],
        "safety_level": "prompt_medical_evaluation",
        "message": (
            "Home or natural remedies are NOT appropriate for Pemphigus vulgaris. "
            "Autoimmune blistering conditions require prompt professional medical care."
        ),
    },
    {
        "name": "Diabetic Wounds",
        "aliases": ["diabetic wounds", "diabetic ulcer", "diabetic foot ulcer"],
        "safety_level": "prompt_medical_evaluation",
        "message": (
            "Home or natural remedies are NOT appropriate for Diabetic Wounds. "
            "Please seek prompt professional wound care evaluation."
        ),
    },
    {
        "name": "Pressure Wounds",
        "aliases": ["pressure wounds", "pressure ulcer", "bedsore"],
        "safety_level": "professional_medical_evaluation",
        "message": (
            "Home or natural remedies are NOT appropriate for Pressure Wounds. "
            "Professional medical wound assessment is recommended."
        ),
    },
    {
        "name": "Venous / Surgical Wounds & Burns",
        "aliases": ["venous wounds", "surgical wounds", "burns"],
        "safety_level": "professional_medical_evaluation",
        "message": (
            "Home or natural remedies are NOT appropriate as treatment for open, surgical, or burn wounds. "
            "Please seek professional medical evaluation."
        ),
    },
    {
        "name": "Impetigo",
        "aliases": ["impetigo"],
        "safety_level": "prompt_medical_evaluation",
        "message": (
            "Home or natural remedies are NOT appropriate as treatment for Impetigo. "
            "Contagious bacterial skin infections require prompt medical evaluation."
        ),
    },
    {
        "name": "Scabies",
        "aliases": ["scabies", "nodular scabies", "scabies infected", "pustular scabies"],
        "safety_level": "professional_medical_evaluation",
        "message": (
            "Home or natural remedies are NOT appropriate as treatment for Scabies. "
            "A clinician-prescribed antiparasitic treatment is required."
        ),
    },
    {
        "name": "Chickenpox",
        "aliases": ["chickenpox", "varicella", "chickenpox + varicella zoster"],
        "safety_level": "prompt_medical_evaluation",
        "message": (
            "Home or natural remedies are NOT appropriate as treatment for Chickenpox (Varicella). "
            "Consult a healthcare professional, especially if fever, secondary infection, or breathing symptoms occur."
        ),
    },
    {
        "name": "Lupus Erythematosus",
        "aliases": ["lupus erythematosus", "discoid lupus erythematosus", "lupus"],
        "safety_level": "professional_medical_evaluation",
        "message": (
            "Home or natural remedies are NOT appropriate as treatment for Lupus Erythematosus. "
            "Autoimmune skin conditions require professional medical evaluation."
        ),
    },
    {
        "name": "Dermatomyositis",
        "aliases": ["dermatomyositis"],
        "safety_level": "prompt_medical_evaluation",
        "message": (
            "Home or natural remedies are NOT appropriate as treatment for Dermatomyositis. "
            "Prompt evaluation by a qualified physician or dermatologist is required."
        ),
    },
    {
        "name": "Erythema Multiforme",
        "aliases": ["erythema multiforme"],
        "safety_level": "prompt_medical_evaluation",
        "message": (
            "Home or natural remedies are NOT appropriate as treatment for Erythema Multiforme. "
            "Prompt medical evaluation is recommended, especially if mucosal or systemic symptoms occur."
        ),
    },
]

SYSTEM_SAFETY_PROMPT = (
    "You are a medical information assistant for DermaVision. "
    "Answer ONLY using the provided grounded medical sources. "
    "Never prescribe medicines or dosages. "
    "Clearly distinguish over-the-counter options from prescription-only treatments "
    "(such as topical steroids, oral antibiotics, or antifungals) that require a clinician's examination. "
    "Never claim the user definitely has a condition. "
    "For skin cancer, precancerous lesions, or open/infected wounds, NEVER recommend home remedies as treatment; "
    "recommend prompt professional medical evaluation. "
    "If the provided sources do not cover the user's question, state clearly that verified evidence is not available."
)


def _tokenize(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]{2,}", text.lower()))


class GroundedRAGService:
    @property
    def llm_configured(self) -> bool:
        return bool((settings.LLM_API_KEY or "").strip())

    def _build_chunks(self, db: Session, category_filter: Optional[str] = None) -> List[Dict[str, Any]]:
        chunks: List[Dict[str, Any]] = []
        diseases = db.query(DiseaseInformation).all()
        for d in diseases:
            aliases = json.loads(d.aliases_json or "[]")
            symptoms = json.loads(d.common_symptoms_json or "[]")
            warnings = json.loads(d.warning_signs_json or "[]")
            consult = json.loads(d.when_to_consult_json or "[]")

            chunks.append({
                "category": "disease_info",
                "disease": d.name,
                "aliases": aliases,
                "is_cancer_or_precancerous": d.is_cancer_or_precancerous,
                "title": f"{d.name} – Overview",
                "text": f"{d.name} ({', '.join(aliases)}): {d.overview}",
                "source_name": d.source_name,
                "source_url": d.source_url,
                "last_reviewed": d.last_reviewed,
            })

            if symptoms:
                chunks.append({
                    "category": "symptoms",
                    "disease": d.name,
                    "aliases": aliases,
                    "is_cancer_or_precancerous": d.is_cancer_or_precancerous,
                    "title": f"{d.name} – Common Symptoms",
                    "text": f"{d.name} symptoms: {'; '.join(symptoms)}",
                    "source_name": d.source_name,
                    "source_url": d.source_url,
                    "last_reviewed": d.last_reviewed,
                })

            if warnings or consult:
                chunks.append({
                    "category": "safety_precautions",
                    "disease": d.name,
                    "aliases": aliases,
                    "is_cancer_or_precancerous": d.is_cancer_or_precancerous,
                    "title": f"{d.name} – Warning Signs & When to Consult",
                    "text": f"{d.name} warning signs: {'; '.join(warnings)}. When to consult: {'; '.join(consult)}",
                    "source_name": d.source_name,
                    "source_url": d.source_url,
                    "last_reviewed": d.last_reviewed,
                })

            if d.treatment_info:
                t = d.treatment_info
                opts = json.loads(t.general_treatment_options_json or "[]")
                care = json.loads(t.basic_skincare_json or "[]")
                avoid = json.loads(t.things_to_avoid_json or "[]")
                chunks.append({
                    "category": "treatment_care",
                    "disease": d.name,
                    "aliases": aliases,
                    "is_cancer_or_precancerous": d.is_cancer_or_precancerous,
                    "title": f"{d.name} – Treatment & Skin Care",
                    "text": (
                        f"{d.name} general treatment options: {'; '.join(opts)}. "
                        f"Basic skincare: {'; '.join(care)}. Things to avoid: {'; '.join(avoid)}."
                    ),
                    "source_name": t.source_name,
                    "source_url": t.source_url,
                    "last_reviewed": d.last_reviewed,
                })

            for r in d.natural_remedies:
                chunks.append({
                    "category": "natural_remedies",
                    "disease": d.name,
                    "aliases": aliases,
                    "is_cancer_or_precancerous": d.is_cancer_or_precancerous,
                    "title": f"{d.name} – {r.remedy_name}",
                    "text": (
                        f"{d.name} home care ({r.remedy_name}, evidence: {r.evidence_level}, "
                        f"appropriate: {r.is_appropriate}): {r.helps_with}. Usage: {r.general_usage}. "
                        f"Risks: {r.irritation_allergy_risks}. Avoid: {r.who_should_avoid}."
                    ),
                    "source_name": r.source_name,
                    "source_url": r.source_url,
                    "last_reviewed": d.last_reviewed,
                })

        if category_filter:
            chunks = [c for c in chunks if c["category"] == category_filter]
        return chunks

    def retrieve(
        self,
        db: Session,
        query: str,
        category_filter: Optional[str] = None,
        top_k: int = 5,
    ) -> List[Dict[str, Any]]:
        q_tokens = _tokenize(query)
        if not q_tokens:
            return []

        chunks = self._build_chunks(db, category_filter=category_filter)
        scored: List[tuple[float, Dict[str, Any]]] = []
        for ch in chunks:
            doc_tokens = _tokenize(f"{ch['disease']} {' '.join(ch['aliases'])} {ch['text']}")
            overlap = len(q_tokens & doc_tokens)
            if overlap == 0:
                continue
            # Boost exact disease name match
            q_low = query.lower()
            boost = 3.0 if ch["disease"].lower() in q_low or any(a.lower() in q_low for a in ch["aliases"]) else 0.0
            score = overlap / max(1.0, len(q_tokens) ** 0.5) + boost
            scored.append((score, ch))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [item[1] for item in scored[:top_k]]

    def _find_critical_condition(self, db: Session, query: str) -> Optional[Dict[str, Any]]:
        q_low = (query or "").strip().lower()
        if not q_low:
            return None
        critical_rows = (
            db.query(DiseaseInformation)
            .filter(DiseaseInformation.is_cancer_or_precancerous.is_(True))
            .all()
        )
        for d in critical_rows:
            aliases = json.loads(d.aliases_json or "[]")
            candidates = [d.name.lower(), d.slug.lower(), *[str(a).lower() for a in aliases]]
            if any(c and c in q_low for c in candidates):
                return {
                    "name": d.name,
                    "source_name": d.source_name,
                    "source_url": d.source_url,
                    "last_reviewed": d.last_reviewed,
                }
        for entry in CRITICAL_SAFETY_CONDITIONS:
            if any(alias in q_low for alias in entry["aliases"]):
                return {
                    "name": entry["name"],
                    "safety_level": entry["safety_level"],
                    "message": entry["message"],
                    "source_name": None,
                    "source_url": None,
                    "last_reviewed": None,
                }
        for pat in URGENT_PATTERNS:
            if pat in q_low:
                return {"name": query.strip(), "source_name": None, "source_url": None, "last_reviewed": None}
        return None

    async def answer_query(
        self,
        db: Session,
        query: str,
        mode: str = "treatment",
    ) -> Dict[str, Any]:
        if mode == "remedies":
            critical = self._find_critical_condition(db, query)
            if critical is not None:
                citations = []
                if critical.get("source_url"):
                    citations.append({
                        "title": f"{critical['name']} – Medical Evaluation Required",
                        "source_name": critical["source_name"],
                        "source_url": critical["source_url"],
                        "last_reviewed": critical.get("last_reviewed"),
                    })
                return {
                    "found": True,
                    "llm_configured": self.llm_configured,
                    "safety_blocked": True,
                    "safety_level": critical.get("safety_level", "prompt_medical_evaluation"),
                    "answer": critical.get("message") or (
                        f"Home or natural remedies are NOT appropriate for {critical['name']}. "
                        "This condition requires prompt evaluation by a qualified dermatologist or "
                        "healthcare professional. Please do not attempt self-treatment."
                    ),
                    "citations": citations,
                    "retrieved_chunks": [],
                }

        cat_filter = "natural_remedies" if mode == "remedies" else None
        chunks = self.retrieve(db, query=query, category_filter=cat_filter, top_k=5)
        if not chunks and cat_filter:
            chunks = self.retrieve(db, query=query, category_filter=None, top_k=4)

        citations = []
        seen_urls = set()
        for ch in chunks:
            url = ch.get("source_url")
            if url and url not in seen_urls:
                seen_urls.add(url)
                citations.append({
                    "title": ch["title"],
                    "source_name": ch["source_name"],
                    "source_url": url,
                    "last_reviewed": ch.get("last_reviewed"),
                })

        if not chunks:
            return {
                "found": False,
                "llm_configured": self.llm_configured,
                "answer": (
                    "No verified medical sources in the current DermaVision knowledge index matched your query. "
                    "Please try searching a standard condition name (such as Eczema, Acne, Psoriasis, Tinea, or Melanoma) "
                    "or consult a qualified dermatologist."
                ),
                "citations": [],
                "retrieved_chunks": [],
            }

        if not self.llm_configured:
            summary_lines = [f"• **{ch['title']}**: {ch['text']}" for ch in chunks[:3]]
            return {
                "found": True,
                "llm_configured": False,
                "answer": (
                    "Grounded evidence retrieved from verified medical sources "
                    "(configure `LLM_API_KEY` in `backend/.env` for synthesized natural-language answers):\n\n"
                    + "\n".join(summary_lines)
                ),
                "citations": citations,
                "retrieved_chunks": chunks,
            }

        context_block = "\n\n".join(
            f"[{i+1}] {ch['title']} ({ch['source_name']} - {ch['source_url']}):\n{ch['text']}"
            for i, ch in enumerate(chunks)
        )
        user_prompt = (
            f"Mode: {mode}\n"
            f"User Question: {query}\n\n"
            f"Grounded Medical Sources:\n{context_block}\n\n"
            "Provide a clear, structured, patient-friendly answer strictly grounded in the sources above."
        )

        base_url = settings.LLM_BASE_URL.rstrip("/")
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                resp = await client.post(
                    f"{base_url}/chat/completions",
                    headers={"Authorization": f"Bearer {settings.LLM_API_KEY}"},
                    json={
                        "model": settings.LLM_MODEL,
                        "temperature": 0.2,
                        "messages": [
                            {"role": "system", "content": SYSTEM_SAFETY_PROMPT},
                            {"role": "user", "content": user_prompt},
                        ],
                    },
                )
                resp.raise_for_status()
                data = resp.json()
                answer_text = data["choices"][0]["message"]["content"]
        except httpx.HTTPStatusError as exc:
            code = exc.response.status_code
            if code == 401:
                reason = "LLM authentication failed (invalid API key)."
            elif code == 404:
                reason = f"Configured LLM model '{settings.LLM_MODEL}' was not found."
            elif code == 429:
                reason = "LLM rate limit reached (HTTP 429). Please retry shortly."
            else:
                reason = f"LLM service returned HTTP {code}."
            summary_lines = [f"• **{ch['title']}**: {ch['text']}" for ch in chunks[:3]]
            return {
                "found": True,
                "llm_configured": True,
                "answer": f"{reason}\n\nGrounded evidence from verified sources:\n\n" + "\n".join(summary_lines),
                "citations": citations,
                "retrieved_chunks": chunks,
            }
        except (httpx.TimeoutException, httpx.RequestError):
            summary_lines = [f"• **{ch['title']}**: {ch['text']}" for ch in chunks[:3]]
            return {
                "found": True,
                "llm_configured": True,
                "answer": "LLM request timed out or could not connect. Grounded evidence from verified sources:\n\n"
                + "\n".join(summary_lines),
                "citations": citations,
                "retrieved_chunks": chunks,
            }

        return {
            "found": True,
            "llm_configured": True,
            "answer": answer_text,
            "citations": citations,
            "retrieved_chunks": chunks,
        }


rag_service = GroundedRAGService()
