import pytest

from app.schema import InvalidFeedback, validate_feedback

from .conftest import good_reply


def test_valid_reply_is_accepted(rubric):
    feedback = validate_feedback(good_reply(), rubric)
    assert feedback["total_score"] == 7
    assert feedback["max_score"] == 10
    assert [c["name"] for c in feedback["criteria"]] == ["Thesis", "Evidence"]


def test_scores_are_clamped_and_total_is_recomputed(rubric):
    reply = good_reply(scores=(9, -2))
    reply["total_score"] = 100  # the model's own total is ignored
    feedback = validate_feedback(reply, rubric)
    assert [c["score"] for c in feedback["criteria"]] == [5, 0]
    assert feedback["total_score"] == 5


def test_missing_criterion_is_rejected(rubric):
    reply = good_reply()
    reply["criteria"].pop()
    with pytest.raises(InvalidFeedback, match="Evidence"):
        validate_feedback(reply, rubric)


def test_names_match_case_insensitively_and_extra_criteria_are_dropped(rubric):
    reply = good_reply()
    reply["criteria"][0]["name"] = "  thesis "
    reply["criteria"].append({"name": "Made up", "score": 5, "comment": ""})
    feedback = validate_feedback(reply, rubric)
    assert [c["name"] for c in feedback["criteria"]] == ["Thesis", "Evidence"]


@pytest.mark.parametrize("reply", [None, "text", {"criteria": "no"}, {"criteria": [{"name": "Thesis"}]}])
def test_wrong_shapes_are_rejected(rubric, reply):
    with pytest.raises(InvalidFeedback):
        validate_feedback(reply, rubric)


def test_not_a_number_score_is_rejected(rubric):
    with pytest.raises(InvalidFeedback):
        validate_feedback(good_reply(scores=(float("nan"), 3)), rubric)
