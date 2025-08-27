from django.urls import path
from .views import RegisterView, UsersListView

urlpatterns = [
    path('register/', RegisterView.as_view(), name='user-register'),
    path('', UsersListView.as_view(), name='users-list'),  # <-- bo‘sh path
]
