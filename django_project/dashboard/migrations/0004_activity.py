import dashboard.validators
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


# Activities that used to be hard-coded in the HTML page.
# (listed oldest-first so the first one appears first on the website)
SEED_ACTIVITIES = [
    ("cultural", "Cultural Events",
     "Participate in dance, music, theatre and other cultural activities."),
    ("sports", "Sports Activities",
     "Take part in sports and fitness activities and develop teamwork skills."),
    ("technology", "Technology Events",
     "Explore coding, technology, innovation and other technical activities."),
    ("events", "Student Events",
     "Join student events, competitions and programmes organised on campus."),
    ("academic", "Academic Activities",
     "Improve your knowledge through seminars, workshops and academic programmes."),
    ("social", "Social Activities",
     "Participate in activities that promote teamwork, leadership and social responsibility."),
    ("technology", "Coding Hackathon",
     "A 24-hour team hackathon to build creative solutions using Python and web technologies."),
    ("sports", "Annual Sports Day",
     "Track and field events, team games and prizes for the best performers."),
    ("academic", "Career Guidance Workshop",
     "Learn about careers in data science, resume building and interview skills."),
]


def seed_activities(apps, schema_editor):
    Activity = apps.get_model("dashboard", "Activity")
    if Activity.objects.exists():
        return
    # create in reverse so the first item has the newest timestamp
    for category, title, description in reversed(SEED_ACTIVITIES):
        Activity.objects.create(
            category=category, title=title, description=description
        )


def remove_seed_activities(apps, schema_editor):
    Activity = apps.get_model("dashboard", "Activity")
    Activity.objects.filter(
        title__in=[title for _, title, _ in SEED_ACTIVITIES]
    ).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("dashboard", "0003_student_profile_validators"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="Activity",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("title", models.CharField(max_length=120)),
                ("category", models.CharField(
                    choices=[
                        ("cultural", "Cultural"),
                        ("sports", "Sports"),
                        ("technology", "Technology"),
                        ("events", "Events"),
                        ("academic", "Academic"),
                        ("social", "Social"),
                    ],
                    default="events",
                    max_length=20,
                )),
                ("description", models.TextField()),
                ("event_date", models.DateField(blank=True, null=True)),
                ("location", models.CharField(blank=True, max_length=120)),
                ("image", models.ImageField(
                    blank=True,
                    upload_to="activities/%Y/%m/",
                    validators=[
                        dashboard.validators.validate_image_extension,
                        dashboard.validators.validate_image_size,
                    ],
                )),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("created_by", models.ForeignKey(
                    blank=True,
                    null=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    related_name="activities",
                    to=settings.AUTH_USER_MODEL,
                )),
            ],
            options={
                "verbose_name_plural": "activities",
                "ordering": ["-created_at", "-id"],
            },
        ),
        migrations.RunPython(seed_activities, remove_seed_activities),
    ]
