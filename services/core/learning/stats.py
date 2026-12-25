from statistics import mean

from django.db.models import Count

from .models import Assignment, Feedback, Submission


def build_assignment_stats(assignment: Assignment) -> dict:
    """Class results for the instructor dashboard, with rubric criteria sorted weakest first."""
    submissions = assignment.submissions.all()

    status_counts = {status: 0 for status in Submission.Status.values}
    for row in submissions.values("status").annotate(count=Count("id")):
        status_counts[row["status"]] = row["count"]

    feedbacks = list(
        Feedback.objects.filter(
            submission__assignment=assignment, submission__status=Submission.Status.COMPLETED
        )
    )
    totals = [f.total_score for f in feedbacks]

    scores_by_criterion: dict[str, list[float]] = {c["name"]: [] for c in assignment.rubric}
    for feedback in feedbacks:
        for criterion in feedback.criteria:
            if criterion.get("name") in scores_by_criterion:
                scores_by_criterion[criterion["name"]].append(float(criterion["score"]))

    criteria = []
    for rubric_item in assignment.rubric:
        scores = scores_by_criterion[rubric_item["name"]]
        average = round(mean(scores), 2) if scores else None
        criteria.append(
            {
                "name": rubric_item["name"],
                "max_score": rubric_item["max_score"],
                "average_score": average,
                "average_percent": (
                    round(100 * average / rubric_item["max_score"], 1) if average is not None else None
                ),
                "count": len(scores),
            }
        )
    # Weakest first; criteria with no scores yet go last.
    criteria.sort(key=lambda c: (c["average_percent"] is None, c["average_percent"] or 0))

    return {
        "assignment_id": assignment.pk,
        "title": assignment.title,
        "max_score": assignment.max_score,
        "submission_count": submissions.count(),
        "student_count": submissions.values("student").distinct().count(),
        "status_counts": status_counts,
        "average_score": round(mean(totals), 2) if totals else None,
        "criteria": criteria,
    }
