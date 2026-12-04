from functools import wraps

from django.contrib import messages
from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Avg, Count, Q
from django.shortcuts import get_object_or_404, redirect, render

from .forms import (
    AccountForm,
    ActivityForm,
    LoginForm,
    ProfileForm,
    RegisterForm,
    StudentForm,
)
from .models import (
    DEFAULT_ACADEMIC_YEAR,
    DEFAULT_CLASS,
    DEFAULT_COURSE,
    DEFAULT_SEMESTER,
    MARKS_TOTAL,
    Activity,
    Student,
)
from .services import (
    AT_RISK_Q,
    TOP_TOTAL,
    analytics_context,
    performance_context,
)

STUDENTS_PER_PAGE = 8
ACTIVITIES_PER_PAGE = 6


# =========================================================
# HELPERS
# =========================================================

def staff_required(view_func):
    """Only logged-in staff members may open the view (others get 403)."""

    @login_required
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_staff:
            raise PermissionDenied("Only staff members can open this page.")
        return view_func(request, *args, **kwargs)

    return _wrapped


def paginate(request, queryset, per_page):
    """
    Split a queryset into pages.
    Invalid / out-of-range page numbers fall back to the nearest valid page.
    """
    paginator = Paginator(queryset, per_page)
    page_obj = paginator.get_page(request.GET.get("page"))
    page_obj.elided_range = list(
        paginator.get_elided_page_range(
            page_obj.number, on_each_side=1, on_ends=1
        )
    )
    return page_obj


# =========================================================
# PUBLIC PAGES
# =========================================================

def home(request):
    stats = Student.objects.aggregate(
        students=Count("id"),
        attendance=Avg("attendance", filter=Q(attendance__gt=0)),
    )
    return render(request, "dashboard/home.html", {
        "student_count": stats["students"],
        "avg_attendance": (
            round(stats["attendance"]) if stats["attendance"] else None
        ),
        "activity_count": Activity.objects.count(),
        "latest_activities": Activity.objects.all()[:3],
    })


def about(request):
    return render(request, "dashboard/about.html")


def campus(request):
    return render(request, "dashboard/campus.html")


# =========================================================
# AUTHENTICATION  (sign up / log in / log out)
# =========================================================

def student_register(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(
                request, "Registration successful! Please log in."
            )
            return redirect("student_login")
    else:
        form = RegisterForm()

    return render(request, "dashboard/auth/register.html", {"form": form})


class StudentLoginView(auth_views.LoginView):
    template_name = "dashboard/auth/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True

    def form_valid(self, form):
        response = super().form_valid(form)
        if not form.cleaned_data.get("remember_me"):
            # session ends when the browser is closed
            self.request.session.set_expiry(0)
        messages.success(
            self.request, f"Welcome back, {self.request.user.username}!"
        )
        return response


# =========================================================
# STUDENT DASHBOARD + PROFILE
# =========================================================

@login_required
def dashboard(request):
    student = Student.objects.filter(user=request.user).first()

    if student is None:
        if request.user.is_staff:
            return redirect("analytics")
        return render(request, "dashboard/dashboard.html", {"student": None})

    return render(request, "dashboard/dashboard.html",
                  performance_context(student))


@login_required
def profile(request):
    student = Student.objects.filter(user=request.user).first()
    return render(request, "dashboard/profile.html", {"student": student})


@login_required
def profile_edit(request):
    student = Student.objects.filter(user=request.user).first()
    if student is None:
        messages.info(
            request,
            "Your account has no student record, so there is no profile to edit.",
        )
        return redirect("profile")

    if request.method == "POST":
        profile_form = ProfileForm(request.POST, request.FILES, instance=student)
        account_form = AccountForm(request.POST, instance=request.user)
        if profile_form.is_valid() and account_form.is_valid():
            profile_form.save()
            account_form.save()
            messages.success(request, "Your profile was updated.")
            return redirect("profile")
    else:
        profile_form = ProfileForm(instance=student)
        account_form = AccountForm(instance=request.user)

    return render(request, "dashboard/profile_edit.html", {
        "student": student,
        "profile_form": profile_form,
        "account_form": account_form,
    })


# =========================================================
# STUDENTS  (staff CRUD + search + pagination)
# =========================================================

STUDENT_SORTS = {
    "id": "student_id",
    "-id": "-student_id",
    "name": "name",
    "-name": "-name",
    "average": "-marks_total",
    "low": "marks_total",
    "attendance": "-attendance",
}


@staff_required
def student_list(request):
    students = Student.objects.select_related("user").annotate(
        marks_total=MARKS_TOTAL
    )

    q = request.GET.get("q", "").strip()
    class_name = request.GET.get("class", "").strip()
    status = request.GET.get("status", "").strip()
    sort = request.GET.get("sort", "id")

    if q:
        students = students.filter(
            Q(name__icontains=q)
            | Q(student_id__icontains=q)
            | Q(course__icontains=q)
            | Q(user__username__icontains=q)
        )
    if class_name:
        students = students.filter(class_name=class_name)
    if status == "at_risk":
        students = students.filter(AT_RISK_Q)
    elif status == "top":
        students = students.filter(marks_total__gte=TOP_TOTAL)

    students = students.order_by(STUDENT_SORTS.get(sort, "student_id"), "id")

    classes = sorted(
        set(
            Student.objects.order_by()
            .values_list("class_name", flat=True)
            .distinct()
        )
    )

    return render(request, "dashboard/students/list.html", {
        "page_obj": paginate(request, students, STUDENTS_PER_PAGE),
        "q": q,
        "class_name": class_name,
        "status": status,
        "sort": sort if sort in STUDENT_SORTS else "id",
        "classes": classes,
    })


@staff_required
def student_detail(request, pk):
    student = get_object_or_404(Student.objects.select_related("user"), pk=pk)
    context = performance_context(student)
    context["staff_view"] = True
    return render(request, "dashboard/students/detail.html", context)


@staff_required
def student_create(request):
    if request.method == "POST":
        form = StudentForm(request.POST, request.FILES)
        if form.is_valid():
            student = form.save()
            messages.success(request, f"Student “{student.name}” was added.")
            return redirect("student_detail", pk=student.pk)
    else:
        form = StudentForm(initial={
            "student_id": Student.generate_student_id(),
            "course": DEFAULT_COURSE,
            "semester": DEFAULT_SEMESTER,
            "academic_year": DEFAULT_ACADEMIC_YEAR,
            "class_name": DEFAULT_CLASS,
        })

    return render(request, "dashboard/students/form.html", {
        "form": form,
        "title": "Add Student",
        "submit_label": "Create Student",
    })


@staff_required
def student_update(request, pk):
    student = get_object_or_404(Student, pk=pk)

    if request.method == "POST":
        form = StudentForm(request.POST, request.FILES, instance=student)
        if form.is_valid():
            form.save()
            messages.success(request, f"Student “{student.name}” was updated.")
            return redirect("student_detail", pk=student.pk)
    else:
        form = StudentForm(instance=student)

    return render(request, "dashboard/students/form.html", {
        "form": form,
        "student": student,
        "title": f"Edit {student.name}",
        "submit_label": "Save Changes",
    })


@staff_required
def student_delete(request, pk):
    student = get_object_or_404(Student.objects.select_related("user"), pk=pk)

    if request.method == "POST":
        name = student.name
        account = student.user
        # Optionally remove the login account too (never staff / yourself)
        remove_account = (
            request.POST.get("delete_user")
            and account is not None
            and not account.is_staff
            and account != request.user
        )
        if remove_account:
            account.delete()          # also deletes the student (CASCADE)
        else:
            student.delete()
        messages.success(request, f"Student “{name}” was deleted.")
        return redirect("student_list")

    return render(request, "dashboard/students/confirm_delete.html", {
        "student": student,
    })


@staff_required
def analytics(request):
    context = analytics_context()
    context["activity_total"] = Activity.objects.count()
    return render(request, "dashboard/analytics.html", context)


# =========================================================
# ACTIVITIES  (public list/detail, staff CRUD, pagination)
# =========================================================

def activity_list(request):
    activities = Activity.objects.all()

    q = request.GET.get("q", "").strip()
    category = request.GET.get("category", "").strip()

    if q:
        activities = activities.filter(
            Q(title__icontains=q)
            | Q(description__icontains=q)
            | Q(location__icontains=q)
        )
    valid_categories = {value for value, _ in Activity.CATEGORY_CHOICES}
    if category in valid_categories:
        activities = activities.filter(category=category)
    else:
        category = ""

    return render(request, "dashboard/activities/list.html", {
        "page_obj": paginate(request, activities, ACTIVITIES_PER_PAGE),
        "q": q,
        "category": category,
        "categories": Activity.CATEGORY_CHOICES,
    })


def activity_detail(request, pk):
    activity = get_object_or_404(Activity, pk=pk)
    return render(request, "dashboard/activities/detail.html", {
        "activity": activity,
    })


@staff_required
def activity_create(request):
    if request.method == "POST":
        form = ActivityForm(request.POST, request.FILES)
        if form.is_valid():
            activity = form.save(commit=False)
            activity.created_by = request.user
            activity.save()
            messages.success(request, "Activity was created.")
            return redirect("activity_detail", pk=activity.pk)
    else:
        form = ActivityForm()

    return render(request, "dashboard/activities/form.html", {
        "form": form,
        "title": "Add Activity",
        "submit_label": "Create Activity",
    })


@staff_required
def activity_update(request, pk):
    activity = get_object_or_404(Activity, pk=pk)

    if request.method == "POST":
        form = ActivityForm(request.POST, request.FILES, instance=activity)
        if form.is_valid():
            form.save()
            messages.success(request, "Activity was updated.")
            return redirect("activity_detail", pk=activity.pk)
    else:
        form = ActivityForm(instance=activity)

    return render(request, "dashboard/activities/form.html", {
        "form": form,
        "activity": activity,
        "title": f"Edit “{activity.title}”",
        "submit_label": "Save Changes",
    })


@staff_required
def activity_delete(request, pk):
    activity = get_object_or_404(Activity, pk=pk)

    if request.method == "POST":
        title = activity.title
        activity.delete()
        messages.success(request, f"Activity “{title}” was deleted.")
        return redirect("activity_list")

    return render(request, "dashboard/activities/confirm_delete.html", {
        "activity": activity,
    })
