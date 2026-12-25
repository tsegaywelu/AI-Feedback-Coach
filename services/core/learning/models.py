from django.conf import settings
from django.db import models


class Assignment(models.Model):
    """A writing task created by an instructor, with the rubric the AI grades against."""

    instructor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="assignments"
    )
    title = models.CharField(max_length=200)
    instructions = models.TextField()
    # A list of criteria: [{"name": "Thesis", "description": "...", "max_score": 5}, ...]
    rubric = models.JSONField(default=list)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.title

    @property
    def max_score(self) -> int:
        return sum(int(criterion.get("max_score", 0)) for criterion in self.rubric)


class Submission(models.Model):
    """One student response. Its status moves PENDING -> COMPLETED or FAILED as events come back."""

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        COMPLETED = "COMPLETED", "Completed"
        FAILED = "FAILED", "Failed"

    assignment = models.ForeignKey(Assignment, on_delete=models.CASCADE, related_name="submissions")
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="submissions"
    )
    content = models.TextField()
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True
    )
    # Goes up by one on every retry, so results from an older attempt can be ignored.
    attempt = models.PositiveIntegerField(default=1)
    error_message = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Submission {self.pk} ({self.status})"


class Feedback(models.Model):
    """The validated AI feedback for a submission."""

    submission = models.OneToOneField(Submission, on_delete=models.CASCADE, related_name="feedback")
    total_score = models.FloatField()
    max_score = models.FloatField()
    # [{"name": "Thesis", "score": 4, "max_score": 5, "comment": "..."}, ...]
    criteria = models.JSONField(default=list)
    strengths = models.JSONField(default=list)
    next_steps = models.JSONField(default=list)
    summary = models.TextField(blank=True)
    model_name = models.CharField(max_length=100, blank=True)
    latency_ms = models.PositiveIntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"Feedback for submission {self.submission_id}"


class ProcessedEvent(models.Model):
    """Kafka can deliver a message more than once. Recording each event_id makes handling idempotent."""

    event_id = models.CharField(max_length=64, unique=True)
    event_type = models.CharField(max_length=50)
    processed_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"{self.event_type} {self.event_id}"
