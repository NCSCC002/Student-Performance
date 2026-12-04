from django.contrib import admin

from .models import Activity, Student


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = (
        "student_id", "name", "course", "class_name",
        "semester", "attendance", "user",
    )
    list_filter = ("course", "class_name", "semester")
    search_fields = ("student_id", "name", "course", "user__username")
    list_per_page = 20


@admin.register(Activity)
class ActivityAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "event_date", "location", "created_at")
    list_filter = ("category",)
    search_fields = ("title", "description", "location")
    list_per_page = 20
