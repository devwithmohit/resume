import json


def clamp_score(value, default=0):
    try:
        numeric = int(round(float(value)))
    except (TypeError, ValueError):
        return default
    return max(0, min(100, numeric))


def _ensure_str_list(value, limit=None):
    if not isinstance(value, list):
        return []
    items = [str(item).strip() for item in value if str(item).strip()]
    return items[:limit] if limit is not None else items


def extract_json_payload(raw_text):
    if not raw_text or not isinstance(raw_text, str):
        return None
    cleaned = raw_text.strip()

    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass

    if "```json" in cleaned:
        fragment = cleaned.split("```json", 1)[1].split("```", 1)[0].strip()
        try:
            parsed = json.loads(fragment)
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            return None

    if "{" in cleaned and "}" in cleaned:
        fragment = cleaned[cleaned.find("{") : cleaned.rfind("}") + 1]
        try:
            parsed = json.loads(fragment)
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            return None

    return None


def validate_score_payload(raw_or_dict):
    payload = (
        extract_json_payload(raw_or_dict)
        if isinstance(raw_or_dict, str)
        else raw_or_dict
    )
    if not isinstance(payload, dict) or "overall_score" not in payload:
        return None

    raw_categories = payload.get("category_scores")
    if not isinstance(raw_categories, dict):
        raw_categories = {}

    return {
        "analysis_type": str(payload.get("analysis_type") or "").strip(),
        "overall_score": clamp_score(payload.get("overall_score")),
        "category_scores": {
            "keywords_match": clamp_score(raw_categories.get("keywords_match")),
            "skills_alignment": clamp_score(raw_categories.get("skills_alignment")),
            "formatting": clamp_score(raw_categories.get("formatting")),
            "experience_relevance": clamp_score(
                raw_categories.get("experience_relevance")
            ),
        },
        "key_action_items": _ensure_str_list(payload.get("key_action_items"), limit=5),
        "summary": str(payload.get("summary") or "").strip(),
    }


def validate_comparison_payload(raw_or_dict):
    payload = (
        extract_json_payload(raw_or_dict)
        if isinstance(raw_or_dict, str)
        else raw_or_dict
    )
    if not isinstance(payload, dict):
        return None

    rewrites = []
    raw_rewrites = payload.get("rewritten_bullets")
    if isinstance(raw_rewrites, list):
        for item in raw_rewrites[:5]:
            if not isinstance(item, dict):
                continue
            rewrites.append(
                {
                    "before": str(item.get("before") or "").strip(),
                    "after": str(item.get("after") or "").strip(),
                    "why_it_is_better": str(
                        item.get("why_it_is_better") or ""
                    ).strip(),
                    "evidence_snippet": str(
                        item.get("evidence_snippet") or ""
                    ).strip(),
                }
            )

    return {
        "summary": str(payload.get("summary") or "").strip(),
        "improvement_score": clamp_score(payload.get("improvement_score")),
        "ats_keyword_coverage_delta": clamp_score(
            payload.get("ats_keyword_coverage_delta")
        ),
        "high_impact_changes": _ensure_str_list(
            payload.get("high_impact_changes"), limit=5
        ),
        "ats_keywords_added": _ensure_str_list(
            payload.get("ats_keywords_added"), limit=10
        ),
        "rewritten_bullets": rewrites,
        "remaining_gaps": _ensure_str_list(payload.get("remaining_gaps"), limit=10),
    }


def validate_autofixer_payload(raw_or_dict):
    payload = (
        extract_json_payload(raw_or_dict)
        if isinstance(raw_or_dict, str)
        else raw_or_dict
    )
    if not isinstance(payload, dict):
        return None

    sections = []
    raw_sections = payload.get("section_suggestions")
    if isinstance(raw_sections, list):
        for section in raw_sections[:5]:
            if not isinstance(section, dict):
                continue
            options = []
            raw_options = section.get("rewrite_options")
            if isinstance(raw_options, list):
                for opt in raw_options[:5]:
                    if not isinstance(opt, dict):
                        continue
                    options.append(
                        {
                            "before": str(opt.get("before") or "").strip(),
                            "after": str(opt.get("after") or "").strip(),
                            "evidence_snippet": str(
                                opt.get("evidence_snippet") or ""
                            ).strip(),
                        }
                    )
            sections.append(
                {
                    "section": str(section.get("section") or "Section").strip(),
                    "rewrite_options": options,
                }
            )

    return {
        "missing_keywords": _ensure_str_list(
            payload.get("missing_keywords"), limit=15
        ),
        "section_suggestions": sections,
        "quick_wins": _ensure_str_list(payload.get("quick_wins"), limit=5),
    }
