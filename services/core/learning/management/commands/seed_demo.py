"""Creates demo users and assignments. Fake data only, safe to run more than once.

Run with:  python manage.py seed_demo
"""

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from accounts.models import User
from learning.models import Assignment

DEMO_PASSWORD = "demo1234"

DEMO_ASSIGNMENTS = [
    {
        "title": "Reflect on a learning challenge",
        "instructions": (
            "In 150 to 300 words, describe a time you struggled to learn something. "
            "Explain the strategy that helped you improve and why you think it worked."
        ),
        "rubric": [
            {"name": "Main idea", "description": "States a clear challenge and outcome.", "max_score": 5},
            {"name": "Evidence", "description": "Uses specific details and examples.", "max_score": 5},
            {"name": "Reflection", "description": "Explains why the strategy worked.", "max_score": 5},
            {"name": "Clarity", "description": "Well organized, easy to follow.", "max_score": 5},
        ],
    },
    {
        "title": "Explain a concept to a classmate",
        "instructions": (
            "In 150 to 300 words, explain a concept from one of your courses to a classmate "
            "who has never heard of it. Use at least one example or analogy."
        ),
        "rubric": [
            {"name": "Accuracy", "description": "The explanation is correct.", "max_score": 5},
            {"name": "Clarity", "description": "Simple language, logical order.", "max_score": 5},
            {"name": "Examples", "description": "Uses a helpful example or analogy.", "max_score": 5},
            {"name": "Audience", "description": "Written for a beginner.", "max_score": 5},
        ],
    },
]


class Command(BaseCommand):
    help = "Create demo users (password demo1234) and demo assignments."

    def add_arguments(self, parser):
        parser.add_argument(
            "--force", action="store_true", help="Run even when DEBUG is off (demo deployments only)."
        )

    def handle(self, *args, **options):
        if not settings.DEBUG and not options["force"]:
            raise CommandError(
                "Refusing to create accounts with a known password while DEBUG is off. "
                "Use --force only for a demo deployment."
            )

        instructor = self._user("instructor1", User.Role.INSTRUCTOR, first_name="Demo", last_name="Instructor")
        self._user("student1", User.Role.STUDENT, first_name="Demo", last_name="Student One")
        self._user("student2", User.Role.STUDENT, first_name="Demo", last_name="Student Two")
        self._user("admin", User.Role.INSTRUCTOR, superuser=True)

        for item in DEMO_ASSIGNMENTS:
            _, created = Assignment.objects.get_or_create(
                instructor=instructor,
                title=item["title"],
                defaults={"instructions": item["instructions"], "rubric": item["rubric"]},
            )
            self.stdout.write(f"{'Created' if created else 'Exists '} assignment: {item['title']}")

        self.stdout.write(self.style.SUCCESS(f"Demo data ready. Password for all users: {DEMO_PASSWORD}"))

    def _user(self, username, role, superuser=False, **names):
        user, created = User.objects.get_or_create(username=username, defaults={"role": role, **names})
        if created:
            user.set_password(DEMO_PASSWORD)
            user.is_staff = user.is_superuser = superuser
            user.save()
        self.stdout.write(f"{'Created' if created else 'Exists '} user: {username} ({role})")
        return user
