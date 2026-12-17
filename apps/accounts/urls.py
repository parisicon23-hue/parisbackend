from django.urls import path, include
from rest_framework.routers import DefaultRouter

from apps.accounts import views

router = DefaultRouter()
router.register("staff", views.StaffViewSet, basename="staff")

urlpatterns = [
    path("csrf/", views.csrf, name="csrf"),
    path("login/", views.login_view, name="admin-login"),
    path("logout/", views.logout_view, name="admin-logout"),
    path("session/", views.session_view, name="admin-session"),
    path("profile/", views.profile_view, name="admin-profile"),
    path("", include(router.urls)),
]
