from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import AssignmentViewSet, SubmissionViewSet, health

router = DefaultRouter()
router.register("assignments", AssignmentViewSet, basename="assignment")
router.register("submissions", SubmissionViewSet, basename="submission")

urlpatterns = [path("health/", health, name="health"), *router.urls]
