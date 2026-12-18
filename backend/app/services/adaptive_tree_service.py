"""Stateless Akinator-style adaptive symptom decision engine.

Uses information gain (entropy reduction) and soft multiplicative evidence
updates over curated condition-symptom knowledge. Relative scores are
visual/symptom alignment weights only, never calibrated medical probabilities.
"""

import math
from typing import Any, Dict, List, Optional, Tuple

from .symptom_knowledge import STANDARD_YNU_OPTIONS, get_symptom_knowledge_for_label

BOOST_FACTOR = 1.6
PENALTY_FACTOR = 0.35
DEFAULT_MAX_QUESTIONS = 15
DEFAULT_MIN_ANSWERS = 5
SEPARATION_THRESHOLD = 0.80
MIN_LEAD_MARGIN = 0.35


def _entropy(weights: List[float]) -> float:
    total = sum(weights)
    if total <= 0:
        return 0.0
    h = 0.0
    for w in weights:
        if w > 0:
            p = w / total
            h -= p * math.log2(p)
    return h


def _normalize(weights: List[float]) -> List[float]:
    total = sum(weights)
    if total <= 0:
        n = len(weights)
        return [1.0 / n for _ in weights] if n else []
    return [w / total for w in weights]


_SITE_KEYWORDS: Dict[str, tuple] = {
    "scalp": ("scalp", "hair loss", "alopecia", "dandruff"),
    "face": ("face", "facial", "cheek", "forehead", "eyelid", "lip", "chin", "nose"),
    "foot": ("foot", "feet", "toe", "toes", "sole", "soles", "between the toes"),
    "hand": ("hand", "hands", "palm", "palms", "finger", "fingers", "wrist"),
    "groin": ("groin", "inner thigh", "genital"),
    "leg": ("leg", "legs", "shin", "calf", "ankle"),
}


_VAGUE_BOILERPLATE = (
    "localized skin changes",
    "texture abnormality",
    "associated with ",
    "characteristic of ",
    "consistent with ",
)


def _is_vague_or_disease_named(text: str, candidate_names: List[str]) -> bool:
    """Return True if text contains vague boilerplate or any candidate disease name."""
    low = (text or "").lower()
    if any(phrase in low for phrase in _VAGUE_BOILERPLATE):
        return True
    for name in candidate_names:
        for part in name.lower().split("+"):
            clean = part.strip()
            if len(clean) >= 4 and clean in low:
                return True
    return False


def _is_question_relevant_for_body_part(q_obj: Dict[str, Any], body_part: Optional[str]) -> bool:
    """Return True if the question is relevant to body_part, or is a red-flag question."""
    if q_obj.get("is_red_flag"):
        return True
    bp = (body_part or "").strip().lower()
    if not bp:
        return True
    prompt = (q_obj.get("prompt") or "").lower()
    if not prompt:
        return False

    selected_sites = {
        site for site, kws in _SITE_KEYWORDS.items() if any(kw in bp for kw in kws)
    }
    mentioned_sites = {
        site for site, kws in _SITE_KEYWORDS.items() if any(kw in prompt for kw in kws)
    }
    if not mentioned_sites or not selected_sites:
        return True
    return bool(mentioned_sites & selected_sites)


def run_adaptive_step(
    candidates: List[Dict[str, Any]],
    answers: List[Dict[str, str]],
    max_questions: int = DEFAULT_MAX_QUESTIONS,
    min_answers: int = DEFAULT_MIN_ANSWERS,
    body_part: Optional[str] = None,
) -> Dict[str, Any]:
    """Compute updated candidate rankings and select the next most informative question."""
    # Deduplicate up to 5 candidates preserving order
    seen_conds: set[str] = set()
    clean_cands: List[Dict[str, Any]] = []
    for c in candidates[:5]:
        cond = str(c.get("condition") or "").strip()
        if not cond or cond.lower() in seen_conds:
            continue
        seen_conds.add(cond.lower())
        score = max(0.0, float(c.get("score") or 0.0))
        entry = get_symptom_knowledge_for_label(cond)
        clean_cands.append({
            "condition": cond,
            "initial_score": score,
            "entry": entry,
            "supported": entry is not None,
        })

    if not clean_cands:
        return {
            "next_question": None,
            "ranked_candidates": [],
            "questions_asked": 0,
            "questions_answered": 0,
            "max_questions": max_questions,
            "is_complete": True,
            "stop_reason": "no_candidates",
            "knowledge_coverage": "insufficient",
            "safety_warnings": [],
            "reported_red_flags": [],
            "candidate_watch_warnings": [],
        }

    raw_scores = [c["initial_score"] for c in clean_cands]
    if sum(raw_scores) <= 0:
        weights = [1.0 / len(clean_cands) for _ in clean_cands]
    else:
        weights = _normalize(raw_scores)

    # Build question pool from supported candidates
    candidate_names = [c["condition"] for c in clean_cands]
    question_pool: Dict[str, Dict[str, Any]] = {}
    cand_question_ids: List[set[str]] = []
    for c in clean_cands:
        qids: set[str] = set()
        if c["entry"] is not None:
            for q in c["entry"]["questions"]:
                qid = q["id"]
                if _is_vague_or_disease_named(q.get("prompt", ""), candidate_names):
                    continue
                qids.add(qid)
                if qid not in question_pool:
                    question_pool[qid] = q
            for s_idx, sym in enumerate(c["entry"].get("common_symptoms", [])[:4]):
                sym_text = sym.strip().rstrip(".")
                if not sym_text or _is_vague_or_disease_named(sym_text, candidate_names):
                    continue
                qid = f"sym_{c['entry'].get('condition_slug', 'cond')}_{s_idx}"
                qids.add(qid)
                if qid not in question_pool:
                    question_pool[qid] = {
                        "id": qid,
                        "prompt": f"Have you noticed {sym_text[0].lower() + sym_text[1:] if len(sym_text) > 1 else sym_text.lower()}?",
                        "answer_type": "yes_no_unsure",
                        "is_red_flag": False,
                    }
        cand_question_ids.append(qids)

    # Track supporting/conflicting evidence & apply soft multiplicative updates
    supporting: List[List[str]] = [[] for _ in clean_cands]
    conflicting: List[List[str]] = [[] for _ in clean_cands]
    asked_ids: set[str] = set()
    answered_count = 0
    reported_red_flags: List[str] = []
    candidate_watch_warnings: List[str] = []
    safety_warnings: List[str] = []

    for c in clean_cands:
        if c["entry"] is not None:
            for w in c["entry"].get("warning_signs", []):
                msg = f"{c['entry']['condition_name']}: {w}"
                if msg not in candidate_watch_warnings:
                    candidate_watch_warnings.append(msg)
                if msg not in safety_warnings:
                    safety_warnings.append(msg)

    for ans_item in answers:
        qid = str(ans_item.get("question_id") or "").strip()
        ans = str(ans_item.get("answer") or "").strip().lower()
        if not qid or qid in asked_ids:
            continue
        asked_ids.add(qid)
        if ans in ("yes", "no"):
            answered_count += 1
        else:
            # Not sure / Skip: neutral, never changes weights
            continue

        q_meta = question_pool.get(qid)
        if q_meta and q_meta.get("is_red_flag") and ans == "yes":
            warn = f"Urgent symptom reported: {q_meta['prompt']}"
            if warn not in reported_red_flags:
                reported_red_flags.append(warn)
            if warn not in safety_warnings:
                safety_warnings.append(warn)

        for idx, c in enumerate(clean_cands):
            if not c["supported"]:
                # Unknown/unsupported candidate: never penalize
                continue
            if qid in cand_question_ids[idx]:
                if ans == "yes":
                    weights[idx] *= BOOST_FACTOR
                    supporting[idx].append(qid)
                elif ans == "no":
                    weights[idx] *= PENALTY_FACTOR
                    conflicting[idx].append(qid)
            # If qid is not in this candidate's curated questions, treat as unknown (neutral x1.0)

        weights = _normalize(weights)

    # Rank candidates by updated weight
    ranked_indices = sorted(range(len(clean_cands)), key=lambda i: weights[i], reverse=True)
    ranked_candidates = [
        {
            "condition": clean_cands[i]["condition"],
            "condition_name": clean_cands[i]["entry"]["condition_name"] if clean_cands[i]["entry"] else None,
            "supported": clean_cands[i]["supported"],
            "relative_weight": round(weights[i], 4),
            "supporting_question_ids": supporting[i],
            "conflicting_question_ids": conflicting[i],
        }
        for i in ranked_indices
    ]

    supported_count = sum(1 for c in clean_cands if c["supported"])
    if supported_count >= 2:
        coverage = "sufficient"
    elif supported_count == 1:
        coverage = "partial"
    else:
        coverage = "insufficient"

    # Stopping checks
    questions_asked = len(asked_ids)
    top_weight = weights[ranked_indices[0]] if ranked_indices else 0.0
    unasked_qids = [
        qid
        for qid in question_pool
        if qid not in asked_ids and _is_question_relevant_for_body_part(question_pool[qid], body_part)
    ]

    is_complete = False
    stop_reason: Optional[str] = None
    next_question: Optional[Dict[str, Any]] = None

    second_weight = weights[ranked_indices[1]] if len(ranked_indices) > 1 else 0.0
    if questions_asked >= max_questions:
        is_complete = True
        stop_reason = "max_questions_reached"
    elif (
        answered_count >= min_answers
        and top_weight >= SEPARATION_THRESHOLD
        and (top_weight - second_weight) >= MIN_LEAD_MARGIN
    ):
        is_complete = True
        stop_reason = "sufficient_differentiation"
    elif not unasked_qids:
        is_complete = True
        stop_reason = (
            "no_more_questions"
            if (coverage != "insufficient" and answered_count >= min_answers)
            else "insufficient_knowledge"
        )
    else:
        # Select unasked question maximizing expected information gain
        base_h = _entropy(weights)
        best_qid = unasked_qids[0]
        best_ig = -1.0
        for qid in unasked_qids:
            w_yes = [
                weights[i] * (BOOST_FACTOR if qid in cand_question_ids[i] else 1.0)
                for i in range(len(clean_cands))
            ]
            w_no = [
                weights[i] * (PENALTY_FACTOR if qid in cand_question_ids[i] else 1.0)
                for i in range(len(clean_cands))
            ]
            p_yes = sum(weights[i] for i in range(len(clean_cands)) if qid in cand_question_ids[i])
            p_no = max(0.0, 1.0 - p_yes)
            ig = base_h - (p_yes * _entropy(w_yes) + p_no * _entropy(w_no))
            if ig > best_ig:
                best_ig = ig
                best_qid = qid

        q_obj = question_pool[best_qid]
        next_question = {
            "id": q_obj["id"],
            "prompt": q_obj["prompt"],
            "answer_type": q_obj["answer_type"],
            "options": STANDARD_YNU_OPTIONS,
            "is_red_flag": bool(q_obj.get("is_red_flag", False)),
        }

    return {
        "next_question": next_question,
        "ranked_candidates": ranked_candidates,
        "questions_asked": questions_asked,
        "questions_answered": answered_count,
        "max_questions": max_questions,
        "is_complete": is_complete,
        "stop_reason": stop_reason,
        "knowledge_coverage": coverage,
        "safety_warnings": safety_warnings,
        "reported_red_flags": reported_red_flags,
        "candidate_watch_warnings": candidate_watch_warnings,
    }


def _contextualize_fallback_prompt(
    prompt: str,
    body_part: Optional[str],
    duration: Optional[str],
    questions_asked: int,
) -> str:
    """Incorporate selected body part and duration naturally into deterministic fallback."""
    clean_prompt = (prompt or "").strip()
    if not clean_prompt:
        return clean_prompt
    bp = (body_part or "").strip()
    dur = (duration or "").strip()
    if not bp and not dur:
        return clean_prompt

    # Avoid awkward repetition on every question: include duration on even turns
    use_dur = bool(dur) and (questions_asked % 2 == 0 or not bp)
    prefix_parts: List[str] = []
    if bp:
        prefix_parts.append(f"On the affected area ({bp})")
    if use_dur:
        prefix_parts.append(f"over the last {dur}")

    if not prefix_parts:
        return clean_prompt

    lowered = clean_prompt[0].lower() + clean_prompt[1:] if len(clean_prompt) > 1 else clean_prompt.lower()
    return f"{', '.join(prefix_parts)}, {lowered}"


_TIMEFRAME_RE = None


def _is_llm_question_grounded(
    prompt: str,
    is_rf: bool,
    base_prompt: str,
    documented_symptoms: List[str],
    body_part: Optional[str],
    duration: Optional[str],
) -> bool:
    """Validate that an LLM-generated question is body-site relevant, preserves duration, and is grounded."""
    import re

    if not prompt or len(prompt) < 8:
        return False
    if not _is_question_relevant_for_body_part({"prompt": prompt, "is_red_flag": is_rf}, body_part):
        return False

    p_low = prompt.lower()
    dur = (duration or "").strip().lower()
    if dur:
        tf_matches = re.findall(
            r"\b(?:\d+\s*(?:to|-|–)\s*\d+|\d+|less than \d+|more than \d+)\s+(?:day|days|week|weeks|month|months|year|years)\b",
            p_low,
        )
        if tf_matches and dur not in p_low:
            return False

    # Require overlap with documented symptom/base-question vocabulary
    stopwords = {
        "have", "you", "your", "noticed", "experienced", "with", "that", "this",
        "from", "over", "last", "during", "area", "affected", "skin", "rash",
        "lesion", "does", "there", "been", "more", "than", "less",
    }
    vocab_text = " ".join([base_prompt] + documented_symptoms).lower()
    vocab_stems = {w[:4] for w in re.findall(r"[a-z]{4,}", vocab_text) if w not in stopwords}
    prompt_stems = {w[:4] for w in re.findall(r"[a-z]{4,}", p_low) if w not in stopwords}
    if vocab_stems and not (vocab_stems & prompt_stems):
        return False

    return True


async def run_adaptive_step_with_llm(
    candidates: List[Dict[str, Any]],
    answers: List[Dict[str, str]],
    body_part: Optional[str] = None,
    duration: Optional[str] = None,
    max_questions: int = 8,
    min_answers: int = 3,
) -> Dict[str, Any]:
    """Run deterministic adaptive step, then refine the next question via LLM when configured."""
    import json
    import httpx
    from ..core.config import settings

    res = run_adaptive_step(
        candidates=candidates,
        answers=answers,
        max_questions=max_questions,
        min_answers=min_answers,
        body_part=body_part,
    )
    import logging
    _diag_log = logging.getLogger(__name__)

    if res["is_complete"] and res["stop_reason"] in ("insufficient_knowledge", "no_more_questions"):
        if res["questions_asked"] >= max_questions:
            _diag_log.info("[ADAPTIVE_EXT] Extension stopped: max_questions limit reached (%s/%s)", res["questions_asked"], max_questions)
            return res
        if not settings.LLM_API_KEY:
            _diag_log.info("[ADAPTIVE_EXT] Extension skipped: LLM_API_KEY not configured")
            return res
        _diag_log.info("[ADAPTIVE_EXT] Extension condition reached (stop_reason=%s, asked=%s/%s)", res["stop_reason"], res["questions_asked"], max_questions)
        # Attempt to generate one additional grounded discriminative question via LLM
        cand_lines_ext: List[str] = []
        doc_syms_ext: List[str] = []
        for rc in res["ranked_candidates"][:5]:
            entry = get_symptom_knowledge_for_label(rc["condition"])
            if entry:
                syms = [s for s in entry.get("common_symptoms", []) if not _is_vague_or_disease_named(s, [rc["condition"]])]
                doc_syms_ext.extend(syms)
                if syms:
                    cand_lines_ext.append(f"- {rc['condition']}: {', '.join(syms)}")
        if not doc_syms_ext:
            _diag_log.info("[ADAPTIVE_EXT] Extension skipped: no documented non-boilerplate symptoms available")
            return res
        try:
            base_url = (settings.LLM_BASE_URL or "https://api.openai.com/v1").rstrip("/")
            _diag_log.info("[ADAPTIVE_EXT] LLM request started (model=%s)", settings.LLM_MODEL or "gpt-4o-mini")
            async with httpx.AsyncClient(timeout=8.0) as client:
                resp = await client.post(
                    f"{base_url}/chat/completions",
                    headers={"Authorization": f"Bearer {settings.LLM_API_KEY}"},
                    json={
                        "model": settings.LLM_MODEL or "gpt-4o-mini",
                        "messages": [
                            {
                                "role": "system",
                                "content": (
                                    "Generate ONE new patient-friendly Yes/No symptom question that distinguishes "
                                    "between the candidate conditions using ONLY the documented symptoms. "
                                    "Do not mention disease names or repeat already asked questions. "
                                    "Return strict JSON: {\"prompt\": \"...\", \"is_red_flag\": boolean}."
                                ),
                            },
                            {
                                "role": "user",
                                "content": (
                                    "Candidates:\n" + "\n".join(cand_lines_ext)
                                    + (f"\nBody part: {body_part}" if body_part else "")
                                    + (f"\nDuration: {duration}" if duration else "")
                                    + (f"\nAlready asked: {', '.join(a['question_id'] for a in answers)}" if answers else "")
                                ),
                            },
                        ],
                        "temperature": 0.2,
                    },
                )
                resp.raise_for_status()
                _diag_log.info("[ADAPTIVE_EXT] LLM request succeeded (status=%s)", resp.status_code)
            try:
                raw_content = resp.json()["choices"][0]["message"]["content"].strip()
                if raw_content.startswith("```"):
                    raw_content = raw_content.strip("`").lstrip("json").strip()
                parsed = json.loads(raw_content)
                prompt = str(parsed.get("prompt", "")).strip()
                is_rf = parsed.get("is_red_flag") if isinstance(parsed.get("is_red_flag"), bool) else False
                _diag_log.info("[ADAPTIVE_EXT] Response parsing succeeded")
            except Exception as parse_exc:
                _diag_log.warning("[ADAPTIVE_EXT] Response parsing failed: %s", parse_exc)
                return res

            grounded = _is_llm_question_grounded(
                prompt=prompt,
                is_rf=is_rf,
                base_prompt="",
                documented_symptoms=doc_syms_ext,
                body_part=body_part,
                duration=duration,
            ) and not _is_vague_or_disease_named(prompt, [rc["condition"] for rc in res["ranked_candidates"]])
            if grounded:
                qid = f"llm_ext_{res['questions_asked'] + 1}"
                _diag_log.info("[ADAPTIVE_EXT] Grounding and discrimination validation passed")
                _diag_log.info("[ADAPTIVE_EXT] Generated question id=%s prompt=%r", qid, prompt)
                res["is_complete"] = False
                res["stop_reason"] = None
                res["next_question"] = {
                    "id": qid,
                    "prompt": prompt,
                    "answer_type": "yes_no_unsure",
                    "options": STANDARD_YNU_OPTIONS,
                    "is_red_flag": is_rf,
                }
                return res
            else:
                _diag_log.warning("[ADAPTIVE_EXT] Grounding and discrimination validation failed")
        except Exception as exc:
            _diag_log.warning("[ADAPTIVE_EXT] LLM request failed: %s", exc)
        _diag_log.info("[ADAPTIVE_EXT] Extension stopped: exhausted valid questions")
        return res

    if res["is_complete"] or not res["next_question"]:
        return res
    if not settings.LLM_API_KEY:
        res["next_question"]["prompt"] = _contextualize_fallback_prompt(
            res["next_question"]["prompt"],
            body_part,
            duration,
            res["questions_asked"],
        )
        return res

    # Build grounded clinical context for the LLM
    cand_lines: List[str] = []
    documented_symptoms: List[str] = []
    for rc in res["ranked_candidates"][:5]:
        entry = get_symptom_knowledge_for_label(rc["condition"])
        if entry:
            syms = entry.get("common_symptoms", [])[:5]
            documented_symptoms.extend(syms)
            cand_lines.append(f"- {rc['condition']}: {', '.join(syms)}")
        else:
            cand_lines.append(f"- {rc['condition']}: (no curated symptom data)")

    ctx_parts = []
    if body_part:
        ctx_parts.append(f"Affected body part: {body_part}")
    if duration:
        ctx_parts.append(f"Duration: {duration}")
    if answers:
        ctx_parts.append(f"Already asked question IDs: {', '.join(a['question_id'] for a in answers)}")

    system_prompt = (
        "You are a clinical dermatology assistant helping narrow down candidate skin conditions. "
        "Rewrite or refine the next single Yes/No symptom question so it is patient-friendly, "
        "discriminates between the candidate conditions, and naturally incorporates the body part "
        "and duration when helpful (without awkwardly repeating them or asking for them again). "
        "Use ONLY the provided documented symptoms; never invent symptoms or diagnose. "
        "Return strict JSON: {\"prompt\": \"...\", \"is_red_flag\": boolean}."
    )
    user_prompt = (
        f"Candidates:\n" + "\n".join(cand_lines) + "\n\n"
        + ("\n".join(ctx_parts) + "\n\n" if ctx_parts else "")
        + f"Base question to refine: {res['next_question']['prompt']}"
    )

    try:
        base_url = (settings.LLM_BASE_URL or "https://api.openai.com/v1").rstrip("/")
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.post(
                f"{base_url}/chat/completions",
                headers={"Authorization": f"Bearer {settings.LLM_API_KEY}"},
                json={
                    "model": settings.LLM_MODEL or "gpt-4o-mini",
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    "temperature": 0.2,
                },
            )
            resp.raise_for_status()
            raw_content = resp.json()["choices"][0]["message"]["content"].strip()
            if raw_content.startswith("```"):
                raw_content = raw_content.strip("`").lstrip("json").strip()
            parsed = json.loads(raw_content)
            prompt = str(parsed.get("prompt", "")).strip()
            is_rf = parsed.get("is_red_flag") if isinstance(parsed.get("is_red_flag"), bool) else res["next_question"]["is_red_flag"]
            if _is_llm_question_grounded(
                prompt=prompt,
                is_rf=is_rf,
                base_prompt=res["next_question"]["prompt"],
                documented_symptoms=documented_symptoms,
                body_part=body_part,
                duration=duration,
            ):
                res["next_question"]["prompt"] = prompt
                res["next_question"]["is_red_flag"] = is_rf
            else:
                res["next_question"]["prompt"] = _contextualize_fallback_prompt(
                    res["next_question"]["prompt"],
                    body_part,
                    duration,
                    res["questions_asked"],
                )
    except Exception as exc:
        import logging
        logging.getLogger(__name__).warning("Adaptive LLM refinement failed: %s", exc)
        # Safe deterministic fallback with selected body_part & duration context
        res["next_question"]["prompt"] = _contextualize_fallback_prompt(
            res["next_question"]["prompt"],
            body_part,
            duration,
            res["questions_asked"],
        )

    return res
