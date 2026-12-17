from django.contrib.auth import authenticate, login
from rest_framework import serializers

from apps.accounts.models import User
from apps.core.utils import log_action


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, style={"input_type": "password"})

    def validate(self, attrs):
        email = attrs.get("email", "").lower()
        user = authenticate(self.context.get("request"), email=email, password=attrs.get("password"))
        if not user or not user.is_active or not user.is_staff:
            raise serializers.ValidationError({"detail": "Invalid administrator credentials."})
        if not user.is_superuser and user.role not in dict(User.ROLE_CHOICES):
            raise serializers.ValidationError({"detail": "This account does not have dashboard access."})
        login(self.context["request"], user)
        log_action(user, "login", "User", user.pk, "Administrator signed in", self.context.get("request"))
        attrs["user"] = user
        return attrs


class StaffSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "email", "full_name", "role", "phone", "is_active", "date_joined", "last_login"]
        read_only_fields = ["date_joined", "last_login"]


class StaffCreateSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=10)

    class Meta:
        model = User
        fields = ["id", "email", "full_name", "role", "phone", "password", "is_active"]

    def create(self, validated_data):
        password = validated_data.pop("password")
        user = User(**validated_data)
        user.is_staff = True
        user.set_password(password)
        user.save()
        return user

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)
        for key, value in validated_data.items():
            setattr(instance, key, value)
        if password:
            instance.set_password(password)
        instance.save()
        return instance
