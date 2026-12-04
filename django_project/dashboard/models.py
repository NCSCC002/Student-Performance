from datetime import date

from django.contrib.auth.models import User
from django.db import models
from django.db.models import F
from django.db.models.signals import post_delete, pre_save
from django.dispatch import receiver
from django.urls import reverse

from .validators import (
    validate_image_extension,
    validate_image_size,
    validate_mark,
    validate_not_future,
    validate_person_name,
    validate_phone,
)

# =========================================================
# CONSTANTS
# =========================================================

# (model field name, label shown on the website)
SUBJECTS = [
    ("python_marks", "Python Programming"),
    ("database_marks", "Database Management"),
    ("statistics_marks", "Statistics"),
    ("machine_learning_marks", "Machine Learning"),
    ("web_development_marks", "Web Development"),
    ("communication_marks", "Communication Skills"),
]

SUBJECT_COUNT = len(SUBJECTS)
PASS_MARK = 50              # below this a subject is "failing"
ATTENDANCE_REQUIRED = 75    # minimum attendance %

# Defaults for newly registered students
DEFAULT_COURSE = "B.Sc Data Science"
DEFAULT_SEMESTER = "Semester 4"
DEFAULT_ACADEMIC_YEAR = "2026 - 2027"
DEFAULT_CLASS = "Data Science A"

# Database expression: sum of all subject marks (used for ranking/sorting)
MARKS_TOTAL = F(SUBJECTS[0][0])
for _field, _label in SUBJECTS[1:]:
    MARKS_TOTAL = MARKS_TOTAL + F(_field)

GRADE_CLASSES = {
    "A+": "a-plus", "A": "a", "B+": "b-plus", "B": "b", "C": "c", "F": "f",
}


def grade_for(mark):
    """Convert a mark / average into a letter grade."""
    if mark >= 90:
        return "A+"
    if mark >= 80:
        return "A"
    if mark >= 70:
        return "B+"
    if mark >= 60:
        return "B"
    if mark >= 50:
        return "C"
    return "F"


# =========================================================
# STUDENT
# =========================================================

class Student(models.Model):

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )

    student_id = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=100, validators=[validate_person_name])
    course = models.CharField(max_length=100)
    semester = models.CharField(max_length=50)
    academic_year = models.CharField(max_length=50)
    class_name = models.CharField(max_length=50)

    python_marks = models.IntegerField(default=0, validators=[validate_mark])
    database_marks = models.IntegerField(default=0, validators=[validate_mark])
    statistics_marks = models.IntegerField(default=0, validators=[validate_mark])
    machine_learning_marks = models.IntegerField(default=0, validators=[validate_mark])
    web_development_marks = models.IntegerField(default=0, validators=[validate_mark])
    communication_marks = models.IntegerField(default=0, validators=[validate_mark])

    attendance = models.IntegerField(default=0, validators=[validate_mark])

    # ---- profile information (managed by the student) ----
    phone = models.CharField(max_length=15, blank=True, validators=[validate_phone])
    date_of_birth = models.DateField(null=True, blank=True, validators=[validate_not_future])
    bio = models.TextField(max_length=300, blank=True)
    profile_image = models.ImageField(
        upload_to="profiles/%Y/%m/",
        blank=True,
        validators=[validate_image_extension, validate_image_size],
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["student_id"]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("student_detail", args=[self.pk])

    # ---------------- calculated values ----------------

    @property
    def subject_marks(self):
        """List of (field, label, mark) for every subject."""
        return [(f, label, getattr(self, f)) for f, label in SUBJECTS]

    @property
    def total_marks(self):
        return sum(getattr(self, f) for f, _ in SUBJECTS)

    @property
    def average(self):
        return round(self.total_marks / SUBJECT_COUNT, 1)

    @property
    def average_int(self):
        return round(self.total_marks / SUBJECT_COUNT)

    @property
    def grade(self):
        return grade_for(self.average)

    @property
    def grade_class(self):
        return GRADE_CLASSES[self.grade]

    @property
    def has_marks(self):
        return self.total_marks > 0

    @property
    def needs_attention(self):
        """Mirrors the 'at risk' filter used in the student list."""
        low_marks = 0 < self.total_marks < PASS_MARK * SUBJECT_COUNT
        low_attendance = 0 < self.attendance < ATTENDANCE_REQUIRED
        return low_marks or low_attendance

    @property
    def initials(self):
        parts = self.name.split()
        letters = "".join(p[0] for p in parts[:2])
        return (letters or "?").upper()

    # ---------------- helpers ----------------

    @classmethod
    def generate_student_id(cls):
        """Next free ID such as STU2026003 (never re-uses a deleted number)."""
        prefix = f"STU{date.today().year}"
        numbers = []
        existing = cls.objects.filter(student_id__startswith=prefix)
        for sid in existing.values_list("student_id", flat=True):
            suffix = sid[len(prefix):]
            if suffix.isdigit():
                numbers.append(int(suffix))
        return f"{prefix}{max(numbers, default=0) + 1:03d}"


# =========================================================
# ACTIVITY (dynamic "Activities" page)
# =========================================================

class Activity(models.Model):

    CATEGORY_CHOICES = [
        ("cultural", "Cultural"),
        ("sports", "Sports"),
        ("technology", "Technology"),
        ("events", "Events"),
        ("academic", "Academic"),
        ("social", "Social"),
    ]

    CATEGORY_ICONS = {
        "cultural": "🎭",
        "sports": "⚽",
        "technology": "💻",
        "events": "🎤",
        "academic": "🧠",
        "social": "🌱",
    }

    title = models.CharField(max_length=120)
    category = models.CharField(
        max_length=20, choices=CATEGORY_CHOICES, default="events"
    )
    description = models.TextField()
    event_date = models.DateField(null=True, blank=True)
    location = models.CharField(max_length=120, blank=True)
    image = models.ImageField(
        upload_to="activities/%Y/%m/",
        blank=True,
        validators=[validate_image_extension, validate_image_size],
    )
    created_by = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="activities",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        verbose_name_plural = "activities"

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("activity_detail", args=[self.pk])

    @property
    def icon(self):
        return self.CATEGORY_ICONS.get(self.category, "📌")


# =========================================================
# IMAGE FILE CLEAN-UP
# (delete the old picture when it is replaced / record deleted)
# =========================================================

def _delete_file(fieldfile):
    if fieldfile and fieldfile.name:
        try:
            fieldfile.storage.delete(fieldfile.name)
        except OSError:
            pass


def _delete_replaced_file(sender, instance, field_name):
    if not instance.pk:
        return
    try:
        old = sender.objects.get(pk=instance.pk)
    except sender.DoesNotExist:
        return
    old_file = getattr(old, field_name)
    new_file = getattr(instance, field_name)
    if old_file and old_file.name != (new_file.name if new_file else ""):
        _delete_file(old_file)


@receiver(pre_save, sender=Student)
def student_replace_image(sender, instance, **kwargs):
    _delete_replaced_file(sender, instance, "profile_image")


@receiver(post_delete, sender=Student)
def student_delete_image(sender, instance, **kwargs):
    _delete_file(instance.profile_image)


@receiver(pre_save, sender=Activity)
def activity_replace_image(sender, instance, **kwargs):
    _delete_replaced_file(sender, instance, "image")


@receiver(post_delete, sender=Activity)
def activity_delete_image(sender, instance, **kwargs):
    _delete_file(instance.image)
