from django.db import models
from django.contrib.auth.models import AbstractUser, User


# -----------------------------------------
# Custom User Model
# -----------------------------------------
class CustomUser(AbstractUser):
    ROLE_CHOICES = (
        ('admin', 'Admin'),
        ('teacher', 'Teacher'),
        ('student', 'Student'),
    )

    role = models.CharField(max_length=10, choices=ROLE_CHOICES)
    force_password_reset = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.username} ({self.role})"


# -----------------------------------------
# Subject Model
# -----------------------------------------
class Subject(models.Model):
    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name


# -----------------------------------------
# Teacher Profile
# -----------------------------------------
class TeacherProfile(models.Model):
    user = models.OneToOneField(
        CustomUser,
        on_delete=models.CASCADE,
        related_name="teacher_profile"
    )
    # Many-to-many to allow multiple subjects
    subjects = models.ManyToManyField(Subject, blank=True)

    def __str__(self):
        return self.user.get_full_name() or self.user.username



# -----------------------------------------
# Class Model
# -----------------------------------------
class SchoolClass(models.Model):
    name = models.CharField(max_length=50, unique=True)
    teacher = models.ForeignKey(
        TeacherProfile,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="classes"
    )

    def __str__(self):
        return self.name


# -----------------------------------------
# Student Profile
# -----------------------------------------
class StudentProfile(models.Model):
    user = models.OneToOneField(
        CustomUser,
        on_delete=models.CASCADE,
        related_name="student_profile"
    )
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    date_of_birth = models.DateField(null=True, blank=True)
    gender = models.CharField(
        max_length=10,
        choices=(("Male", "Male"), ("Female", "Female"), ("Other", "Other")),
        blank=True
    )
    class_name = models.ForeignKey(
        SchoolClass,
        on_delete=models.SET_NULL,
        null=True,
        related_name="students"
    )
    parent_email = models.EmailField(blank=True, null=True)

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"

    def __str__(self):
        return self.full_name


# -----------------------------------------
# Exam Model
# -----------------------------------------
class Exam(models.Model):
    name = models.CharField(max_length=100)
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    date = models.DateField()

    def __str__(self):
        return f"{self.name} ({self.date})"


# -----------------------------------------
# Exam Result Model
# -----------------------------------------
class ExamResult(models.Model):
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="exam_results")
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)

    exam = models.ForeignKey(Exam, on_delete=models.CASCADE)
    score = models.DecimalField(max_digits=5, decimal_places=2)
    comment = models.TextField(blank=True)
    released = models.BooleanField(default=False)
    date = models.DateField(auto_now_add=True)

    class Meta:
        unique_together = ('student', 'subject', 'exam')

    @property
    def at_risk(self):
        return self.score < 65

    def __str__(self):
        return f"{self.student} - {self.subject} - {self.score}"
