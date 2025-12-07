from django import forms
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.hashers import make_password
from .models import (
    CustomUser, StudentProfile, TeacherProfile,
    Subject, Exam, ExamResult, SchoolClass
)

# -------------------------
# Custom Add Form for User
# -------------------------
class CustomUserAddForm(forms.ModelForm):
    class Meta:
        model = CustomUser
        fields = ('username', 'email', 'role', 'is_staff', 'is_active')

    def save(self, commit=True):
        user = super().save(commit=False)
        # Set default password if none provided
        user.password = make_password('1234')
        user.force_password_reset = True
        if commit:
            user.save()
        return user


# -------------------------
# CustomUser Admin
# -------------------------
class CustomUserAdmin(UserAdmin):
    add_form = CustomUserAddForm
    model = CustomUser
    list_display = ('username', 'email', 'role', 'force_password_reset', 'is_staff', 'is_active')
    list_filter = ('role', 'is_staff', 'is_active')
    search_fields = ('username', 'email')
    ordering = ('username',)
    filter_horizontal = ('groups', 'user_permissions',)

    fieldsets = (
        (None, {'fields': ('username', 'email', 'password')}),
        ('Personal info', {'fields': ('first_name', 'last_name')}),
        ('Permissions', {'fields': ('role', 'force_password_reset', 'is_staff', 'is_active', 'groups', 'user_permissions')}),
        ('Important dates', {'fields': ('last_login', 'date_joined')}),
    )

    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('username', 'email', 'role', 'is_staff', 'is_active')}
         ),
    )

# -------------------------
# TeacherProfile Inline
# -------------------------
# admin.py (Corrected Code)
from django.contrib import admin
from .models import TeacherProfile

class TeacherProfileInline(admin.StackedInline):
    model = TeacherProfile
    extra = 1
    filter_horizontal = ('subjects',)  # <-- Use this for ManyToManyField


# -------------------------
# StudentProfile Inline
# -------------------------
class StudentProfileInline(admin.StackedInline):
    model = StudentProfile
    extra = 1

# -------------------------
# CustomUser Admin with Inlines
# -------------------------
class CustomUserWithProfileAdmin(CustomUserAdmin):
    inlines = [TeacherProfileInline, StudentProfileInline]

# -------------------------
# SchoolClass Inline for Students
# -------------------------
class StudentInline(admin.StackedInline):
    model = StudentProfile
    extra = 1

class SchoolClassAdmin(admin.ModelAdmin):
    list_display = ['name', 'teacher']
    search_fields = ['name', 'teacher__user__username']
    inlines = [StudentInline]  # Add students directly when creating/editing a class

# -------------------------
# Subject Admin
# -------------------------
class SubjectAdmin(admin.ModelAdmin):
    list_display = ['name']
    search_fields = ['name']

# -------------------------
# Exam Admin
# -------------------------
class ExamAdmin(admin.ModelAdmin):
    list_display = ['name', 'subject', 'date']
    list_filter = ['subject', 'date']
    search_fields = ['name']

# -------------------------
# ExamResult Admin
# -------------------------
class ExamResultAdmin(admin.ModelAdmin):
    list_display = ['student', 'subject', 'exam', 'score', 'released', 'date', 'at_risk']
    list_filter = ['subject', 'exam', 'released', 'date']
    search_fields = ['student__first_name', 'student__last_name', 'subject__name', 'exam__name']
    readonly_fields = ['at_risk']

    def at_risk(self, obj):
        return obj.at_risk
    at_risk.boolean = True  # Display as icon in admin

# -------------------------
# Register all models
# -------------------------
admin.site.register(CustomUser, CustomUserWithProfileAdmin)
admin.site.register(SchoolClass, SchoolClassAdmin)
admin.site.register(Subject, SubjectAdmin)
admin.site.register(Exam, ExamAdmin)
admin.site.register(ExamResult, ExamResultAdmin)
