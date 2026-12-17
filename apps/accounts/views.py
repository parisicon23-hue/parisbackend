from django.contrib.auth import logout
from django.middleware.csrf import get_token
from rest_framework import status, viewsets
from rest_framework.authentication import SessionAuthentication
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle

from apps.accounts.models import User
from apps.accounts.serializers import LoginSerializer, StaffCreateSerializer, StaffSerializer
from apps.core.permissions import IsSuperAdmin
from apps.core.utils import log_action


@api_view(["GET"])
@permission_classes([AllowAny])
def csrf(request):
    return Response({"csrfToken": get_token(request)})


class LoginThrottle(AnonRateThrottle):
    scope = "login"


@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([LoginThrottle])
def login_view(request):
    SessionAuthentication().enforce_csrf(request)
    serializer = LoginSerializer(data=request.data, context={"request": request})
    serializer.is_valid(raise_exception=True)
    user = serializer.validated_data["user"]
    return Response(
        {
            "user": StaffSerializer(user).data,
            "csrfToken": get_token(request),
            "message": "Signed in successfully",
        }
    )


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def logout_view(request):
    log_action(request.user, "logout", "User", request.user.pk, "Administrator signed out", request)
    logout(request)
    return Response({"message": "Signed out successfully"})


@api_view(["GET"])
@permission_classes([AllowAny])
def session_view(request):
    user = request.user
    if not user.is_authenticated or not user.is_staff:
        return Response({"authenticated": False, "csrfToken": get_token(request)})
    return Response(
        {
            "authenticated": True,
            "csrfToken": get_token(request),
            "user": StaffSerializer(user).data,
        }
    )


@api_view(["GET", "PATCH"])
@permission_classes([IsAuthenticated])
def profile_view(request):
    if request.method == "PATCH":
        serializer = StaffSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
    return Response(StaffSerializer(request.user).data)


class StaffViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()
    permission_classes = [IsSuperAdmin]
    filterset_fields = ["role", "is_active"]
    search_fields = ["email", "full_name"]

    def get_serializer_class(self):
        return StaffCreateSerializer if self.action in {"create", "update", "partial_update"} else StaffSerializer

    def perform_create(self, serializer):
        super().perform_create(serializer)
        log_action(self.request.user, "create", "Staff", serializer.instance.pk, f"Created staff {serializer.instance.email}", self.request)

    def perform_update(self, serializer):
        super().perform_update(serializer)
        log_action(self.request.user, "update", "Staff", serializer.instance.pk, f"Updated staff {serializer.instance.email}", self.request)

    def perform_destroy(self, instance):
        if instance.pk == self.request.user.pk:
            from rest_framework.exceptions import ValidationError

            raise ValidationError({"detail": "You cannot delete your own account."})
        log_action(self.request.user, "delete", "Staff", instance.pk, f"Deleted staff {instance.email}", self.request)
        super().perform_destroy(instance)

    def destroy(self, request, *args, **kwargs):
        super().destroy(request, *args, **kwargs)
        return Response(status=status.HTTP_204_NO_CONTENT)
