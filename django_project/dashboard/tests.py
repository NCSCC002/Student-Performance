import io
import shutil
import tempfile

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from .forms import ProfileForm, RegisterForm, StudentForm
from .models import Activity, Student, grade_for

TEMP_MEDIA = tempfile.mkdtemp()


def make_image(name="photo.png", size=(60, 60), fmt="PNG"):
    buffer = io.BytesIO()
    Image.new("RGB", size, "blue").save(buffer, fmt)
    return SimpleUploadedFile(name, buffer.getvalue(), content_type="image/png")


def student_data(**overrides):
    data = {
        "student_id": "STU2026900",
        "name": "Test Student",
        "course": "B.Sc Data Science",
        "semester": "Semester 4",
        "academic_year": "2026 - 2027",
        "class_name": "Data Science A",
        "python_marks": 80, "database_marks": 70, "statistics_marks": 60,
        "machine_learning_marks": 90, "web_development_marks": 75,
        "communication_marks": 85, "attendance": 88,
    }
    data.update(overrides)
    return data


@override_settings(MEDIA_ROOT=TEMP_MEDIA)
class BaseTestCase(TestCase):

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEMP_MEDIA, ignore_errors=True)

    def setUp(self):
        self.staff = User.objects.create_user("teacher", "t@example.com", "pass12345", is_staff=True)
        self.user = User.objects.create_user("stud1", "s1@example.com", "pass12345")
        self.student = Student.objects.create(user=self.user, **student_data())


class ModelTests(BaseTestCase):

    def test_average_and_grade(self):
        self.assertEqual(self.student.total_marks, 460)
        self.assertEqual(self.student.average, 76.7)
        self.assertEqual(self.student.grade, "B+")

    def test_grade_boundaries(self):
        self.assertEqual(
            [grade_for(m) for m in (95, 85, 75, 65, 55, 10)],
            ["A+", "A", "B+", "B", "C", "F"],
        )

    def test_student_id_generation_never_reuses(self):
        first = Student.generate_student_id()
        Student.objects.create(**student_data(student_id=first, name="Another One"))
        self.assertNotEqual(Student.generate_student_id(), first)

    def test_initials(self):
        self.assertEqual(self.student.initials, "TS")


class AuthTests(BaseTestCase):

    def register_payload(self, **overrides):
        data = {
            "full_name": "New Person", "username": "newperson",
            "email": "new@example.com",
            "password1": "StrongPass#2026", "password2": "StrongPass#2026",
        }
        data.update(overrides)
        return data

    def test_register_creates_user_and_student(self):
        response = self.client.post(reverse("student_register"), self.register_payload())
        self.assertRedirects(response, reverse("student_login"))
        user = User.objects.get(username="newperson")
        self.assertTrue(Student.objects.filter(user=user, name="New Person").exists())

    def test_register_rejects_duplicate_email_and_weak_password(self):
        form = RegisterForm(self.register_payload(email="S1@example.com"))
        self.assertIn("email", form.errors)
        form = RegisterForm(self.register_payload(password1="12345", password2="12345"))
        self.assertIn("password2", form.errors)

    def test_register_rejects_digits_in_name(self):
        form = RegisterForm(self.register_payload(full_name="Bad123"))
        self.assertIn("full_name", form.errors)

    def test_login_and_logout(self):
        response = self.client.post(reverse("student_login"),
                                    {"username": "stud1", "password": "pass12345"})
        self.assertRedirects(response, reverse("dashboard"))
        response = self.client.post(reverse("student_logout"))
        self.assertRedirects(response, reverse("home"))
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 302)

    def test_wrong_password_shows_error(self):
        response = self.client.post(reverse("student_login"),
                                    {"username": "stud1", "password": "nope"})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].non_field_errors())

    def test_dashboard_requires_login(self):
        response = self.client.get(reverse("dashboard"))
        self.assertRedirects(response, f"{reverse('student_login')}?next={reverse('dashboard')}")


class DashboardTests(BaseTestCase):

    def test_dashboard_context(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["rank"], 1)
        self.assertEqual(len(response.context["rows"]), 6)

    def test_staff_without_student_goes_to_analytics(self):
        self.client.force_login(self.staff)
        self.assertRedirects(self.client.get(reverse("dashboard")), reverse("analytics"))


class StudentCrudTests(BaseTestCase):

    def test_students_cannot_open_staff_pages(self):
        self.client.force_login(self.user)
        for name in ("student_list", "student_create", "analytics"):
            self.assertEqual(self.client.get(reverse(name)).status_code, 403)

    def test_create_update_delete(self):
        self.client.force_login(self.staff)
        response = self.client.post(reverse("student_create"), student_data(student_id="stu2026777"))
        created = Student.objects.get(student_id="STU2026777")   # upper-cased
        self.assertRedirects(response, reverse("student_detail", args=[created.pk]))

        response = self.client.post(reverse("student_update", args=[created.pk]),
                                    student_data(student_id="STU2026777", name="Renamed"))
        created.refresh_from_db()
        self.assertEqual(created.name, "Renamed")

        self.client.post(reverse("student_delete", args=[created.pk]))
        self.assertFalse(Student.objects.filter(pk=created.pk).exists())

    def test_marks_must_be_between_0_and_100(self):
        form = StudentForm(student_data(python_marks=101, attendance=-1))
        self.assertIn("python_marks", form.errors)
        self.assertIn("attendance", form.errors)

    def test_duplicate_student_id_rejected(self):
        form = StudentForm(student_data(student_id=self.student.student_id))
        self.assertIn("student_id", form.errors)

    def test_delete_with_account(self):
        self.client.force_login(self.staff)
        self.client.post(reverse("student_delete", args=[self.student.pk]), {"delete_user": "1"})
        self.assertFalse(User.objects.filter(username="stud1").exists())


class PaginationTests(BaseTestCase):

    def test_student_list_is_paginated_and_keeps_filters(self):
        for i in range(20):
            Student.objects.create(**student_data(student_id=f"STU20267{i:02d}", name=f"Pupil {chr(65 + i)}"))
        self.client.force_login(self.staff)

        response = self.client.get(reverse("student_list"))
        self.assertEqual(len(response.context["page_obj"]), 8)
        self.assertEqual(response.context["page_obj"].paginator.num_pages, 3)

        response = self.client.get(reverse("student_list"), {"q": "Pupil", "page": 2})
        self.assertEqual(response.context["page_obj"].number, 2)
        self.assertContains(response, "q=Pupil")

    def test_bad_page_number_falls_back(self):
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(reverse("student_list"), {"page": "abc"}).status_code, 200)
        self.assertEqual(self.client.get(reverse("student_list"), {"page": 999}).status_code, 200)

    def test_seeded_activities_are_paginated(self):
        response = self.client.get(reverse("activity_list"))
        self.assertEqual(response.context["page_obj"].paginator.count, 9)
        self.assertEqual(len(response.context["page_obj"]), 6)


class ProfileTests(BaseTestCase):

    def test_upload_and_replace_profile_image(self):
        self.client.force_login(self.user)
        payload = {"name": "Test Student", "email": "s1@example.com", "phone": "",
                   "bio": "Hi", "profile_image": make_image("a.png")}
        self.assertRedirects(self.client.post(reverse("profile_edit"), payload), reverse("profile"))
        self.student.refresh_from_db()
        first_path = self.student.profile_image.path
        self.assertTrue(first_path.endswith(".png"))

        payload["profile_image"] = make_image("b.png")
        self.client.post(reverse("profile_edit"), payload)
        self.student.refresh_from_db()
        self.assertNotEqual(self.student.profile_image.path, first_path)

    def test_rejects_non_image_and_wrong_extension(self):
        bad = SimpleUploadedFile("evil.txt", b"not an image", content_type="text/plain")
        form = ProfileForm({"name": "Test Student"}, {"profile_image": bad}, instance=self.student)
        self.assertIn("profile_image", form.errors)

        wrong_ext = make_image("photo.gif")
        form = ProfileForm({"name": "Test Student"}, {"profile_image": wrong_ext}, instance=self.student)
        self.assertIn("profile_image", form.errors)

    def test_invalid_phone_rejected(self):
        form = ProfileForm({"name": "Test Student", "phone": "abc"}, instance=self.student)
        self.assertIn("phone", form.errors)

    def test_future_birth_date_rejected(self):
        form = ProfileForm({"name": "Test Student", "date_of_birth": "2999-01-01"}, instance=self.student)
        self.assertIn("date_of_birth", form.errors)

    def test_email_must_be_unique(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse("profile_edit"),
                                    {"name": "Test Student", "email": "t@example.com"})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["account_form"].errors)


class ActivityCrudTests(BaseTestCase):

    def test_public_can_view_but_not_create(self):
        self.assertEqual(self.client.get(reverse("activity_list")).status_code, 200)
        self.assertEqual(self.client.get(reverse("activity_create")).status_code, 302)  # -> login
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(reverse("activity_create")).status_code, 403)

    def test_staff_crud(self):
        self.client.force_login(self.staff)
        response = self.client.post(reverse("activity_create"), {
            "title": "Quiz Night", "category": "events",
            "description": "A fun quiz for everyone on campus.",
        })
        activity = Activity.objects.get(title="Quiz Night")
        self.assertEqual(activity.created_by, self.staff)
        self.assertRedirects(response, reverse("activity_detail", args=[activity.pk]))

        self.client.post(reverse("activity_update", args=[activity.pk]), {
            "title": "Quiz Night 2", "category": "events",
            "description": "A fun quiz for everyone on campus.",
        })
        activity.refresh_from_db()
        self.assertEqual(activity.title, "Quiz Night 2")

        self.client.post(reverse("activity_delete", args=[activity.pk]))
        self.assertFalse(Activity.objects.filter(pk=activity.pk).exists())

    def test_short_description_rejected(self):
        self.client.force_login(self.staff)
        response = self.client.post(reverse("activity_create"),
                                    {"title": "Hello", "category": "events", "description": "short"})
        self.assertEqual(response.status_code, 200)
        self.assertIn("description", response.context["form"].errors)

    def test_category_filter_and_search(self):
        response = self.client.get(reverse("activity_list"), {"category": "sports"})
        self.assertTrue(all(a.category == "sports" for a in response.context["page_obj"]))
        response = self.client.get(reverse("activity_list"), {"q": "hackathon"})
        self.assertEqual(response.context["page_obj"].paginator.count, 1)
