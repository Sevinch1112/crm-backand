from rest_framework import generics, status, permissions, serializers
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework_simplejwt.views import TokenObtainPairView
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters
from drf_spectacular.utils import extend_schema, OpenApiParameter
from .models import User
from .serializers import (
    CustomTokenObtainPairSerializer,
    UserSerializer,
    UserCreateSerializer,
    UserUpdateSerializer,
    PasswordChangeSerializer
)
from apps.core.permissions import IsSuperAdmin, IsSelfOrAdmin
from apps.core.mixins import AuditableViewSetMixin
from rest_framework_simplejwt.tokens import RefreshToken


class CustomTokenObtainPairView(TokenObtainPairView):
    """
    Custom JWT token view with additional user information
    """
    serializer_class = CustomTokenObtainPairSerializer


# ---------------------- REGISTER ----------------------
class RegisterSerializer(serializers.ModelSerializer):
    password2 = serializers.CharField(write_only=True, required=True)

    class Meta:
        model = User
        fields = ('username', 'email', 'first_name', 'last_name', 'role', 'phone', 'password', 'password2')
        extra_kwargs = {
            'password': {'write_only': True},
        }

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


class RegisterView(generics.CreateAPIView):
    """
    API endpoint for user registration
    """
    queryset = User.objects.all()
    permission_classes = [permissions.AllowAny]
    serializer_class = RegisterSerializer


# ---------------------- LOGOUT ----------------------
class LogoutView(generics.GenericAPIView):
    """
    Logout by blacklisting refresh token
    """
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(responses={204: None})
    def post(self, request):
        try:
            refresh_token = request.data.get('refresh')
            token = RefreshToken(refresh_token)
            token.blacklist()
            return Response(status=status.HTTP_204_NO_CONTENT)
        except Exception:
            return Response(status=status.HTTP_400_BAD_REQUEST)


# ---------------------- USER LIST / CREATE ----------------------
class UserListCreateView(AuditableViewSetMixin, generics.ListCreateAPIView):
    queryset = User.objects.all().select_related('employee_profile', 'student_profile')
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['role', 'is_active']
    search_fields = ['username', 'first_name', 'last_name', 'email', 'phone']
    ordering_fields = ['date_joined', 'first_name', 'last_name']
    ordering = ['-date_joined']

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return UserCreateSerializer
        return UserSerializer

    def get_permissions(self):
        if self.request.method == 'POST':
            permission_classes = [IsSuperAdmin]
        else:
            permission_classes = [permissions.IsAuthenticated]
        return [permission() for permission in permission_classes]


# ---------------------- USER DETAIL ----------------------
class UserDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = User.objects.all().select_related('employee_profile', 'student_profile')
    permission_classes = [IsSelfOrAdmin]

    def get_serializer_class(self):
        if self.request.method in ['PUT', 'PATCH']:
            return UserUpdateSerializer
        return UserSerializer


# ---------------------- USER PROFILE ----------------------
class UserProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = UserUpdateSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user


# ---------------------- CHANGE PASSWORD ----------------------
@extend_schema(request=PasswordChangeSerializer, responses={200: {'description': 'Password changed successfully'}})
@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def change_password(request):
    serializer = PasswordChangeSerializer(data=request.data, context={'request': request})
    if serializer.is_valid():
        user = request.user
        user.set_password(serializer.validated_data['new_password'])
        user.save()
        return Response({'message': 'Password changed successfully'}, status=status.HTTP_200_OK)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# ---------------------- CURRENT USER ----------------------
@extend_schema(responses={200: UserSerializer})
@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def current_user(request):
    serializer = UserSerializer(request.user, context={'request': request})
    return Response(serializer.data)


# ---------------------- USERS BY ROLE ----------------------
@extend_schema(
    parameters=[OpenApiParameter('role', str, description='Filter by user role')],
    responses={200: UserSerializer(many=True)}
)
@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def users_by_role(request):
    role = request.query_params.get('role')
    if not role:
        return Response({'error': 'Role parameter is required'}, status=status.HTTP_400_BAD_REQUEST)
    users = User.objects.filter(role=role, is_active=True).select_related('employee_profile', 'student_profile')
    serializer = UserSerializer(users, many=True, context={'request': request})
    return Response(serializer.data)
