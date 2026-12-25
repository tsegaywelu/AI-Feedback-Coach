from rest_framework import serializers

from .models import Assignment, Feedback, Submission

MAX_CRITERIA = 10


class RubricCriterionSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=100)
    description = serializers.CharField(max_length=500, allow_blank=True, required=False, default="")
    max_score = serializers.IntegerField(min_value=1, max_value=100)


class AssignmentSerializer(serializers.ModelSerializer):
    instructor = serializers.CharField(source="instructor.username", read_only=True)
    max_score = serializers.IntegerField(read_only=True)

    class Meta:
        model = Assignment
        fields = ["id", "title", "instructions", "rubric", "max_score", "instructor", "created_at"]
        read_only_fields = ["created_at"]

    def validate_rubric(self, value):
        if not isinstance(value, list) or not 1 <= len(value) <= MAX_CRITERIA:
            raise serializers.ValidationError(f"A rubric needs 1 to {MAX_CRITERIA} criteria.")
        criteria = RubricCriterionSerializer(data=value, many=True)
        criteria.is_valid(raise_exception=True)
        names = [c["name"].strip().lower() for c in criteria.validated_data]
        if len(set(names)) != len(names):
            raise serializers.ValidationError("Criterion names must be unique.")
        return [dict(c) for c in criteria.validated_data]


class FeedbackSerializer(serializers.ModelSerializer):
    class Meta:
        model = Feedback
        fields = [
            "total_score",
            "max_score",
            "criteria",
            "strengths",
            "next_steps",
            "summary",
            "model_name",
            "latency_ms",
            "created_at",
        ]


class SubmissionSerializer(serializers.ModelSerializer):
    content = serializers.CharField(
        min_length=50,
        max_length=10000,
        error_messages={
            "min_length": "Please write at least 50 characters.",
            "max_length": "Please keep your response under 10,000 characters.",
        },
    )
    assignment_title = serializers.CharField(source="assignment.title", read_only=True)
    student = serializers.CharField(source="student.username", read_only=True)
    feedback = serializers.SerializerMethodField()

    class Meta:
        model = Submission
        fields = [
            "id",
            "assignment",
            "assignment_title",
            "student",
            "content",
            "status",
            "attempt",
            "error_message",
            "feedback",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["status", "attempt", "error_message", "created_at", "updated_at"]

    def get_feedback(self, obj):
        feedback = getattr(obj, "feedback", None)  # None until the AI result arrives
        return FeedbackSerializer(feedback).data if feedback else None
