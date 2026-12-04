import dashboard.validators
import django.utils.timezone
from django.db import migrations, models

MARK_FIELDS = [
    "python_marks",
    "database_marks",
    "statistics_marks",
    "machine_learning_marks",
    "web_development_marks",
    "communication_marks",
    "attendance",
]


class Migration(migrations.Migration):

    dependencies = [
        ("dashboard", "0002_student_user"),
    ]

    operations = [
        migrations.AlterModelOptions(
            name="student",
            options={"ordering": ["student_id"]},
        ),
        migrations.AddField(
            model_name="student",
            name="phone",
            field=models.CharField(
                blank=True,
                max_length=15,
                validators=[dashboard.validators.validate_phone],
            ),
        ),
        migrations.AddField(
            model_name="student",
            name="date_of_birth",
            field=models.DateField(
                blank=True,
                null=True,
                validators=[dashboard.validators.validate_not_future],
            ),
        ),
        migrations.AddField(
            model_name="student",
            name="bio",
            field=models.TextField(blank=True, max_length=300),
        ),
        migrations.AddField(
            model_name="student",
            name="profile_image",
            field=models.ImageField(
                blank=True,
                upload_to="profiles/%Y/%m/",
                validators=[
                    dashboard.validators.validate_image_extension,
                    dashboard.validators.validate_image_size,
                ],
            ),
        ),
        migrations.AddField(
            model_name="student",
            name="created_at",
            field=models.DateTimeField(
                auto_now_add=True,
                default=django.utils.timezone.now,
            ),
            preserve_default=False,
        ),
        migrations.AlterField(
            model_name="student",
            name="name",
            field=models.CharField(
                max_length=100,
                validators=[dashboard.validators.validate_person_name],
            ),
        ),
    ] + [
        migrations.AlterField(
            model_name="student",
            name=field_name,
            field=models.IntegerField(
                default=0,
                validators=[dashboard.validators.validate_mark],
            ),
        )
        for field_name in MARK_FIELDS
    ]
