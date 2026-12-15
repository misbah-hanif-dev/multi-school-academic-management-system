from functools import wraps

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.views.decorators.http import require_POST
from django.utils.dateparse import parse_date
from django.db import transaction
from .models import Student, UserProfile, Question, Attendance


# ---- Role Home Pages ----

ROLE_HOME = {
    'school_admin': 'admin_dashboard',
    'teacher': 'teacher_dashboard',
    'student': 'student_dashboard',
}


# ---- Role Based Access Control ----

def role_required(*roles):
    def decorator(view):
        @wraps(view)
        @login_required
        def wrapper(request, *args, **kwargs):
            profile = getattr(request.user, 'userprofile', None)

            if not profile or profile.role not in roles:
                raise PermissionDenied

            request.profile = profile

            return view(request, *args, **kwargs)

        return wrapper

    return decorator


# ---- Home Page ----

def home(request):
    return render(request, 'home.html')


# ---- Login ----

def login_view(request):
    if request.method == 'POST':
        user = authenticate(
            request,
            username=request.POST.get('username'),
            password=request.POST.get('password'),
        )

        if user is None:
            messages.error(
                request,
                'Invalid username or password.'
            )
            return render(request, 'login.html')

        if user.is_superuser:
            login(request, user)
            return redirect('/admin/')

        profile = getattr(user, 'userprofile', None)

        if profile and profile.role in ROLE_HOME:
            login(request, user)
            return redirect(ROLE_HOME[profile.role])

        messages.error(
            request,
            'No role assigned to this account.'
        )

    return render(request, 'login.html')


# ---- Logout ----

@require_POST
def logout_view(request):
    logout(request)
    return redirect('login')


# ---- Dashboards ----

@role_required('school_admin')
def admin_dashboard(request):
    count = Student.objects.filter(
        school=request.profile.school
    ).count()

    return render(request, 'admin_dashboard.html', {
        'school': request.profile.school,
        'count': count,
    })


@role_required('teacher')
def teacher_dashboard(request):
    return render(request, 'teacher_dashboard.html', {
        'school': request.profile.school,
    })


@role_required('student')
def student_dashboard(request):
    return render(request, 'student_dashboard.html', {
        'school': request.profile.school,
    })


# ---- Student CRUD (School Admin Only) ----

@role_required('school_admin')
def student_list(request):
    students = Student.objects.filter(
        school=request.profile.school
    )

    return render(request, 'student_list.html', {
        'students': students,
        'school': request.profile.school,
    })


@role_required('school_admin')
def student_add(request):
    if request.method == 'POST':
        Student.objects.create(
            name=request.POST['name'],
            roll_number=request.POST['roll_number'],
            school=request.profile.school,
        )

        messages.success(request, 'Student added.')
        return redirect('student_list')

    return render(request, 'student_form.html', {
        'school': request.profile.school,
    })


@role_required('school_admin')
def student_edit(request, pk):
    student = get_object_or_404(
        Student,
        pk=pk,
        school=request.profile.school
    )

    if request.method == 'POST':
        student.name = request.POST['name']
        student.roll_number = request.POST['roll_number']
        student.save()

        messages.success(request, 'Student updated.')
        return redirect('student_list')

    return render(request, 'student_form.html', {
        'student': student,
        'school': request.profile.school,
    })


@role_required('school_admin')
@require_POST
def student_delete(request, pk):
    student = get_object_or_404(
        Student,
        pk=pk,
        school=request.profile.school
    )

    student.delete()

    messages.success(request, 'Student deleted.')
    return redirect('student_list')


# ---- Teacher Question Bank ----

@role_required('teacher')
def question_bank(request):
    questions = Question.objects.filter(
        school=request.profile.school
    ).select_related('subject').order_by(
        'subject__name',
        'id'
    )

    return render(request, 'question_bank.html', {
        'questions': questions,
        'school': request.profile.school,
    })


# ---- Smart Paper Generator ----

@role_required('teacher')
def generate_paper(request):
    if request.method == 'POST':

        selected_ids = request.POST.getlist('questions')

        selected_ids = list(dict.fromkeys(selected_ids))

        if not selected_ids:
            messages.error(
                request,
                'Please select at least one question.'
            )
            return redirect('question_bank')

        selected_questions = Question.objects.filter(
            id__in=selected_ids,
            school=request.profile.school
        ).select_related('subject')

        if selected_questions.count() != len(selected_ids):
            messages.error(
                request,
                'Invalid question selection.'
            )
            return redirect('question_bank')

        total_marks = sum(
            question.marks for question in selected_questions
        )

        return render(request, 'paper_preview.html', {
            'questions': selected_questions,
            'total_marks': total_marks,
            'school': request.profile.school,
            'show_answers': True,
        })

    return redirect('question_bank')


# ---- Teacher Attendance System ----
@role_required('teacher')
def mark_attendance(request):
    students = Student.objects.filter(school=request.profile.school)

    if request.method == 'POST':
        date = parse_date(request.POST.get('date', ''))

        if not date:
            messages.error(request, 'Please select a valid date.')
            return redirect('mark_attendance')

        saved = 0
        with transaction.atomic():
            for student in students:
                status = request.POST.get(f'status_{student.id}')
                if status in ['present', 'absent']:
                    Attendance.objects.update_or_create(
                        student=student,
                        date=date,
                        defaults={'status': status},
                    )
                    saved += 1

        if saved == 0:
            messages.error(request, 'Please select a status for at least one student.')
        else:
            messages.success(request, f'Attendance saved for {saved} student(s).')

        return redirect('mark_attendance')

    return render(request, 'mark_attendance.html', {
        'students': students,
        'school': request.profile.school,
    })
    # ---- Attendance Report ----

@role_required('teacher')
def attendance_report(request):

    attendance_records = Attendance.objects.filter(
        student__school=request.profile.school
    ).select_related('student').order_by(
        '-date',
        'student__name'
    )

    return render(request, 'attendance_report.html', {
        'attendance_records': attendance_records,
        'school': request.profile.school,
    })