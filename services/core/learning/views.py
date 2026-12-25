from functools import partial

from django.db import transaction
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action, api_view, authentication_classes, permission_classes
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle

from accounts.permissions import IsInstructor, IsStudent

from .models import Assignment, Submission
from .serializers import AssignmentSerializer, SubmissionSerializer
from .services import queue_submission
from .stats import build_assignment_stats


class SubmissionRateThrottle(UserRateThrottle):
    scope = "submissions"  # rate set in settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]


class AssignmentViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = AssignmentSerializer

    def get_queryset(self):
        queryset = Assignment.objects.select_related("instructor")
        if self.request.user.is_instructor:
            return queryset.filter(instructor=self.request.user)  # instructors see their own
        return queryset  # students see all assignments

    def get_permissions(self):
        if self.action in ("create", "stats"):
            return [IsAuthenticated(), IsInstructor()]
        return [IsAuthenticated()]

    def perform_create(self, serializer):
        serializer.save(instructor=self.request.user)

    @action(detail=True, methods=["get"])
    def stats(self, request, pk=None):
        return Response(build_assignment_stats(self.get_object()))


class SubmissionViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = SubmissionSerializer

    def get_queryset(self):
        user = self.request.user
        queryset = Submission.objects.select_related("assignment", "student", "feedback")
        if user.is_instructor:
            queryset = queryset.filter(assignment__instructor=user)
        else:
            queryset = queryset.filter(student=user)

        assignment_id = self.request.query_params.get("assignment")
        if assignment_id:
            if not assignment_id.isdigit():
                raise ValidationError({"assignment": "Must be a number."})
            queryset = queryset.filter(assignment_id=assignment_id)
        return queryset

    def get_permissions(self):
        if self.action in ("create", "retry"):
            return [IsAuthenticated(), IsStudent()]
        return [IsAuthenticated()]

    def get_throttles(self):
        if self.action in ("create", "retry"):
            return [SubmissionRateThrottle()]
        return []

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            submission = serializer.save(student=request.user)
            # Publish only after the row is committed, so the worker never sees a rolled-back submission.
            transaction.on_commit(partial(queue_submission, submission.pk))
        submission.refresh_from_db()  # status may already be FAILED if Kafka was unreachable
        return Response(self.get_serializer(submission).data, status=status.HTTP_202_ACCEPTED)

    @action(detail=True, methods=["post"])
    def retry(self, request, pk=None):
        submission = self.get_object()
        if submission.status != Submission.Status.FAILED:
            return Response(
                {"detail": "Only failed submissions can be retried."}, status=status.HTTP_409_CONFLICT
            )
        with transaction.atomic():
            submission.attempt += 1
            submission.status = Submission.Status.PENDING
            submission.error_message = ""
            submission.save(update_fields=["attempt", "status", "error_message", "updated_at"])
            transaction.on_commit(partial(queue_submission, submission.pk))
        submission.refresh_from_db()
        return Response(self.get_serializer(submission).data, status=status.HTTP_202_ACCEPTED)


@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
def health(request):
    return Response({"status": "ok"})
