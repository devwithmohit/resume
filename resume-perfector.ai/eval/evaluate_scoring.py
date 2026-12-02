import argparse
import json
from pathlib import Path

from services.baseline_scorer import compute_deterministic_match

FIXTURES_PATH = Path(__file__).resolve().parent / "fixtures" / "synthetic_pairs.json"


def _spearman_rank_correlation(xs, ys):
    n = len(xs)
    if n < 2:
        return 1.0

    def _ranks(values):
        sorted_pairs = sorted(enumerate(values), key=lambda item: item[1])
        ranks = [0.0] * n
        i = 0
        while i < n:
            j = i
            while j + 1 < n and sorted_pairs[j + 1][1] == sorted_pairs[i][1]:
                j += 1
            avg_rank = (i + j) / 2.0 + 1.0
            for k in range(i, j + 1):
                ranks[sorted_pairs[k][0]] = avg_rank
            i = j + 1
        return ranks

    rx = _ranks(xs)
    ry = _ranks(ys)
    mean_x = sum(rx) / n
    mean_y = sum(ry) / n
    num = sum((a - mean_x) * (b - mean_y) for a, b in zip(rx, ry))
    den_x = sum((a - mean_x) ** 2 for a in rx) ** 0.5
    den_y = sum((b - mean_y) ** 2 for b in ry) ** 0.5
    if den_x == 0 or den_y == 0:
        return 0.0
    return num / (den_x * den_y)


def run_evaluation(live=False):
    pairs = json.loads(FIXTURES_PATH.read_text(encoding="utf-8"))
    results = []
    targets = []
    predicted = []
    band_passes = 0
    missing_kw_hits = 0
    missing_kw_total = 0

    for item in pairs:
        baseline = compute_deterministic_match(item["jd"], item["resume"])
        score = baseline["overall_score"]

        if live:
            from prompts import PROMPT_RESUME_PERCENTAGE_MATCH
            from services.schemas import validate_score_payload
            from utils import generate_ai_response

            raw = generate_ai_response(
                item["jd"], item["resume"], PROMPT_RESUME_PERCENTAGE_MATCH
            )
            parsed = validate_score_payload(raw)
            if parsed:
                score = parsed["overall_score"]

        in_band = item["expected_min"] <= score <= item["expected_max"]
        if in_band:
            band_passes += 1

        missing_set = set(baseline["missing_keywords"])
        expected_missing = item.get("expected_missing_keywords", [])
        for kw in expected_missing:
            missing_kw_total += 1
            if kw.lower() in missing_set:
                missing_kw_hits += 1

        targets.append(item["expected_target"])
        predicted.append(score)
        results.append(
            {
                "id": item["id"],
                "category": item["category"],
                "score": score,
                "expected_band": [item["expected_min"], item["expected_max"]],
                "in_band": in_band,
                "keyword_coverage_pct": baseline["keyword_coverage_pct"],
            }
        )

    mae = sum(abs(p - t) for p, t in zip(predicted, targets)) / len(pairs)
    spearman = _spearman_rank_correlation(targets, predicted)
    pass_rate = (band_passes / len(pairs)) * 100.0
    missing_recall = (
        (missing_kw_hits / missing_kw_total) * 100.0 if missing_kw_total else 100.0
    )

    return {
        "mode": "live_gemini" if live else "deterministic_baseline",
        "num_pairs": len(pairs),
        "band_pass_rate_pct": round(pass_rate, 1),
        "mae": round(mae, 2),
        "spearman_rho": round(spearman, 3),
        "missing_keyword_recall_pct": round(missing_recall, 1),
        "cases": results,
    }


def main():
    parser = argparse.ArgumentParser(
        description="Evaluate ResumePerfector.ai scoring against synthetic JD-resume pairs."
    )
    parser.add_argument(
        "--live",
        action="store_true",
        help="Also query live Gemini API (requires GOOGLE_API_KEY).",
    )
    args = parser.parse_args()
    report = run_evaluation(live=args.live)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
