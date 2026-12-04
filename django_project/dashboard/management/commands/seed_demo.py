import random

from django.core.management.base import BaseCommand

from dashboard.models import (
    DEFAULT_ACADEMIC_YEAR,
    DEFAULT_COURSE,
    DEFAULT_SEMESTER,
    SUBJECTS,
    Student,
)

FIRST_NAMES = [
    "Aarav", "Diya", "Rohan", "Ananya", "Karthik", "Meera", "Vikram",
    "Sneha", "Arjun", "Priya", "Rahul", "Neha", "Aditya", "Kavya", "Siddharth",
]
LAST_NAMES = [
    "Sharma", "Nair", "Reddy", "Iyer", "Patel", "Menon", "Gupta",
    "Joseph", "Kumar", "Das", "Rao", "Thomas", "Singh", "Pillai",
]


class Command(BaseCommand):
    help = (
        "Create demo student records (without login accounts) so you can "
        "try searching, sorting and pagination.  "
        "Usage: python manage.py seed_demo --students 25"
    )

    def add_arguments(self, parser):
        parser.add_argument("--students", type=int, default=25)

    def handle(self, *args, **options):
        rng = random.Random(2026)
        count = max(options["students"], 0)

        for _ in range(count):
            marks = {
                field: min(100, max(25, int(rng.gauss(72, 15))))
                for field, _label in SUBJECTS
            }
            Student.objects.create(
                student_id=Student.generate_student_id(),
                name=f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)}",
                course=DEFAULT_COURSE,
                semester=DEFAULT_SEMESTER,
                academic_year=DEFAULT_ACADEMIC_YEAR,
                class_name=rng.choice(["Data Science A", "Data Science B"]),
                attendance=min(100, max(40, int(rng.gauss(82, 10)))),
                **marks,
            )

        self.stdout.write(self.style.SUCCESS(f"Created {count} demo students."))
