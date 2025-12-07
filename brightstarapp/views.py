# brightstarapp/views.py

from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from django.db.models import Avg, Q
from django.contrib.auth.hashers import make_password

import json

from .models import (
    CustomUser,
    StudentProfile,
    TeacherProfile,
    Subject,
    Exam,
    ExamResult
)
from .forms import ForcePasswordResetForm

# -----------------------------
# AUTHENTICATION
# -----------------------------
def login_view(request):
    if request.method == "POST":
        email = request.POST.get("email")
        password = request.POST.get("password")
        selected_role = request.POST.get("role")
        try:
            user_obj = CustomUser.objects.get(email=email)
            user = authenticate(request, username=user_obj.username, password=password)
        except CustomUser.DoesNotExist:
            user = None

        if user:
            if user.role != selected_role:
                messages.error(request, f"You cannot log in as {selected_role}.")
            else:
                login(request, user)
                if user.force_password_reset:
                    return redirect('password_reset_first_login')
                if user.role == 'admin':
                    return redirect('admin_dashboard')

                elif user.role == 'teacher':
                    return redirect('teacher_dashboard')
                elif user.role == 'student':
                    return redirect('student_dashboard')
        else:
            messages.error(request, "Invalid email or password.")
    return render(request, "dashboard/index.html")


def logout_view(request):
    logout(request)
    return redirect('login')  # ✅ no namespace



# -----------------------------
# FORCE PASSWORD RESET
# -----------------------------
@login_required
def password_reset_first_login(request):
    if not request.user.force_password_reset:
        return redirect('login')  # ✅ no namespace


    if request.method == "POST":
        form = ForcePasswordResetForm(request.POST)
        if form.is_valid():
            request.user.set_password(form.cleaned_data['new_password'])
            request.user.force_password_reset = False
            request.user.save()
            messages.success(request, "Password updated successfully. Please log in again.")
            logout(request)
            return redirect('login')  # ✅ no namespace

    else:
        form = ForcePasswordResetForm()
    return render(request, "dashboard/force_password_reset.html", {"form": form})


# -----------------------------
# USER MANAGEMENT
# -----------------------------
@login_required
def fetch_users(request):
    if request.user.role != "admin":
        return JsonResponse({"error": "Unauthorized"}, status=403)
    users = CustomUser.objects.all().values("id", "username", "email", "role")
    return JsonResponse(list(users), safe=False)


@csrf_exempt
@login_required
def add_user(request):
    """Add a new user with role-specific fields"""
    if request.user.role != "admin":
        return JsonResponse({"success": False, "message": "Unauthorized"}, status=403)

    data = parse_data(request)
    first_name = data.get("first_name")
    last_name = data.get("last_name")
    email = data.get("email")
    password = data.get("password")
    role = data.get("role")

    # Basic required fields
    if not all([first_name, last_name, email, password, role]):
        return JsonResponse({"success": False, "message": "All fields required"})

    # Role-specific validation
    if role == "student":
        if not data.get("class_id") or not data.get("gender") or not data.get("parent_email"):
            return JsonResponse({"success": False, "message": "Student requires class, gender, and parent email"})
    elif role == "teacher":
        if not data.get("assigned_subject"):
            return JsonResponse({"success": False, "message": "Teacher requires at least one assigned subject"})

    # Check for duplicate email
    if CustomUser.objects.filter(email=email).exists():
        return JsonResponse({"success": False, "message": "Email already exists"})

    # Create user
    username = f"{first_name} {last_name}"
    user = CustomUser.objects.create(
        username=username,
        email=email,
        password=make_password(password),
        role=role,
        force_password_reset=True
    )

    # Create profile based on role
    if role == "student":
        class_obj = SchoolClass.objects.filter(id=data.get("class_id")).first()
        StudentProfile.objects.create(
            user=user,
            first_name=first_name,
            last_name=last_name,
            gender=data.get("gender"),
            parent_email=data.get("parent_email"),
            class_name=class_obj
        )
    elif role == "teacher":
        teacher = TeacherProfile.objects.create(user=user)
        subject_ids = data.getlist("assigned_subject") if hasattr(data, "getlist") else [data.get("assigned_subject")]
        subjects = Subject.objects.filter(id__in=subject_ids)
        teacher.subjects.set(subjects)

    return JsonResponse({"success": True, "message": "User added", "user_id": user.id})


@require_POST
@login_required
def update_user(request):
    if request.user.role != "admin":
        return JsonResponse({"error": "Unauthorized"}, status=403)

    data = json.loads(request.body)
    user = CustomUser.objects.get(id=data['id'])
    user.username = data['username']
    user.email = data['email']
    user.role = data['role']
    user.save()

    return JsonResponse({"success": True})


@require_POST
@login_required
def delete_user(request):
    if request.user.role != "admin":
        return JsonResponse({"error": "Unauthorized"}, status=403)

    data = json.loads(request.body)
    user = CustomUser.objects.get(id=data['id'])
    user.delete()
    return JsonResponse({"success": True})


# -----------------------------
# DASHBOARDS
# -----------------------------
@login_required
def admin_dashboard(request):
    if request.user.role != 'admin':
        return redirect('dashboard:login')

    total_students = StudentProfile.objects.count()
    total_teachers = CustomUser.objects.filter(role='teacher').count()
    total_subjects = Subject.objects.count()
    total_exams = Exam.objects.count()

    students_qs = StudentProfile.objects.all().prefetch_related('exam_results')
    students_data = []

    for student in students_qs:
        results = student.exam_results.all()
        avg_score = results.aggregate(avg_score=Avg('score'))['avg_score'] or 0
        at_risk = avg_score < 50 if results.exists() else False
        students_data.append({
            "id": student.id,
            "first_name": student.first_name,
            "last_name": student.last_name,
            "class_name": getattr(student, "class_name", "N/A"),
            "avg_score": round(avg_score, 2),
            "at_risk": at_risk
        })

    school_average = ExamResult.objects.aggregate(avg=Avg('score'))['avg'] or 0
    students_at_risk = sum(1 for s in students_data if s['at_risk'])

    context = {
        "total_students": total_students,
        "total_teachers": total_teachers,
        "total_subjects": total_subjects,
        "total_exams": total_exams,
        "students_at_risk": students_at_risk,
        "school_average": round(school_average, 2),
        "students": students_data,
        "subjects": Subject.objects.all(),
        "exams": Exam.objects.all(),
        "logged_in_user_email": request.user.email,
        "logged_in_user_role": request.user.role,
    }
    return render(request, "dashboard/admin_dashboard.html", context)


@login_required
def teacher_dashboard(request):
    if request.user.role != 'teacher':
        return redirect('dashboard:login')

    teacher = request.user.teacher_profile
    subjects_taught = teacher.subjects.all()
    exam_results = ExamResult.objects.filter(subject__in=subjects_taught).select_related(
        'student', 'subject', 'exam'
    )

    students = StudentProfile.objects.filter(
        id__in=exam_results.values_list("student_id", flat=True)
    ).distinct()

    summary = []
    for student in students:
        results = exam_results.filter(student=student)
        avg_score = results.aggregate(avg_score=Avg('score'))['avg_score'] or 0
        status = "Pass" if avg_score >= 50 else "Fail" if results.exists() else "No Results"
        summary.append({
            "student_id": student.id,
            "student_name": f"{student.first_name} {student.last_name}",
            "avg_score": avg_score,
            "status": status
        })

    context = {
        "teacher": teacher,
        "subjects": subjects_taught,
        "students": students,
        "summary": summary,
        "exam_results": exam_results,
        "user_role": request.user.role,  # <-- add this
    }
    return render(request, "dashboard/teacher_dashboard.html", context)


@login_required
def student_dashboard(request):
    if request.user.role != 'student':
        return redirect('dashboard:login')

    student = request.user.student_profile
    exam_results_qs = ExamResult.objects.filter(student=student, released=True).select_related('subject', 'exam')

    if exam_results_qs.exists():
        overall_avg = round(sum(float(r.score) for r in exam_results_qs) / exam_results_qs.count(), 2)
        last_exam = exam_results_qs.order_by('-date').first()
        last_exam_score = {
            "score": float(last_exam.score),
            "subject": last_exam.subject.name,
            "date": last_exam.date.strftime("%Y-%m-%d")
        }
    else:
        overall_avg = 'Incomplete'
        last_exam_score = {"score": 'Incomplete', "subject": 'N/A', "date": 'N/A'}

    exam_results = [{
        "subject": r.subject.name,
        "exam": r.exam.name,
        "score": float(r.score),
        "date": r.date.strftime("%Y-%m-%d"),
        "comment": r.comment or "No comment"
    } for r in exam_results_qs]

    context = {
        "student_profile": {
            "first_name": student.first_name,
            "last_name": student.last_name,
            "class_name": student.class_name,
            "overallAverage": overall_avg,
            "lastExamScore": last_exam_score
        },
        "exam_results": exam_results,
        "subjects": list(Subject.objects.all().values('name')),
        "exams": list(Exam.objects.all().values('name')),
    }
    return render(request, "dashboard/student_dashboard.html", context)


# -----------------------------
# EXAM RESULTS MANAGEMENT
# -----------------------------
@login_required
@require_POST
@csrf_exempt
def add_exam_result(request):
    user = request.user
    try:
        data = json.loads(request.body)
        student_id = data.get("student_id")
        subject_id = data.get("subject_id")
        exam_id = data.get("exam_id")
        score = data.get("score")
        comment = data.get("comment", "")
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    if not all([student_id, subject_id, exam_id, score]):
        return JsonResponse({"error": "Missing required fields"}, status=400)

    try:
        student = StudentProfile.objects.get(id=student_id)
        subject = Subject.objects.get(id=subject_id)
        exam = Exam.objects.get(id=exam_id)
    except (StudentProfile.DoesNotExist, Subject.DoesNotExist, Exam.DoesNotExist):
        return JsonResponse({"error": "Invalid IDs provided"}, status=400)

    if user.role == "teacher" and subject not in user.teacher_profile.subjects.all():
        return JsonResponse({"error": "Cannot add marks for subjects you don't teach"}, status=403)
    elif user.role not in ["teacher", "admin"]:
        return JsonResponse({"error": "Unauthorized"}, status=403)

    ExamResult.objects.update_or_create(
        student=student,
        subject=subject,
        exam=exam,
        defaults={"score": score, "comment": comment}
    )
    return JsonResponse({"success": True, "message": "Exam result saved."})


# -----------------------------
# TEACHER API
# -----------------------------
@login_required
def teacher_students_subjects(request):
    if request.user.role != "teacher":
        return JsonResponse({"error": "Unauthorized"}, status=403)

    teacher = request.user.teacher_profile
    subjects = teacher.subjects.all()
    students = StudentProfile.objects.all()
    exams = Exam.objects.all()

    summary = []
    for student in students:
        results = ExamResult.objects.filter(student=student, subject__in=subjects)
        avg_score = results.aggregate(avg_score=Avg('score'))['avg_score'] or 0
        status = "Pass" if avg_score >= 50 else "Fail" if results.exists() else "No Results"
        summary.append({
            "student_id": student.id,
            "student_name": f"{student.first_name} {student.last_name}",
            "avg_score": avg_score,
            "status": status
        })

    return JsonResponse({
        "subjects": [{"id": s.id, "name": s.name} for s in subjects],
        "students": [{"id": s.id, "name": f"{s.first_name} {s.last_name}"} for s in students],
        "exams": [{"id": e.id, "name": e.name} for e in exams],
        "summary": summary
    })


@login_required
def teacher_student_details(request, student_id):
    if request.user.role != "teacher":
        return JsonResponse({"error": "Unauthorized"}, status=403)

    teacher = request.user.teacher_profile
    subjects = teacher.subjects.all()

    try:
        student = StudentProfile.objects.get(id=student_id)
    except StudentProfile.DoesNotExist:
        return JsonResponse({"error": "Student not found"}, status=404)

    exam_results = ExamResult.objects.filter(student=student, subject__in=subjects).select_related('subject', 'exam')
    records = [{
        "subject": r.subject.name,
        "exam": r.exam.name,
        "score": float(r.score),
        "comment": r.comment or "",
        "date": r.date.strftime("%Y-%m-%d"),
        "status": "Pass" if r.score >= 50 else "Fail"
    } for r in exam_results]

    return JsonResponse({
        "student_id": student.id,
        "student_name": f"{student.first_name} {student.last_name}",
        "records": records
    })


# -----------------------------
# ADMIN EXAM RESULT MANAGEMENT
# -----------------------------
def release_results(request):
    exam_id = request.GET.get("exam_id")
    try:
        if exam_id:
            ExamResult.objects.filter(exam_id=exam_id).update(released=True)
        else:
            ExamResult.objects.all().update(released=True)
        return JsonResponse({"success": True})
    except Exception as e:
        return JsonResponse({"success": False, "error": str(e)})


def unrelease_results(request):
    exam_id = request.GET.get("exam_id")
    try:
        if exam_id:
            ExamResult.objects.filter(exam_id=exam_id).update(released=False)
        else:
            ExamResult.objects.all().update(released=False)
        return JsonResponse({"success": True})
    except Exception as e:
        return JsonResponse({"success": False, "error": str(e)})


# -----------------------------
# REPORTS & MISC
# -----------------------------
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from .models import StudentProfile, ExamResult


@login_required
def generate_report(request, reports=None):
    user = request.user
    search_query = (request.GET.get("search") or "").strip()
    selected_class = request.GET.get("class")  # <-- get class filter

    students_qs = StudentProfile.objects.select_related("user", "class_name")

    # Permissions
    if user.is_superuser:
        pass  # all students
    elif hasattr(user, "teacher_profile"):
        teacher = user.teacher_profile
        students_qs = students_qs.filter(class_name__in=teacher.classes.all())
    elif hasattr(user, "student_profile"):
        students_qs = students_qs.filter(pk=user.student_profile.pk)
    else:
        students_qs = students_qs.none()

    # Filter by search
    if search_query:
        students_qs = students_qs.filter(
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query) |
            Q(user__username__icontains=search_query)
        )

    # Filter by class
    if selected_class:
        students_qs = students_qs.filter(class_name_id=selected_class)

    # Prefetch results and continue building reports as before
    students_qs = students_qs.prefetch_related(
        Prefetch(
            "exam_results",
            queryset=ExamResult.objects.select_related("exam", "subject").order_by("exam__date"),
            to_attr="prefetched_results"
        )
    )

    # ... rest of your existing report-building logic ...

    return render(request, "dashboard/report.html", {
        "reports": reports,
        "search": search_query,
        "selected_class": selected_class,
        "class_list": SchoolClass.objects.all(),  # needed for dropdown
    })



@login_required
def manage_users(request):
    if request.user.role != "admin":
        return redirect("dashboard:login")
    return render(request, "dashboard/manage_users.html")


# -----------------------------
# SEARCH / FETCH STUDENTS
# -----------------------------
@login_required
def search_students(request):
    query = request.GET.get("q", "")
    results = StudentProfile.objects.filter(
        Q(first_name__icontains=query) |
        Q(last_name__icontains=query) |
        Q(class_name__icontains=query) |
        Q(id__icontains=query)
    )
    return JsonResponse(list(results.values()), safe=False)


@login_required
def api_get_students(request):
    students = StudentProfile.objects.all().values(
        'id', 'first_name', 'last_name', 'class_name'
    )
    return JsonResponse(list(students), safe=False)


@login_required
def api_view_at_risk(request):
    if request.user.role != "admin":
        return JsonResponse({"error": "Unauthorized"}, status=403)

    data = ExamResult.objects.values(
        'student_id', 'student__first_name', 'student__last_name'
    ).annotate(avg_score=Avg('score')).filter(avg_score__lt=50)

    return JsonResponse(list(data), safe=False)

from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from .models import SchoolClass, Subject, Exam, ExamResult, StudentProfile
import json

# ---------- Helper ----------
def parse_data(request):
    """Parse JSON or POST data"""
    try:
        return json.loads(request.body)
    except:
        return request.POST.dict()


# ============================
#       CLASS MANAGEMENT
# ============================
@csrf_exempt
def add_class(request):
    data = parse_data(request)
    class_name = data.get("class_name")
    if not class_name:
        return JsonResponse({"success": False, "message": "class_name required"})
    c = SchoolClass.objects.create(name=class_name)
    return JsonResponse({"success": True, "message": "Class added", "class": {"class_id": c.id, "class_name": c.name}})


def fetch_classes(request):
    classes = SchoolClass.objects.all()
    data = [{"class_id": c.id, "class_name": c.name} for c in classes]
    return JsonResponse({"success": True, "classes": data})


@csrf_exempt
def update_class(request):
    data = parse_data(request)
    class_id = data.get("class_id")
    name = data.get("class_name")
    if not class_id:
        return JsonResponse({"success": False, "message": "class_id required"})
    c = SchoolClass.objects.filter(id=class_id).first()
    if not c:
        return JsonResponse({"success": False, "message": "Class not found"})
    if name:
        c.name = name
        c.save()
    return JsonResponse({"success": True, "message": "Class updated"})


@csrf_exempt
def delete_class(request):
    data = parse_data(request)
    class_id = data.get("class_id")
    if not class_id:
        return JsonResponse({"success": False, "message": "class_id required"})
    c = SchoolClass.objects.filter(id=class_id).first()
    if not c:
        return JsonResponse({"success": False, "message": "Class not found"})
    c.delete()
    return JsonResponse({"success": True, "message": "Class deleted"})


# ============================
#       SUBJECT MANAGEMENT
# ============================
def fetch_subjects(request):
    subjects = Subject.objects.all()
    data = [{"subject_id": s.id, "subject_name": s.name} for s in subjects]
    return JsonResponse({"success": True, "subjects": data})


@csrf_exempt
def add_subject(request):
    data = parse_data(request)
    name = data.get("subject_name")
    if not name:
        return JsonResponse({"success": False, "message": "subject_name required"})
    s = Subject.objects.create(name=name)
    return JsonResponse({"success": True, "message": "Subject added", "subject": {"subject_id": s.id, "subject_name": s.name}})


@csrf_exempt
def update_subject(request):
    data = parse_data(request)
    subject_id = data.get("subject_id")
    name = data.get("subject_name")
    if not subject_id:
        return JsonResponse({"success": False, "message": "subject_id required"})
    s = Subject.objects.filter(id=subject_id).first()
    if not s:
        return JsonResponse({"success": False, "message": "Subject not found"})
    if name:
        s.name = name
        s.save()
    return JsonResponse({"success": True, "message": "Subject updated"})


@csrf_exempt
def delete_subject(request):
    data = parse_data(request)
    subject_id = data.get("subject_id")
    if not subject_id:
        return JsonResponse({"success": False, "message": "subject_id required"})
    s = Subject.objects.filter(id=subject_id).first()
    if not s:
        return JsonResponse({"success": False, "message": "Subject not found"})
    s.delete()
    return JsonResponse({"success": True, "message": "Subject deleted"})


# ============================
#       EXAM MANAGEMENT
# ============================
@csrf_exempt
def add_exam(request):
    data = parse_data(request)
    exam_name = data.get("exam_name")
    subject_id = data.get("subject_id")
    exam_date = data.get("exam_date")
    if not all([exam_name, subject_id, exam_date]):
        return JsonResponse({"success": False, "message": "Missing required fields"})
    subject = Subject.objects.filter(id=subject_id).first()
    if not subject:
        return JsonResponse({"success": False, "message": "Invalid subject_id"})
    e = Exam.objects.create(name=exam_name, subject=subject, date=exam_date)
    return JsonResponse({"success": True, "message": "Exam added", "exam_id": e.id})


def fetch_exams(request):
    exams = Exam.objects.all()
    data = [{
        "exam_id": e.id,
        "exam_name": e.name,
        "subject_id": e.subject.id,
        "subject_name": e.subject.name,
        "exam_date": e.date.strftime("%Y-%m-%d")
    } for e in exams]
    return JsonResponse({"success": True, "exams": data})


@csrf_exempt
def update_exam(request):
    data = parse_data(request)
    exam_id = data.get("exam_id")
    if not exam_id:
        return JsonResponse({"success": False, "message": "exam_id required"})
    e = Exam.objects.filter(id=exam_id).first()
    if not e:
        return JsonResponse({"success": False, "message": "Exam not found"})
    if data.get("exam_name"):
        e.name = data.get("exam_name")
    if data.get("exam_date"):
        e.date = data.get("exam_date")
    if data.get("subject_id"):
        subject = Subject.objects.filter(id=data.get("subject_id")).first()
        if subject:
            e.subject = subject
    e.save()
    return JsonResponse({"success": True, "message": "Exam updated"})


@csrf_exempt
def delete_exam(request):
    data = parse_data(request)
    exam_id = data.get("exam_id")
    if not exam_id:
        return JsonResponse({"success": False, "message": "exam_id required"})
    e = Exam.objects.filter(id=exam_id).first()
    if not e:
        return JsonResponse({"success": False, "message": "Exam not found"})
    e.delete()
    return JsonResponse({"success": True, "message": "Exam deleted"})


# ============================
#     STUDENT MANAGEMENT
# ============================
def fetch_students(request):
    students = StudentProfile.objects.select_related("class_name").all()
    data = [{
        "student_id": s.id,
        "first_name": s.first_name,
        "last_name": s.last_name,
        "date_of_birth": s.date_of_birth.strftime("%Y-%m-%d") if s.date_of_birth else None,
        "gender": s.gender,
        "parent_email": s.parent_email,
        "class_id": s.class_name.id if s.class_name else None,
        "class_name": s.class_name.name if s.class_name else None
    } for s in students]
    return JsonResponse({"success": True, "students": data})



from datetime import datetime

@csrf_exempt
def add_student(request):
    data = parse_data(request)
    first_name = data.get("first_name")
    last_name = data.get("last_name")
    dob_str = data.get("date_of_birth")  # e.g., "2025-12-04"

    if not first_name or not last_name:
        return JsonResponse({"success": False, "message": "first_name and last_name required"})

    # Parse DOB
    dob = None
    if dob_str:
        try:
            dob = datetime.strptime(dob_str, "%Y-%m-%d").date()
        except ValueError:
            return JsonResponse({"success": False, "message": "Invalid date_of_birth format"})

    class_obj = None
    if data.get("class_id"):
        class_obj = SchoolClass.objects.filter(id=data.get("class_id")).first()

    s = StudentProfile.objects.create(
        first_name=first_name,
        last_name=last_name,
        gender=data.get("gender", ""),
        parent_email=data.get("parent_email", ""),
        class_name=class_obj,
        date_of_birth=dob
    )
    return JsonResponse({"success": True, "message": "Student added", "student_id": s.id})


@csrf_exempt
def update_student(request):
    data = parse_data(request)
    student_id = data.get("student_id")
    if not student_id:
        return JsonResponse({"success": False, "message": "student_id required"})
    s = StudentProfile.objects.filter(id=student_id).first()
    if not s:
        return JsonResponse({"success": False, "message": "Student not found"})

    if data.get("first_name"):
        s.first_name = data.get("first_name")
    if data.get("last_name"):
        s.last_name = data.get("last_name")
    if data.get("gender"):
        s.gender = data.get("gender")
    if data.get("parent_email"):
        s.parent_email = data.get("parent_email")
    if data.get("class_id"):
        s.class_name = SchoolClass.objects.filter(id=data.get("class_id")).first()

    # Update DOB
    if data.get("date_of_birth"):
        try:
            s.date_of_birth = datetime.strptime(data.get("date_of_birth"), "%Y-%m-%d").date()
        except ValueError:
            return JsonResponse({"success": False, "message": "Invalid date_of_birth format"})

    s.save()
    return JsonResponse({"success": True, "message": "Student updated"})


@csrf_exempt
def delete_student(request):
    data = parse_data(request)
    student_id = data.get("student_id")
    if not student_id:
        return JsonResponse({"success": False, "message": "student_id required"})
    s = StudentProfile.objects.filter(id=student_id).first()
    if not s:
        return JsonResponse({"success": False, "message": "Student not found"})
    s.delete()
    return JsonResponse({"success": True, "message": "Student deleted"})


# ============================
#     EXAM RESULT MANAGEMENT
# ============================
def fetch_exam_results(request):
    results = ExamResult.objects.select_related("student", "exam", "subject").all()
    data = [{
        "result_id": r.id,
        "student_id": r.student.id,
        "student_name": f"{r.student.first_name} {r.student.last_name}",
        "exam_id": r.exam.id,
        "exam_name": r.exam.name,
        "subject_id": r.subject.id,
        "subject_name": r.subject.name,
        "score": r.score,
        "is_released": r.released,
        "exam_date": r.exam.date.strftime("%Y-%m-%d")
    } for r in results]
    return JsonResponse({"success": True, "exam_results": data})


@csrf_exempt
def update_exam_result(request):
    data = parse_data(request)
    result_id = data.get("result_id")
    if not result_id:
        return JsonResponse({"success": False, "message": "result_id required"})
    r = ExamResult.objects.filter(id=result_id).first()
    if not r:
        return JsonResponse({"success": False, "message": "Result not found"})
    if data.get("score") is not None:
        r.score = data.get("score")
    if data.get("is_released") is not None:
        r.released = data.get("is_released") in ["1", "true", "True"]
    r.save()
    return JsonResponse({"success": True, "message": "Result updated"})


@csrf_exempt
def delete_exam_result(request):
    data = parse_data(request)
    result_id = data.get("result_id")
    if not result_id:
        return JsonResponse({"success": False, "message": "result_id required"})
    r = ExamResult.objects.filter(id=result_id).first()
    if not r:
        return JsonResponse({"success": False, "message": "Result not found"})
    r.delete()
    return JsonResponse({"success": True, "message": "Result deleted"})

# ============================
#       USER MANAGEMENT API
# ============================
from django.contrib.auth.hashers import make_password
from django.views.decorators.csrf import csrf_exempt

@login_required
def fetch_users(request):
    """Fetch all users for admin"""
    if request.user.role != "admin":
        return JsonResponse({"success": False, "message": "Unauthorized"}, status=403)

    users = CustomUser.objects.all().values(
        "id", "username", "email", "role", "force_password_reset"
    )
    return JsonResponse({"success": True, "users": list(users)})


@csrf_exempt
@login_required
def add_user(request):
    """Add a new user (admin only) with role-specific profiles."""
    if request.user.role != "admin":
        return JsonResponse({"success": False, "message": "Unauthorized"}, status=403)

    data = parse_data(request)

    # ---------------------------------------
    # Required fields
    # ---------------------------------------
    first_name = data.get("first_name")
    last_name = data.get("last_name")
    email = data.get("email")
    password = data.get("password")
    role = data.get("role")

    if not all([first_name, last_name, email, password, role]):
        return JsonResponse({"success": False, "message": "All fields are required"})

    # ---------------------------------------
    # Role-specific validation
    # ---------------------------------------
    if role == "student":
        if not data.get("class_id") or not data.get("gender") or not data.get("parent_email"):
            return JsonResponse({"success": False, "message": "Student requires class, gender, and parent email"})

    elif role == "teacher":
        # Check both assigned_subject & assigned_subjects
        if not (data.get("assigned_subject") or data.get("assigned_subjects")):
            return JsonResponse({"success": False, "message": "Teacher requires at least one assigned subject"})

    # ---------------------------------------
    # Duplicate email check
    # ---------------------------------------
    if CustomUser.objects.filter(email=email).exists():
        return JsonResponse({"success": False, "message": "Email already exists"})

    # ---------------------------------------
    # Generate safe unique username
    # ---------------------------------------
    base_username = f"{first_name}{last_name}".replace(" ", "").lower()
    username = base_username
    counter = 1

    while CustomUser.objects.filter(username=username).exists():
        username = f"{base_username}{counter}"
        counter += 1

    # ---------------------------------------
    # Create user
    # ---------------------------------------
    user = CustomUser.objects.create(
        username=username,
        email=email,
        password=make_password(password),
        role=role,
        force_password_reset=True
    )

    # ---------------------------------------
    # Create Student Profile
    # ---------------------------------------
    if role == "student":
        class_obj = SchoolClass.objects.filter(id=data.get("class_id")).first()

        # Parse Date of Birth
        dob = None
        dob_str = data.get("date_of_birth")
        if dob_str:
            try:
                from datetime import datetime
                dob = datetime.strptime(dob_str, "%Y-%m-%d").date()
            except ValueError:
                return JsonResponse({"success": False, "message": "Invalid date_of_birth format"})

        StudentProfile.objects.create(
            user=user,
            first_name=first_name,
            last_name=last_name,
            gender=data.get("gender"),
            parent_email=data.get("parent_email"),
            class_name=class_obj,
            date_of_birth=dob
        )

    # ---------------------------------------
    # Create Teacher Profile
    # ---------------------------------------
    elif role == "teacher":
        teacher = TeacherProfile.objects.create(user=user)

        subject_ids = []

        # Accept POST form-data getlist()
        if hasattr(data, "getlist"):
            subject_ids = (
                data.getlist("assigned_subject") or
                data.getlist("assigned_subjects")
            )

        # Accept JSON body list or single value
        if not subject_ids:
            sub = data.get("assigned_subject") or data.get("assigned_subjects")
            if sub:
                subject_ids = sub if isinstance(sub, list) else [sub]

        if not subject_ids:
            return JsonResponse({"success": False, "message": "Teacher requires at least one assigned subject"}, status=400)

        subjects = Subject.objects.filter(id__in=subject_ids)
        teacher.subjects.set(subjects)

    # Admin has no extra profile
    return JsonResponse({"success": True, "message": "User added successfully", "user_id": user.id})


@csrf_exempt
@login_required
def update_user(request):
    """Update existing user and profile"""
    if request.user.role != "admin":
        return JsonResponse({"success": False, "message": "Unauthorized"}, status=403)

    data = parse_data(request)
    user_id = data.get("id")
    if not user_id:
        return JsonResponse({"success": False, "message": "User ID required"})

    user = CustomUser.objects.filter(id=user_id).first()
    if not user:
        return JsonResponse({"success": False, "message": "User not found"})

    # Update basic user fields
    if data.get("username"):
        user.username = data.get("username")
    if data.get("email"):
        user.email = data.get("email")
    if data.get("role"):
        user.role = data.get("role")
    if data.get("password"):
        user.password = make_password(data.get("password"))

    user.save()

    # Update StudentProfile if user is a student
    if user.role == "student" and hasattr(user, "student_profile"):
        profile = user.student_profile
        if data.get("first_name"):
            profile.first_name = data.get("first_name")
        if data.get("last_name"):
            profile.last_name = data.get("last_name")
        if data.get("gender"):
            profile.gender = data.get("gender")
        if data.get("parent_email"):
            profile.parent_email = data.get("parent_email")
        if data.get("class_id"):
            from .models import SchoolClass
            profile.class_name = SchoolClass.objects.filter(id=data.get("class_id")).first()
        if data.get("date_of_birth"):
            from datetime import datetime
            try:
                profile.date_of_birth = datetime.strptime(data.get("date_of_birth"), "%Y-%m-%d").date()
            except ValueError:
                return JsonResponse({"success": False, "message": "Invalid date_of_birth format"})
        profile.save()

    # Update TeacherProfile if user is a teacher
    elif user.role == "teacher" and hasattr(user, "teacher_profile"):
        profile = user.teacher_profile
        if data.get("assigned_subjects"):
            from .models import Subject
            subject_ids = data.getlist("assigned_subjects") if hasattr(data, "getlist") else data.get("assigned_subjects")
            subjects = Subject.objects.filter(id__in=subject_ids)
            profile.subjects.set(subjects)

    return JsonResponse({"success": True, "message": "User updated"})

from io import BytesIO
from django.shortcuts import render, get_object_or_404
from django.http import HttpResponse, HttpResponseForbidden
from django.template.loader import render_to_string
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Prefetch
from xhtml2pdf import pisa
from django.template.loader import get_template
from django.http import HttpResponse

from .models import StudentProfile, Subject, Exam, ExamResult
def render_to_pdf(template_src, context_dict={}):
    template = get_template(template_src)
    html = template.render(context_dict)

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="report.pdf"'

    pisa_status = pisa.CreatePDF(html, dest=response)

    if pisa_status.err:
        return HttpResponse('PDF error <pre>' + html + '</pre>')
    return response
def download_student_report(request, student_id):
    student = StudentProfile.objects.get(id=student_id)
    exams = student.exam_results.select_related("exam", "subject")

    context = {
        "student": student,
        "results": exams,
    }

    return render_to_pdf("report_student_pdf.html", context)
def download_all_reports(request):
    students = StudentProfile.objects.all().prefetch_related("exam_results")

    context = {
        "students": students,
    }

    return render_to_pdf("report_all_pdf.html", context)

# Helper: canonicalize names for matching
def _canonical(s: str):
    return s.replace('-', '').replace(' ', '').lower()

PREFERRED_EXAM_ORDER = ['Opener Exam', 'Mid-Term Exam', 'End-Term Exam']

def _ordered_exam_types():
    # Fetch distinct exam names from DB
    exam_names = list(Exam.objects.values_list('name', flat=True).distinct())
    ordered = []
    # Add preferred ones with canonical matching
    for pref in PREFERRED_EXAM_ORDER:
        for ex in exam_names:
            if _canonical(pref) == _canonical(ex) and ex not in ordered:
                ordered.append(ex)
                break
    # Add remaining alphabetically
    for ex in sorted(exam_names, key=str.lower):
        if ex not in ordered:
            ordered.append(ex)
    # final custom sort to ensure preferred order maintained (redundant but safe)
    def _sort_key(x):
        try:
            return (PREFERRED_EXAM_ORDER.index(next(p for p in PREFERRED_EXAM_ORDER if _canonical(p) == _canonical(x))), x.lower())
        except StopIteration:
            return (len(PREFERRED_EXAM_ORDER), x.lower())
    ordered.sort(key=_sort_key)
    return ordered

@login_required
def reports_list_view(request):
    """
    Show multiple student reports on one page (searchable).
    """
    search = request.GET.get('search', '').strip()
    # Prefetch exam_results to reduce queries. We'll still run some queries per student.
    students_qs = StudentProfile.objects.select_related('class_name', 'user')
    if search:
        students_qs = students_qs.filter(
            (  # filter by student id (assuming student.user.username or student id field)
                # Try matching student.user.username first
                # adjust if you store student_id elsewhere
            )
        )
        # We will do a simple filter across first_name/last_name/student id:
        students_qs = StudentProfile.objects.select_related('class_name', 'user').filter(
            # try matching the search across fields
        ).filter(
            # this double filter is replaced below by explicit Q usage
        )

    # Better: use Q for searching first_name, last_name, or user.username
    from django.db.models import Q
    if search:
        students_qs = StudentProfile.objects.select_related('class_name', 'user').filter(
            Q(first_name__icontains=search) |
            Q(last_name__icontains=search) |
            Q(user__username__icontains=search)
        )
    else:
        students_qs = StudentProfile.objects.select_related('class_name', 'user').all()

    # Fetch subjects & exam types
    subjects = list(Subject.objects.order_by('name'))
    exam_types = _ordered_exam_types()

    # Build report data for each student (mirrors your PHP logic)
    reports = []
    for student in students_qs:
        # Initialize per-exam-type counters
        term_exam_scores = {}
        for ex_name in exam_types:
            canonical_key = _canonical(ex_name)
            term_exam_scores[canonical_key] = {'sum': 0.0, 'count': 0, 'expected_for_all_subjects': 0}

        total_subjects = len(subjects)
        subject_rows = []
        grand_total = 0.0
        subject_counter = 0

        # For each subject, gather scores across exam types
        for subject in subjects:
            row = {'subject': subject.name, 'scores': [], 'total': 'N/A', 'avg': 'N/A', 'grade': 'N/A'}
            total = 0.0
            scores_for_subject_count = 0
            missing_scores_for_subject = False

            for exam_name in exam_types:
                canonical_key = _canonical(exam_name)
                # Increment expected counter for this exam type
                term_exam_scores[canonical_key]['expected_for_all_subjects'] += 1

                # Find the exam object for this subject + exam_name
                exam_obj = Exam.objects.filter(subject=subject, name__iexact=exam_name).first()
                score_display = 'N/A'
                if exam_obj:
                    # find result for this student + exam
                    res = ExamResult.objects.filter(student=student, exam=exam_obj, subject=subject).first()
                    if res and res.score is not None:
                        score = float(res.score)
                        score_display = score
                        total += score
                        scores_for_subject_count += 1
                        # accumulate per exam-type
                        term_exam_scores[canonical_key]['sum'] += score
                        term_exam_scores[canonical_key]['count'] += 1
                    else:
                        missing_scores_for_subject = True
                else:
                    missing_scores_for_subject = True

                row['scores'].append(score_display)

            if not missing_scores_for_subject and scores_for_subject_count == len(exam_types) and scores_for_subject_count > 0:
                avg = round(total / scores_for_subject_count, 2)
                row['total'] = round(total, 2)
                row['avg'] = avg
                # grading
                if avg >= 80:
                    grade = 'A'
                elif avg >= 60:
                    grade = 'B'
                elif avg >= 40:
                    grade = 'C'
                else:
                    grade = 'D'
                row['grade'] = grade
                grand_total += avg
                subject_counter += 1
            else:
                row['total'] = 'N/A'
                row['avg'] = 'N/A'
                row['grade'] = 'N/A'

            subject_rows.append(row)

        # overall exam-type averages
        overall_exam_type_averages = {}
        student_has_overall_incomplete_marks = False
        for exam_name in exam_types:
            canonical_key = _canonical(exam_name)
            info = term_exam_scores[canonical_key]
            exam_type_avg = 'N/A'
            if info['count'] > 0 and info['count'] == info['expected_for_all_subjects']:
                exam_type_avg = round(info['sum'] / info['count'], 2)
            else:
                student_has_overall_incomplete_marks = True
            overall_exam_type_averages[exam_name] = exam_type_avg

        # overall student average
        overall_avg = round(grand_total / subject_counter, 2) if (subject_counter > 0 and subject_counter == total_subjects) else 'N/A'
        if student_has_overall_incomplete_marks:
            overall_avg = 'N/A'

        if overall_avg != 'N/A':
            if overall_avg >= 80:
                feedback = "Excellent performance. Keep it up!"
            elif overall_avg >= 60:
                feedback = "Good effort. Aim higher next term."
            elif overall_avg >= 40:
                feedback = "Needs improvement. More focus required."
            else:
                feedback = "Poor performance. Urgent academic support recommended."
        else:
            feedback = "Insufficient data to provide comprehensive feedback."

        reports.append({
            'student': student,
            'class': student.class_name.name if student.class_name else 'N/A',
            'parent_email': student.parent_email,
            'subject_rows': subject_rows,
            'exam_types': exam_types,
            'overall_exam_type_averages': overall_exam_type_averages,
            'overall_avg': overall_avg,
            'feedback': feedback,
        })

    context = {
        'reports': reports,
        'subjects': subjects,
        'exam_types': exam_types,
        'search': search,
    }
    return render(request, 'reports/report.html', context)

# Admin-only check
def is_admin_user(user):
    # adjust according to how you mark admin (is_superuser or role)
    return user.is_active and (user.is_superuser or getattr(user, 'role', '') == 'admin')

@login_required
@user_passes_test(is_admin_user)
def download_student_pdf(request, student_id):
    student = get_object_or_404(StudentProfile, id=student_id)
    # reuse same logic as above for single student
    # We'll generate a single-item reports list and render the same template with for_pdf flag
    # For clarity we will call the reports_list_view helper functionality inlined (or extract to helper)
    # simple approach: emulate a mini reports list for this student only
    subjects = list(Subject.objects.order_by('name'))
    exam_types = _ordered_exam_types()

    # Build one report (copy minimal code from above)
    # ... (for brevity we'll call the reports building by invoking the above function's logic)
    # To avoid duplication extract the single-student logic to a helper in production.
    # Here, reusing the code quickly:
    term_exam_scores = {}
    for ex in exam_types:
        term_exam_scores[_canonical(ex)] = {'sum': 0.0, 'count': 0, 'expected_for_all_subjects': 0}

    total_subjects = len(subjects)
    subject_rows = []
    grand_total = 0.0
    subject_counter = 0

    for subject in subjects:
        row = {'subject': subject.name, 'scores': [], 'total': 'N/A', 'avg': 'N/A', 'grade': 'N/A'}
        total = 0.0
        scores_for_subject_count = 0
        missing_scores_for_subject = False
        for exam_name in exam_types:
            canonical_key = _canonical(exam_name)
            term_exam_scores[canonical_key]['expected_for_all_subjects'] += 1
            exam_obj = Exam.objects.filter(subject=subject, name__iexact=exam_name).first()
            score_display = 'N/A'
            if exam_obj:
                res = ExamResult.objects.filter(student=student, exam=exam_obj, subject=subject).first()
                if res and res.score is not None:
                    score = float(res.score)
                    score_display = score
                    total += score
                    scores_for_subject_count += 1
                    term_exam_scores[canonical_key]['sum'] += score
                    term_exam_scores[canonical_key]['count'] += 1
                else:
                    missing_scores_for_subject = True
            else:
                missing_scores_for_subject = True
            row['scores'].append(score_display)

        if not missing_scores_for_subject and scores_for_subject_count == len(exam_types) and scores_for_subject_count > 0:
            avg = round(total / scores_for_subject_count, 2)
            row['total'] = round(total, 2)
            row['avg'] = avg
            if avg >= 80:
                grade = 'A'
            elif avg >= 60:
                grade = 'B'
            elif avg >= 40:
                grade = 'C'
            else:
                grade = 'D'
            row['grade'] = grade
            grand_total += avg
            subject_counter += 1
        subject_rows.append(row)

    overall_exam_type_averages = {}
    student_has_overall_incomplete_marks = False
    for exam_name in exam_types:
        canonical_key = _canonical(exam_name)
        info = term_exam_scores[canonical_key]
        exam_type_avg = 'N/A'
        if info['count'] > 0 and info['count'] == info['expected_for_all_subjects']:
            exam_type_avg = round(info['sum'] / info['count'], 2)
        else:
            student_has_overall_incomplete_marks = True
        overall_exam_type_averages[exam_name] = exam_type_avg

    overall_avg = round(grand_total / subject_counter, 2) if (subject_counter > 0 and subject_counter == total_subjects) else 'N/A'
    if student_has_overall_incomplete_marks:
        overall_avg = 'N/A'

    if overall_avg != 'N/A':
        if overall_avg >= 80:
            feedback = "Excellent performance. Keep it up!"
        elif overall_avg >= 60:
            feedback = "Good effort. Aim higher next term."
        elif overall_avg >= 40:
            feedback = "Needs improvement. More focus required."
        else:
            feedback = "Poor performance. Urgent academic support recommended."
    else:
        feedback = "Insufficient data to provide comprehensive feedback."

    report = {
        'student': student,
        'class': student.class_name.name if student.class_name else 'N/A',
        'parent_email': student.parent_email,
        'subject_rows': subject_rows,
        'exam_types': exam_types,
        'overall_exam_type_averages': overall_exam_type_averages,
        'overall_avg': overall_avg,
        'feedback': feedback,
    }

    html_string = render_to_string('reports/report_pdf.html', {'reports': [report], 'for_pdf': True})
    html = HTML(string=html_string)
    result = html.write_pdf()

    response = HttpResponse(content_type='application/pdf')
    filename = f"{student.first_name}_{student.last_name}_report.pdf"
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    response.write(result)
    return response

@login_required
@user_passes_test(is_admin_user)
def download_all_reports_pdf(request):
    # Build reports for all students (or for the current filtered set)
    students = StudentProfile.objects.select_related('class_name').all()
    subjects = list(Subject.objects.order_by('name'))
    exam_types = _ordered_exam_types()

    reports = []
    # reuse the per-student building logic (extract to helper in real code)
    for student in students:
        # (copy same building logic as above) - for brevity, we'll call reports_list_view's logic by constructing
        # but here we'll build minimal version similar to above.
        term_exam_scores = {}
        for ex in exam_types:
            term_exam_scores[_canonical(ex)] = {'sum': 0.0, 'count': 0, 'expected_for_all_subjects': 0}
        total_subjects = len(subjects)
        subject_rows = []
        grand_total = 0.0
        subject_counter = 0
        for subject in subjects:
            row = {'subject': subject.name, 'scores': [], 'total': 'N/A', 'avg': 'N/A', 'grade': 'N/A'}
            total = 0.0
            scores_for_subject_count = 0
            missing_scores_for_subject = False
            for exam_name in exam_types:
                canonical_key = _canonical(exam_name)
                term_exam_scores[canonical_key]['expected_for_all_subjects'] += 1
                exam_obj = Exam.objects.filter(subject=subject, name__iexact=exam_name).first()
                score_display = 'N/A'
                if exam_obj:
                    res = ExamResult.objects.filter(student=student, exam=exam_obj, subject=subject).first()
                    if res and res.score is not None:
                        score = float(res.score)
                        score_display = score
                        total += score
                        scores_for_subject_count += 1
                        term_exam_scores[canonical_key]['sum'] += score
                        term_exam_scores[canonical_key]['count'] += 1
                    else:
                        missing_scores_for_subject = True
                else:
                    missing_scores_for_subject = True
                row['scores'].append(score_display)

            if not missing_scores_for_subject and scores_for_subject_count == len(exam_types) and scores_for_subject_count > 0:
                avg = round(total / scores_for_subject_count, 2)
                row['total'] = round(total, 2)
                row['avg'] = avg
                if avg >= 80:
                    grade = 'A'
                elif avg >= 60:
                    grade = 'B'
                elif avg >= 40:
                    grade = 'C'
                else:
                    grade = 'D'
                row['grade'] = grade
                grand_total += avg
                subject_counter += 1
            subject_rows.append(row)

        overall_exam_type_averages = {}
        student_has_overall_incomplete_marks = False
        for exam_name in exam_types:
            canonical_key = _canonical(exam_name)
            info = term_exam_scores[canonical_key]
            exam_type_avg = 'N/A'
            if info['count'] > 0 and info['count'] == info['expected_for_all_subjects']:
                exam_type_avg = round(info['sum'] / info['count'], 2)
            else:
                student_has_overall_incomplete_marks = True
            overall_exam_type_averages[exam_name] = exam_type_avg

        overall_avg = round(grand_total / subject_counter, 2) if (subject_counter > 0 and subject_counter == total_subjects) else 'N/A'
        if student_has_overall_incomplete_marks:
            overall_avg = 'N/A'

        if overall_avg != 'N/A':
            if overall_avg >= 80:
                feedback = "Excellent performance. Keep it up!"
            elif overall_avg >= 60:
                feedback = "Good effort. Aim higher next term."
            elif overall_avg >= 40:
                feedback = "Needs improvement. More focus required."
            else:
                feedback = "Poor performance. Urgent academic support recommended."
        else:
            feedback = "Insufficient data to provide comprehensive feedback."

        reports.append({
            'student': student,
            'class': student.class_name.name if student.class_name else 'N/A',
            'parent_email': student.parent_email,
            'subject_rows': subject_rows,
            'exam_types': exam_types,
            'overall_exam_type_averages': overall_exam_type_averages,
            'overall_avg': overall_avg,
            'feedback': feedback,
        })

    html_string = render_to_string('reports/report_pdf.html', {'reports': reports, 'for_pdf': True})
    html = HTML(string=html_string)
    result = html.write_pdf()

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="all_students_reports.pdf"'
    response.write(result)
    return response



@csrf_exempt
@login_required
def delete_user(request):
    """Delete a user"""
    if request.user.role != "admin":
        return JsonResponse({"success": False, "message": "Unauthorized"}, status=403)

    data = parse_data(request)
    user_id = data.get("id")
    if not user_id:
        return JsonResponse({"success": False, "message": "User ID required"})

    user = CustomUser.objects.filter(id=user_id).first()
    if not user:
        return JsonResponse({"success": False, "message": "User not found"})

    user.delete()
    return JsonResponse({"success": True, "message": "User deleted"})

# brightstarapp/views.py

from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.db.models import Avg, Prefetch, Q
from decimal import Decimal, InvalidOperation

from .models import (
    StudentProfile,
    Subject,
    Exam,
    ExamResult,
    TeacherProfile,
)
from decimal import Decimal, InvalidOperation
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.db.models import Prefetch, Q
from .models import StudentProfile, Subject, Exam, ExamResult, TeacherProfile

# ---- Helper: grade mapping ----
def grade_from_avg(avg):
    try:
        avg = float(avg)
    except (TypeError, ValueError, InvalidOperation):
        return "N/A"

    if avg >= 80: return "A"
    if avg >= 70: return "B"
    if avg >= 60: return "C"
    if avg >= 50: return "D"
    return "F"

# ---- Helper: auto feedback based on overall grade ----
def generate_auto_feedback(grade):
    feedback_map = {
        "A": "Excellent performance! Keep up the outstanding work.",
        "B": "Good performance. A little more effort can push you to excellence.",
        "C": "Fair performance. Improvement is possible with consistent study.",
        "D": "Below average. You need to put in more effort to improve.",
        "F": "Poor performance. Seek assistance and work harder to catch up.",
    }
    return feedback_map.get(grade, "No grade available.")

from decimal import Decimal
from django.db.models import Q, Prefetch
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from .models import StudentProfile, Subject, Exam, ExamResult, SchoolClass

# -----------------------------
# Helper functions
# -----------------------------
def grade_from_avg(avg):
    """Return a letter grade based on numeric average."""
    if avg >= 90:
        return "A"
    elif avg >= 80:
        return "B"
    elif avg >= 70:
        return "C"
    elif avg >= 60:
        return "D"
    else:
        return "F"

def generate_auto_feedback(grade):
    """Return automatic feedback text based on grade."""
    feedback_map = {
        "A": "Excellent performance! Keep it up.",
        "B": "Good job! Aim higher for top grades.",
        "C": "Average performance. Some improvements needed.",
        "D": "Below average. Focus more on your studies.",
        "F": "Poor performance. Seek help and practice more.",
        "N/A": "No grade available.",
    }
    return feedback_map.get(grade, "")

# -----------------------------
# Main view
# -----------------------------
@login_required
def generate_report(request):
    user = request.user
    search_query = (request.GET.get("search") or "").strip()
    selected_class = request.GET.get("class")

    students_qs = StudentProfile.objects.select_related("user", "class_name")

    # Permissions
    if user.is_superuser:
        pass  # all students
    elif hasattr(user, "teacher_profile"):
        teacher = user.teacher_profile
        students_qs = students_qs.filter(class_name__in=teacher.classes.all())
    elif hasattr(user, "student_profile"):
        students_qs = students_qs.filter(pk=user.student_profile.pk)
    else:
        students_qs = students_qs.none()

    # Filter by search
    if search_query:
        students_qs = students_qs.filter(
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query) |
            Q(user__username__icontains=search_query)
        )

    # Filter by class
    if selected_class:
        try:
            selected_class_int = int(selected_class)
            students_qs = students_qs.filter(class_name_id=selected_class_int)
        except ValueError:
            selected_class_int = None
    else:
        selected_class_int = None

    # Prefetch exam results
    students_qs = students_qs.prefetch_related(
        Prefetch(
            "exam_results",
            queryset=ExamResult.objects.select_related("exam", "subject").order_by("exam__date"),
            to_attr="prefetched_results"
        )
    )

    # --- Build reports as before ---
    reports = []
    for student in students_qs:
        exam_objs = Exam.objects.filter(examresult__student=student).distinct().order_by("date", "id")
        exam_types = [e.name for e in exam_objs]
        exam_index = {exam.id: idx for idx, exam in enumerate(exam_objs)}

        subject_ids = {r.subject_id for r in getattr(student, "prefetched_results", [])}
        subjects = Subject.objects.filter(id__in=subject_ids).order_by("name")

        subject_rows = []
        exam_totals = {e.name: Decimal(0) for e in exam_objs}
        exam_counts = {e.name: 0 for e in exam_objs}

        for sub in subjects:
            scores_aligned = [None] * len(exam_objs)
            total = Decimal(0)
            score_count = 0

            results = [r for r in getattr(student, "prefetched_results", []) if r.subject_id == sub.id]

            for r in results:
                idx = exam_index.get(r.exam_id)
                if idx is None:
                    continue
                try:
                    score_decimal = Decimal(r.score)
                except (InvalidOperation, TypeError):
                    score_decimal = None

                scores_aligned[idx] = score_decimal
                if score_decimal is not None:
                    total += score_decimal
                    score_count += 1
                    exam_totals[r.exam.name] += score_decimal
                    exam_counts[r.exam.name] += 1

            display_scores = [
                float(v) if v and v % 1 != 0 else int(v) if v is not None else ""
                for v in scores_aligned
            ]

            if score_count:
                subject_avg = (total / score_count).quantize(Decimal("0.01"))
                subject_avg_display = float(subject_avg) if subject_avg % 1 != 0 else int(subject_avg)
                subject_grade = grade_from_avg(subject_avg)
            else:
                subject_avg_display = ""
                subject_grade = "N/A"

            subject_rows.append({
                "subject": sub.name,
                "scores": display_scores,
                "total": float(total) if total % 1 != 0 else int(total),
                "avg": subject_avg_display,
                "grade": subject_grade,
            })

        overall_exam_type_averages = {}
        for exam in exam_objs:
            cnt = exam_counts.get(exam.name, 0)
            if cnt:
                avg_val = (exam_totals[exam.name] / cnt).quantize(Decimal("0.01"))
                overall_exam_type_averages[exam.name] = float(avg_val) if avg_val % 1 != 0 else int(avg_val)
            else:
                overall_exam_type_averages[exam.name] = ""

        subject_avgs = [r["avg"] for r in subject_rows if isinstance(r["avg"], (int, float))]
        overall_avg = ""
        overall_grade = "N/A"
        if subject_avgs:
            overall_avg_val = sum(subject_avgs) / len(subject_avgs)
            overall_avg = round(overall_avg_val, 2)
            if overall_avg == int(overall_avg):
                overall_avg = int(overall_avg)
            overall_grade = grade_from_avg(overall_avg_val)

        feedback = generate_auto_feedback(overall_grade)

        reports.append({
            "student": student,
            "student_id": f"S{student.pk:03d}",
            "grade": student.class_name.name if student.class_name else "",
            "parent_email": student.parent_email or "",
            "exam_types": exam_types,
            "subject_rows": subject_rows,
            "overall_exam_type_averages": overall_exam_type_averages,
            "overall_avg": overall_avg,
            "overall_grade": overall_grade,
            "feedback": feedback,
        })

    return render(request, "dashboard/report.html", {
        "reports": reports,
        "search": search_query,
        "selected_class": selected_class_int,
        "class_list": SchoolClass.objects.all(),
    })

import csv
from django.shortcuts import get_object_or_404

import csv
import re
from django.http import HttpResponse
from django.contrib.auth.decorators import login_required

@login_required
def download_single_report_csv(request, student_id):
    student = StudentProfile.objects.select_related('user').filter(pk=student_id).first()
    if not student:
        return HttpResponse("Student not found.", status=404)

    # Get first name safely
    if hasattr(student, 'user'):
        first_name = student.user.first_name or f"student_{student.id}"
    else:
        first_name = getattr(student, 'first_name', f"student_{student.id}")

    # Safe filename like "John.csv"
    filename_safe = re.sub(r'[^a-zA-Z0-9_-]', '_', first_name)
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="{filename_safe}.csv"'

    writer = csv.writer(response)
    writer.writerow(['Student', 'Class', 'Subject', 'Exam', 'Score', 'Avg', 'Grade', 'Overall Avg', 'Overall Grade', 'Feedback'])

    # Full student name for CSV content
    if hasattr(student, 'user'):
        student_full_name = f"{student.user.first_name} {student.user.last_name}".strip()
    else:
        student_full_name = f"{getattr(student, 'first_name', '')} {getattr(student, 'last_name', '')}".strip()

    report = build_report_for_student(student)

    if not report['subject_rows']:
        writer.writerow([
            student_full_name or first_name,
            student.class_name.name if student.class_name else "",
            '', '', '', '', '',
            report['overall_avg'],
            report['overall_grade'],
            report['feedback']
        ])
    else:
        first_subject = report['subject_rows'][0]
        writer.writerow([
            student_full_name or first_name,
            student.class_name.name if student.class_name else "",
            first_subject['subject'],
            first_subject['exam_name'],
            first_subject['score'],
            first_subject['avg'],
            first_subject['grade'],
            report['overall_avg'],
            report['overall_grade'],
            report['feedback']
        ])
        for row in report['subject_rows'][1:]:
            writer.writerow(['', '', row['subject'], row['exam_name'], row['score'], row['avg'], row['grade'], '', '', ''])

    return response



def download_single_report_pdf(request):
    return None
from django.http import HttpResponse
import csv
from decimal import Decimal

import csv
from django.http import HttpResponse
from django.contrib.auth.decorators import login_required

import csv
from django.http import HttpResponse
from django.contrib.auth.decorators import login_required

# ----- Helper functions -----
def calculate_grade(score):
    """Example grading logic, adjust as needed."""
    if score >= 90:
        return "A"
    elif score >= 80:
        return "B"
    elif score >= 70:
        return "C"
    elif score >= 60:
        return "D"
    else:
        return "F"

def generate_feedback(avg):
    """Example feedback based on average."""
    if avg >= 90:
        return "Excellent performance"
    elif avg >= 75:
        return "Good performance"
    elif avg >= 60:
        return "Needs improvement"
    else:
        return "Poor performance"

def build_report_for_student(student):
    """Builds a report dictionary for a student."""
    subject_rows = []
    exams = ExamResult.objects.filter(student=student).select_related('exam', 'subject')

    total_score = 0
    count = 0

    for result in exams:
        avg = result.score  # or calculate per subject/exam if needed
        grade = calculate_grade(avg)
        subject_rows.append({
            'subject': result.subject.name,
            'exam_name': result.exam.name,
            'score': result.score,
            'avg': avg,
            'grade': grade
        })
        total_score += avg
        count += 1

    overall_avg = round(total_score / count, 2) if count else 0
    overall_grade = calculate_grade(overall_avg)
    feedback = generate_feedback(overall_avg)

    return {
        'subject_rows': subject_rows,
        'overall_avg': overall_avg,
        'overall_grade': overall_grade,
        'feedback': feedback
    }

# ----- CSV Views -----
@login_required
def download_single_report_csv(request, student_id):
    student = StudentProfile.objects.filter(pk=student_id).first()
    if not student:
        return HttpResponse("Student not found.", status=404)

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="report_{student_id}.csv"'

    writer = csv.writer(response)
    writer.writerow(['Student', 'Class', 'Subject', 'Exam', 'Score', 'Avg', 'Grade', 'Overall Avg', 'Overall Grade', 'Feedback'])

    report = build_report_for_student(student)

    if not report['subject_rows']:
        writer.writerow([
            f"{student.first_name} {student.last_name}",
            student.class_name.name if student.class_name else "",
            '', '', '', '', '',
            report['overall_avg'],
            report['overall_grade'],
            report['feedback']
        ])
    else:
        # First subject row with student info
        first_row = report['subject_rows'][0]
        writer.writerow([
            f"{student.first_name} {student.last_name}",
            student.class_name.name if student.class_name else "",
            first_row['subject'],
            first_row['exam_name'],
            first_row['score'],
            first_row['avg'],
            first_row['grade'],
            report['overall_avg'],
            report['overall_grade'],
            report['feedback']
        ])
        # Remaining subjects
        for row in report['subject_rows'][1:]:
            writer.writerow(['', '', row['subject'], row['exam_name'], row['score'], row['avg'], row['grade'], '', '', ''])

    return response

import csv
from django.http import HttpResponse
from django.contrib.auth.decorators import login_required

@login_required
def download_all_reports_csv(request):
    user = request.user
    # Start with all students
    students_qs = StudentProfile.objects.select_related("class_name")

    # Filter based on user type
    if user.is_superuser:
        pass  # access all students
    elif hasattr(user, "teacher_profile"):
        teacher = user.teacher_profile
        students_qs = students_qs.filter(class_name__in=teacher.classes.all())
    elif hasattr(user, "student_profile"):
        students_qs = students_qs.filter(pk=user.student_profile.pk)
    else:
        students_qs = students_qs.none()

    # Optional class filter
    selected_class = request.GET.get('class', '').strip()
    if selected_class:
        students_qs = students_qs.filter(class_name_id=selected_class)

    # Create HTTP response
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="all_student_reports.csv"'

    writer = csv.writer(response)
    # CSV header
    writer.writerow(['Student', 'Class', 'Subject', 'Exam', 'Score', 'Avg', 'Grade', 'Overall Avg', 'Overall Grade', 'Feedback'])

    for student in students_qs:
        report = build_report_for_student(student)  # returns dict with subject_rows, overall_avg, overall_grade, feedback

        if not report['subject_rows']:
            # No subjects: write student info with overall results only
            writer.writerow([
                f"{student.first_name} {student.last_name}",
                student.class_name.name if student.class_name else "",
                '', '', '', '', '',
                report['overall_avg'],
                report['overall_grade'],
                report['feedback']
            ])
            continue

        # First subject row includes student info + overall results
        first_subject = report['subject_rows'][0]
        writer.writerow([
            f"{student.first_name} {student.last_name}",
            student.class_name.name if student.class_name else "",
            first_subject['subject'],
            first_subject['exam_name'],
            first_subject['score'],
            first_subject['avg'],
            first_subject['grade'],
            report['overall_avg'],
            report['overall_grade'],
            report['feedback']
        ])

        # Remaining subjects without repeating student info or overall results
        for row in report['subject_rows'][1:]:
            writer.writerow([
                '', '', row['subject'], row['exam_name'], row['score'], row['avg'], row['grade'], '', '', ''
            ])

    return response

from django.http import JsonResponse
from .models import StudentProfile, ExamResult

def student_detail_api(request, student_id):
    try:
        student = StudentProfile.objects.get(id=student_id)
        results = [
            {
                "subject": r.subject.name,
                "exam": r.exam.name,
                "score": r.score,
                "comment": r.comment,
                "date": r.date.strftime("%Y-%m-%d"),
                "status": "Fail" if r.score < 50 else "Pass"
            }
            for r in ExamResult.objects.filter(student=student).select_related('subject', 'exam')
        ]
        return JsonResponse({"results": results})
    except StudentProfile.DoesNotExist:
        return JsonResponse({"error": "Student not found"}, status=404)
