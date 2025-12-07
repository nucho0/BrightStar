from django.urls import path
from . import views

# Global URLs (no namespace)
urlpatterns = [
    # -------------------- Root / Auth --------------------
    path('', views.login_view, name='home'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    # -------------------- Dashboards --------------------
    path('admin_dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('teacher_dashboard/', views.teacher_dashboard, name='teacher_dashboard'),
    path('student_dashboard/', views.student_dashboard, name='student_dashboard'),

    # -------------------- Force Password Reset --------------------
    path('force_password_reset/', views.password_reset_first_login, name='password_reset_first_login'),

    # -------------------- Admin API Endpoints --------------------
    path('release-results/', views.release_results, name='release_results'),
    path('unrelease-results/', views.unrelease_results, name='unrelease_results'),
    path('view-at-risk/', views.api_view_at_risk, name='at_risk_students'),
    path('search-students/', views.search_students, name='search_students'),
    path('api/students/', views.api_get_students, name='api_get_students'),

    # User Management
    path('api/fetch-users/', views.fetch_users, name='fetch_users'),
    path('api/add-user/', views.add_user, name='add_user'),
    path('api/update-user/', views.update_user, name='update_user'),
    path('api/delete-user/', views.delete_user, name='delete_user'),

    # Class/Subject/Exam Management
    path('api/fetch-classes/', views.fetch_classes, name='fetch_classes'),
    path('api/add-class/', views.add_class, name='add_class'),
    path('api/update-class/', views.update_class, name='update_class'),
    path('api/delete-class/', views.delete_class, name='delete_class'),

    path('api/fetch-subjects/', views.fetch_subjects, name='fetch_subjects'),
    path('api/add-subject/', views.add_subject, name='add_subject'),
    path('api/update-subject/', views.update_subject, name='update_subject'),
    path('api/delete-subject/', views.delete_subject, name='delete_subject'),

    path('api/fetch-exams/', views.fetch_exams, name='fetch_exams'),
    path('api/add-exam/', views.add_exam, name='add_exam'),
    path('api/update-exam/', views.update_exam, name='update_exam'),
    path('api/delete-exam/', views.delete_exam, name='delete_exam'),

    # Exam Results Management
    path('api/fetch-exam-results/', views.fetch_exam_results, name='fetch_exam_results'),
    path('api/add-exam-result/', views.add_exam_result, name='add_exam_result'),
    path('api/update-exam-result/', views.update_exam_result, name='update_exam_result'),
    path('api/delete-exam-result/', views.delete_exam_result, name='delete_exam_result'),

    # Student Management
    path('api/fetch-students/', views.fetch_students, name='fetch_students'),
    path('api/add-student/', views.add_student, name='add_student'),
    path('api/update-student/', views.update_student, name='update_student'),
    path('api/delete-student/', views.delete_student, name='delete_student'),

    # -------------------- Teacher API Endpoints --------------------
    path('teacher/api/students-subjects/', views.teacher_students_subjects, name='api_teacher_students_subjects'),
    path('teacher/api/add-exam-result/', views.add_exam_result, name='teacher_add_exam_result'),
    path('teacher/api/student-details/<int:student_id>/', views.teacher_student_details, name='teacher_student_details'),

    # -------------------- Reports / Miscellaneous --------------------
    path('generate_report/', views.generate_report, name='generate_report'),
    path('manage_users/', views.manage_users, name='manage_users'),

    # Reports List / PDF Downloads
    path('reports/', views.generate_report, name='reports_list'),

path('reports/download/single/<int:student_id>/csv/', views.download_single_report_csv, name='download_single_report_csv'),
path('reports/download/all/', views.download_all_reports_csv, name='download_all_reports_csv'),
    path('reports/download/single/<int:student_id>/', views.download_single_report_csv, name='download_single_report_csv'),
path('api/student-detail/<int:student_id>/', views.student_detail_api, name='student-detail-api'),

]
