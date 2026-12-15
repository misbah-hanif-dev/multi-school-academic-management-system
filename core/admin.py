from django.contrib import admin
from .models import School, Student, UserProfile

admin.site.register(School)
admin.site.register(Student)
admin.site.register(UserProfile)

from .models import Subject, Question

admin.site.register(Subject)
admin.site.register(Question)
from .models import Attendance
@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ('student', 'date', 'status')
    list_filter = ('date', 'status')
    search_fields = ('student__name',)