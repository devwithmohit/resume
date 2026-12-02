import io
import zipfile

import pytest
from eval.evaluate_scoring import run_evaluation
from services.application_pack import build_application_pack
from services.baseline_scorer import compute_deterministic_match
from services.schemas import (
    extract_json_payload,
    validate_autofixer_payload,
    validate_comparison_payload,
    validate_score_payload,
)
from services.versioning import build_unified_diff


def test_schema_extraction_and_score_clamping():
    raw = """Here is the output:
    ```json
    {
      "analysis_type": "resume_percentage_match",
      "overall_score": 145,
      "category_scores": {
        "keywords_match": -10,
        "skills_alignment": 82.6,
        "formatting": "bad",
        "experience_relevance": 75
      },
      "key_action_items": ["Item 1", "Item 2", "Item 3"],
      "summary": "Good match"
    }
    ```
    """
    parsed = extract_json_payload(raw)
    assert parsed is not None
    validated = validate_score_payload(raw)
    assert validated is not None
    assert validated["overall_score"] == 100
    assert validated["category_scores"]["keywords_match"] == 0
    assert validated["category_scores"]["skills_alignment"] == 83
    assert validated["category_scores"]["formatting"] == 0
    assert validated["category_scores"]["experience_relevance"] == 75

    assert validate_score_payload("not json at all") is None


def test_comparison_and_autofixer_validation():
    comp = validate_comparison_payload(
        {
            "summary": "Clearer bullets",
            "improvement_score": 120,
            "ats_keyword_coverage_delta": -5,
            "high_impact_changes": ["a", "b"],
            "ats_keywords_added": ["Python"],
            "rewritten_bullets": [
                {
                    "before": "Built API",
                    "after": "Built FastAPI service",
                    "evidence_snippet": "Built API",
                    "why_it_is_better": "More specific",
                }
            ],
            "remaining_gaps": ["Kubernetes"],
        }
    )
    assert comp["improvement_score"] == 100
    assert comp["ats_keyword_coverage_delta"] == 0
    assert comp["rewritten_bullets"][0]["evidence_snippet"] == "Built API"

    fixer = validate_autofixer_payload(
        {
            "missing_keywords": ["Docker", "Terraform"],
            "section_suggestions": [
                {
                    "section": "Experience",
                    "rewrite_options": [
                        {
                            "before": "Wrote tests",
                            "after": "Wrote pytest unit tests",
                            "evidence_snippet": "Wrote tests",
                        }
                    ],
                }
            ],
            "quick_wins": ["Add summary"],
        }
    )
    assert fixer["missing_keywords"] == ["Docker", "Terraform"]
    assert fixer["section_suggestions"][0]["rewrite_options"][0]["evidence_snippet"] == "Wrote tests"


def test_build_unified_diff():
    diff = build_unified_diff("line1\nline2", "line1\nline2_updated", "v1", "v2")
    assert "--- v1" in diff
    assert "+++ v2" in diff
    assert "-line2" in diff
    assert "+line2_updated" in diff


def test_build_application_pack_and_validation():
    zip_bytes, zip_name = build_application_pack(
        prefix="candidate",
        optimized_resume_text="Resume content",
        cover_letter_text="Cover letter content",
        prep_notes_text="# Prep notes",
    )
    assert zip_name == "candidate_application_pack.zip"
    with zipfile.ZipFile(io.BytesIO(zip_bytes), "r") as zf:
        names = set(zf.namelist())
        assert names == {
            "candidate_optimized_resume.txt",
            "candidate_cover_letter.txt",
            "candidate_interview_prep_notes.md",
        }

    with pytest.raises(ValueError):
        build_application_pack("candidate", "", "Cover letter", "Prep")


def test_deterministic_baseline_and_offline_eval():
    strong = compute_deterministic_match(
        "Python FastAPI SQL Docker pytest",
        "Built Python FastAPI services with SQL, Docker, and pytest.",
    )
    weak = compute_deterministic_match(
        "Python FastAPI SQL Docker pytest",
        "Graphic designer skilled in Photoshop and Illustrator.",
    )
    assert strong["overall_score"] > weak["overall_score"]
    assert "python" in strong["matched_keywords"]
    assert "python" in weak["missing_keywords"]

    report = run_evaluation(live=False)
    assert report["num_pairs"] == 8
    assert report["band_pass_rate_pct"] == 100.0
    assert report["spearman_rho"] > 0.8
