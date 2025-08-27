from django.contrib.auth import get_user_model
from rest_framework import serializers
from django.contrib.auth.models import User

User = get_user_model()  # custom User modelga moslash

class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)
    password_confirm = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ['username', 'email', 'password', 'password_confirm', 'first_name', 'last_name']

    def validate(self, data):
        if data['password'] != data['password_confirm']:
            raise serializers.ValidationError("Parollar mos kelmayapti.")
        return data

    def create(self, validated_data):
        validated_data.pop('password_confirm')

        if not validated_data.get('username'):
            email = validated_data.get('email')
            validated_data['username'] = email.split('@')[0]

        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data.get('email'),
            password=validated_data['password'],
            first_name=validated_data.get('first_name', ''),
            last_name=validated_data.get('last_name', '')
        )
        return user
