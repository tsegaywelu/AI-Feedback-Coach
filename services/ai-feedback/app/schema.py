"""Never trust LLM output: validate it, then correct what can be corrected."""

from pydantic import BaseModel, Field, ValidationError

MAX_LIST_ITEMS = 5
MAX_TEXT = 1000


class CriterionScore(BaseModel):
    name: str
    score: float = Field(allow_inf_nan=False)
    comment: str = ""


class LLMFeedback(BaseModel):
    criteria: list[CriterionScore]
    strengths: list[str] = []
    next_steps: list[str] = []
    summary: str = ""


class InvalidFeedback(ValueError):
    """The reply can't be used. The processor will ask the model again."""


def validate_feedback(raw: object, rubric: list[dict]) -> dict:
    """Returns feedback in the shape the core service stores, or raises InvalidFeedback."""
    try:
        parsed = LLMFeedback.model_validate(raw)
    except ValidationError as exc:
        raise InvalidFeedback(f"Reply does not match the schema: {exc.error_count()} error(s)") from exc

    scores = {item.name.strip().lower(): item for item in parsed.criteria}
    missing = [c["name"] for c in rubric if c["name"].strip().lower() not in scores]
    if missing:
        raise InvalidFeedback(f"No score for: {', '.join(missing)}")

    criteria = []
    for rubric_item in rubric:  # follow the rubric's order and names; ignore invented criteria
        item = scores[rubric_item["name"].strip().lower()]
        max_score = float(rubric_item["max_score"])
        criteria.append(
            {
                "name": rubric_item["name"],
                "score": round(min(max(item.score, 0.0), max_score), 1),  # clamp to 0..max
                "max_score": rubric_item["max_score"],
                "comment": item.comment.strip()[:MAX_TEXT],
            }
        )

    return {
        # Totals are computed here, never copied from the model, so they always add up.
        "total_score": round(sum(c["score"] for c in criteria), 1),
        "max_score": sum(c["max_score"] for c in rubric),
        "criteria": criteria,
        "strengths": _clean(parsed.strengths),
        "next_steps": _clean(parsed.next_steps),
        "summary": parsed.summary.strip()[:MAX_TEXT],
    }


def _clean(items: list[str]) -> list[str]:
    return [item.strip()[:MAX_TEXT] for item in items if item.strip()][:MAX_LIST_ITEMS]
