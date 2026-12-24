
from django.urls import path # type: ignore
from .views import (
    RegisterView,
    LoginView,
    LogoutView,
    UserProfileView,
    AdminUserListCreateView,
    AdminUserStatusView,
)

urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path('login/', LoginView.as_view(), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('profile/', UserProfileView.as_view(), name='profile'),

    path(
        'admin/users/',
        AdminUserListCreateView.as_view(),
        name='admin-user-list-create'
    ),
    path(
        'admin/users/<int:user_id>/status/',
        AdminUserStatusView.as_view(),
        name='admin-user-status'
    ),
]
