from rest_framework import serializers
from .models import CustomUser, TeacherProfile, Subject


# --- 1. TeacherProfile Serializer ---
class TeacherProfileSerializer(serializers.ModelSerializer):
    # We define the field here, but we're going to manually extract it below
    subjects = serializers.PrimaryKeyRelatedField(
        queryset=Subject.objects.all(),
        many=True,
        required=False
    )

    class Meta:
        model = TeacherProfile
        fields = ('subjects',)
        # Note: DRF may expect 'subjects' here, but the frontend sends 'subject_ids'
        # which we handle manually in the CustomUserSerializer.create() method.


# --- 2. CustomUser Serializer (The main serializer) ---
class CustomUserSerializer(serializers.ModelSerializer):
    # This matches the related_name="teacher_profile" in your models.py
    teacher_profile = TeacherProfileSerializer(required=False)

    class Meta:
        model = CustomUser
        fields = (
            'id', 'username', 'email', 'password', 'first_name', 'last_name',
            'role', 'teacher_profile'
        )
        extra_kwargs = {'password': {'write_only': True}}

    # -----------------------------------------------------------
    # CRITICAL: Manual CREATE method to process nested data
    # -----------------------------------------------------------
    def create(self, validated_data):

        # 1. Extract the nested profile data from the root
        teacher_profile_data = validated_data.pop('teacher_profile', {})

        # 2. CRITICAL: Extract the ManyToMany data using the key sent by the frontend
        # The key sent from the frontend is 'subject_ids'.
        subjects_data = teacher_profile_data.pop('subject_ids', [])

        # 3. Create the CustomUser instance
        password = validated_data.pop('password')
        # Use create_user to handle password hashing
        user = CustomUser.objects.create_user(password=password, **validated_data)

        # 4. Custom Validation Check (This is what was failing)
        if user.role == 'teacher' and not subjects_data:
            # This check now fails only if the user is a teacher AND the extracted list is empty.
            raise serializers.ValidationError({'message': 'Teacher requires at least one assigned subject'})

        # 5. Create the TeacherProfile instance
        if user.role == 'teacher':
            # The remaining data in teacher_profile_data should be empty, safe for creation
            teacher_profile = TeacherProfile.objects.create(user=user, **teacher_profile_data)

            # 6. Assign the ManyToMany data
            if subjects_data:
                teacher_profile.subjects.set(subjects_data)

        return user