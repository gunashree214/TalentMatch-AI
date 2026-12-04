from __future__ import annotations


def rank_matches(matches: list[dict]) -> list[dict]:
    ranked = sorted(
        matches,
        key=lambda item: (
            -item["match_percentage"],
            -len(item.get("matched_skills", [])),
            item.get("job_id", item.get("candidate_id", 0)),
        )
    )

    for rank, item in enumerate(ranked, start=1):
        item["rank"] = rank

    return ranked