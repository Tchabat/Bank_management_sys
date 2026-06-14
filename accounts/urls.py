from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView, TokenVerifyView
from .views import (
    RegisterView, ProfileView, ChangePasswordView,
    UserViewSet, MyAccountsView, MyAccountDetailView
)

router = DefaultRouter()
router.register(r'admin/users', UserViewSet, basename='admin-users')

urlpatterns = [
    # ── Auth ──────────────────────────────────────────────────────────────────
    path('auth/register/', RegisterView.as_view(), name='register'),
    path('auth/login/', TokenObtainPairView.as_view(), name='token_obtain'),
    path('auth/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('auth/verify/', TokenVerifyView.as_view(), name='token_verify'),
    path('auth/profile/', ProfileView.as_view(), name='profile'),
    path('auth/change-password/', ChangePasswordView.as_view(), name='change_password'),

    # ── Mes comptes ───────────────────────────────────────────────────────────
    path('accounts/', MyAccountsView.as_view(), name='my-accounts'),
    path('accounts/<uuid:pk>/', MyAccountDetailView.as_view(), name='my-account-detail'),

    # ── Admin router ──────────────────────────────────────────────────────────
    path('', include(router.urls)),
]