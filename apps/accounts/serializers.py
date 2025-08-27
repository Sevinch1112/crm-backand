from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from django.contrib.auth.password_validation import validate_password
from .models import User, EmployeeProfile, StudentProfile
from apps.core.utils import mask_phone_number

# --- JWT Serializer ---
class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    def validate(self, attrs):
        data = super().validate(attrs)
        return data

# --- Profile Serializers ---
class EmployeeProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmployeeProfile
        fields = [
            'position', 'passport_series', 'passport_number',
            'passport_issued_by', 'passport_issued_date', 'address',
            'birth_date', 'hire_date', 'salary'
        ]
        extra_kwargs = {'salary': {'write_only': True}}

class StudentProfileSerializer(serializers.ModelSerializer):
    avatar_url = serializers.SerializerMethodField()

    class Meta:
        model = StudentProfile
        fields = [
            'parent_name', 'parent_phone', 'address', 'birth_date',
            'avatar', 'avatar_url', 'emergency_contact', 'emergency_phone',
            'medical_info'
        ]

    def get_avatar_url(self, obj):
        if obj.avatar:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.avatar.url)
        return None

# --- User Serializers ---
class UserSerializer(serializers.ModelSerializer):
    employee_profile = EmployeeProfileSerializer(read_only=True)
    student_profile = StudentProfileSerializer(read_only=True)
    phone_masked = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'first_name', 'last_name',
            'role', 'phone', 'phone_masked', 'is_active', 'date_joined',
            'employee_profile', 'student_profile'
        ]
        extra_kwargs = {'phone': {'write_only': True}}

    def get_phone_masked(self, obj):
        return mask_phone_number(obj.phone)

# --- User Create Serializer ---
class UserCreateSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, validators=[validate_password])
    password2 = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = [
            'username', 'email', 'first_name', 'last_name',
            'role', 'phone', 'password', 'password2'
        ]

    def validate(self, attrs):
        if attrs['password'] != attrs['password2']:
            raise serializers.ValidationError({"password": "Parollar mos kelmaydi"})
        if attrs.get('role') not in ['student', 'employee']:
            raise serializers.ValidationError({"role": "Role invalid, faqat 'student' yoki 'employee'"})
        return attrs

    def create(self, validated_data):
        validated_data.pop('password2')
        password = validated_data.pop('password')
        user = User.objects.create_user(**validated_data)
        user.set_password(password)
        user.save()
        return user

# --- User Update Serializer ---
class UserUpdateSerializer(serializers.ModelSerializer):
    employee_profile = EmployeeProfileSerializer(required=False)
    student_profile = StudentProfileSerializer(required=False)

    class Meta:
        model = User
        fields = [
            'email', 'first_name', 'last_name', 'phone',
            'employee_profile', 'student_profile'
        ]

    def update(self, instance, validated_data):
        employee_profile_data = validated_data.pop('employee_profile', None)
        student_profile_data = validated_data.pop('student_profile', None)

        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        if employee_profile_data and hasattr(instance, 'employee_profile'):
            serializer = EmployeeProfileSerializer(
                instance.employee_profile, data=employee_profile_data, partial=True
            )
            if serializer.is_valid():
                serializer.save()

        if student_profile_data and hasattr(instance, 'student_profile'):
            serializer = StudentProfileSerializer(
                instance.student_profile, data=student_profile_data, partial=True, context=self.context
            )
            if serializer.is_valid():
                serializer.save()
        return instance

# --- Password Change Serializer ---
class PasswordChangeSerializer(serializers.Serializer):
    old_password = serializers.CharField(required=True)
    new_password = serializers.CharField(required=True, validators=[validate_password])
    new_password2 = serializers.CharField(required=True)

    def validate(self, attrs):
        if attrs['new_password'] != attrs['new_password2']:
            raise serializers.ValidationError({"new_password": "Yangi parollar mos kelmaydi"})
        return attrs

    def validate_old_password(self, value):
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError({"old_password": "Eski parol noto‘g‘ri"})
        return value
