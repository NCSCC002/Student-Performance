"""
Student-performance calculations (kept out of views.py so views stay small).
"""

from django.db.models import Avg, Count, Q

from .models import (
    ATTENDANCE_REQUIRED,
    GRADE_CLASSES,
    MARKS_TOTAL,
    PASS_MARK,
    SUBJECT_COUNT,
    SUBJECTS,
    Student,
    grade_for,
)

# Filters used on querysets annotated with  marks_total=MARKS_TOTAL
AT_RISK_Q = (
    Q(marks_total__gt=0, marks_total__lt=PASS_MARK * SUBJECT_COUNT)
    | Q(attendance__gt=0, attendance__lt=ATTENDANCE_REQUIRED)
)
TOP_TOTAL = 85 * SUBJECT_COUNT   # overall average of 85% or more

GRADE_ORDER = ["A+", "A", "B+", "B", "C", "F"]


def _level(mark):
    if mark >= 75:
        return "good"
    if mark >= PASS_MARK:
        return "mid"
    return "low"


# =========================================================
# SINGLE STUDENT (dashboard + staff detail page)
# =========================================================

def _next_grade_hint(student):
    """Tell the student how far the next grade is (None if already A+)."""
    average = student.average
    thresholds_above = [t for t in (50, 60, 70, 80, 90) if t > average]
    if not thresholds_above:
        return None
    target = thresholds_above[0]
    return (
        f"You need about {round(target - average, 1)} more marks on average "
        f"to reach grade {grade_for(target)}."
    )


def build_insights(student, rows):
    insights = []

    if not student.has_marks:
        insights.append({
            "level": "info",
            "text": "No marks have been recorded yet. Your results will "
                    "appear here once your teacher enters them.",
        })
    else:
        best = max(rows, key=lambda r: r["marks"])
        worst = min(rows, key=lambda r: r["marks"])
        insights.append({
            "level": "success",
            "text": f"Strongest subject: {best['label']} "
                    f"({best['marks']}/100).",
        })
        if worst["marks"] != best["marks"]:
            insights.append({
                "level": "info",
                "text": f"Most room to grow: {worst['label']} "
                        f"({worst['marks']}/100).",
            })
        failing = [r["label"] for r in rows if r["marks"] < PASS_MARK]
        if failing:
            insights.append({
                "level": "warning",
                "text": f"Below the pass mark ({PASS_MARK}): "
                        + ", ".join(failing)
                        + ". Plan extra revision time for these.",
            })
        hint = _next_grade_hint(student)
        if hint:
            insights.append({"level": "info", "text": hint})

    if student.attendance == 0:
        insights.append({
            "level": "info",
            "text": "No attendance has been recorded yet.",
        })
    elif student.attendance < ATTENDANCE_REQUIRED:
        insights.append({
            "level": "warning",
            "text": f"Attendance is {student.attendance}%, below the "
                    f"required {ATTENDANCE_REQUIRED}%. Attend more classes "
                    "to stay eligible for exams.",
        })
    elif student.attendance >= 90:
        insights.append({
            "level": "success",
            "text": f"Excellent attendance ({student.attendance}%). "
                    "Keep it up!",
        })

    return insights


def build_achievements(student, rows):
    achievements = []
    for row in rows:
        if row["marks"] >= 90:
            achievements.append({
                "icon": "🏆",
                "title": "Excellent Performance",
                "text": f"{row['label']} — {row['marks']}%",
            })
    if student.attendance >= 90:
        achievements.append({
            "icon": "⭐",
            "title": "Excellent Attendance",
            "text": f"Attendance is {student.attendance}%.",
        })
    if student.average >= 85:
        achievements.append({
            "icon": "🎯",
            "title": "Top Performer",
            "text": f"Overall average is {student.average}%.",
        })
    return achievements


def performance_context(student):
    """Everything the performance template needs for one student."""
    classmates = Student.objects.filter(class_name=student.class_name)
    class_size = classmates.count()

    rank = (
        classmates.annotate(marks_total=MARKS_TOTAL)
        .filter(marks_total__gt=student.total_marks)
        .count()
        + 1
    )

    averages = classmates.aggregate(
        avg_attendance=Avg("attendance"),
        **{f"avg_{field}": Avg(field) for field, _ in SUBJECTS},
    )

    rows = []
    for field, label in SUBJECTS:
        mark = getattr(student, field)
        class_avg = averages.get(f"avg_{field}") or 0
        diff = round(mark - class_avg, 1)
        rows.append({
            "label": label,
            "marks": mark,
            "grade": grade_for(mark),
            "grade_class": GRADE_CLASSES[grade_for(mark)],
            "level": _level(mark),
            "class_avg": round(class_avg, 1),
            "diff_text": f"{diff:+.1f}",
            "diff_class": "up" if diff > 0 else ("down" if diff < 0 else "even"),
        })

    return {
        "student": student,
        "rows": rows,
        "insights": build_insights(student, rows),
        "achievements": build_achievements(student, rows),
        "rank": rank,
        "class_size": class_size,
        "class_avg_attendance": round(averages["avg_attendance"] or 0, 1),
        "attendance_ok": student.attendance >= ATTENDANCE_REQUIRED,
        "attendance_required": ATTENDANCE_REQUIRED,
    }


# =========================================================
# WHOLE CLASS (staff analytics page)
# =========================================================

def analytics_context():
    all_students = Student.objects.annotate(marks_total=MARKS_TOTAL)
    with_marks = all_students.filter(marks_total__gt=0)

    total_students = all_students.count()
    marked_count = with_marks.count()

    overall = with_marks.aggregate(avg_total=Avg("marks_total"))
    overall_avg = (
        round(overall["avg_total"] / SUBJECT_COUNT, 1)
        if overall["avg_total"] else 0
    )

    attendance = Student.objects.filter(attendance__gt=0).aggregate(
        avg=Avg("attendance")
    )
    avg_attendance = round(attendance["avg"] or 0, 1)

    # average mark per subject (students with marks only)
    sub_avgs = with_marks.aggregate(
        **{f"avg_{field}": Avg(field) for field, _ in SUBJECTS}
    )
    subject_rows = sorted(
        (
            {
                "label": label,
                "avg": round(sub_avgs[f"avg_{field}"] or 0, 1),
            }
            for field, label in SUBJECTS
        ),
        key=lambda r: r["avg"],
        reverse=True,
    )

    # grade distribution
    counts = {grade: 0 for grade in GRADE_ORDER}
    passed = 0
    for total in with_marks.values_list("marks_total", flat=True):
        average = total / SUBJECT_COUNT
        counts[grade_for(average)] += 1
        if average >= PASS_MARK:
            passed += 1
    grade_rows = [
        {
            "grade": g,
            "grade_class": GRADE_CLASSES[g],
            "count": counts[g],
            "percent": round(counts[g] * 100 / marked_count) if marked_count else 0,
        }
        for g in GRADE_ORDER
    ]

    at_risk_qs = all_students.filter(AT_RISK_Q)

    return {
        "total_students": total_students,
        "marked_count": marked_count,
        "overall_avg": overall_avg,
        "avg_attendance": avg_attendance,
        "pass_rate": round(passed * 100 / marked_count) if marked_count else 0,
        "subject_rows": subject_rows,
        "grade_rows": grade_rows,
        "top_students": with_marks.order_by("-marks_total", "name")[:5],
        "at_risk_students": at_risk_qs.order_by("marks_total", "name")[:8],
        "at_risk_count": at_risk_qs.count(),
    }
