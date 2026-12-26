from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from rest_framework import serializers

from accounts.models import Address, CustomerProfile, User
from core.validators import validate_gstin, validate_phone


class RegisterSerializer(serializers.Serializer):
    """Deliberately declares no is_staff / is_superuser / is_active: unknown fields are ignored, never saved."""

    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    first_name = serializers.CharField(max_length=150)
    last_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    phone = serializers.CharField(max_length=20, required=False, allow_blank=True, validators=[validate_phone])
    account_type = serializers.ChoiceField(choices=CustomerProfile.AccountType.choices, default="individual")
    organisation = serializers.CharField(max_length=200, required=False, allow_blank=True)
    department = serializers.CharField(max_length=200, required=False, allow_blank=True)
    gstin = serializers.CharField(max_length=15, required=False, allow_blank=True, validators=[validate_gstin])

    def validate_email(self, value):
        value = value.lower()
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return value

    def validate(self, attrs):
        user_stub = User(email=attrs["email"], first_name=attrs.get("first_name", ""), last_name=attrs.get("last_name", ""))
        try:
            validate_password(attrs["password"], user_stub)
        except Exception as exc:  # DjangoValidationError
            raise serializers.ValidationError({"password": list(getattr(exc, "messages", [str(exc)]))})
        return attrs

    @transaction.atomic
    def create(self, validated):
        profile_fields = {k: validated.pop(k) for k in ("phone", "account_type", "organisation", "department", "gstin") if k in validated}
        if "gstin" in profile_fields:
            profile_fields["gstin"] = profile_fields["gstin"].upper()
        user = User.objects.create_user(
            email=validated["email"],
            password=validated["password"],
            first_name=validated.get("first_name", ""),
            last_name=validated.get("last_name", ""),
        )
        CustomerProfile.objects.create(user=user, **profile_fields)
        return user


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(trim_whitespace=False)


class RefreshSerializer(serializers.Serializer):
    refresh = serializers.CharField()


class TokenSerializer(serializers.Serializer):
    token = serializers.CharField()


class ResendOTPSerializer(serializers.Serializer):
    email = serializers.EmailField()


class VerifyOTPSerializer(serializers.Serializer):
    email = serializers.EmailField()
    code = serializers.RegexField(r"^[0-9]{6}$", error_messages={"invalid": "Enter the 6-digit code."})


class ForgotPasswordSerializer(serializers.Serializer):
    email = serializers.EmailField()


class ResetPasswordSerializer(serializers.Serializer):
    token = serializers.CharField()
    password = serializers.CharField(trim_whitespace=False)


class ChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(trim_whitespace=False)
    new_password = serializers.CharField(trim_whitespace=False)


class ProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomerProfile
        fields = ["phone", "avatar", "account_type", "organisation", "department", "gstin"]

    def validate_gstin(self, value):
        return value.upper()


class MeSerializer(serializers.ModelSerializer):
    profile = ProfileSerializer(required=False)
    is_email_verified = serializers.BooleanField(read_only=True)

    class Meta:
        model = User
        fields = ["id", "email", "first_name", "last_name", "is_email_verified", "profile", "date_joined", "last_login", "is_staff", "is_superuser"]
        read_only_fields = ["id", "email", "is_email_verified", "date_joined", "last_login", "is_staff", "is_superuser"]

    def update(self, instance, validated):
        profile = validated.pop("profile", None)
        for k, v in validated.items():
            setattr(instance, k, v)
        instance.save()
        if profile is not None:
            ProfileSerializer().update(instance.profile, profile)
        return instance


class AddressSerializer(serializers.ModelSerializer):
    class Meta:
        model = Address
        fields = ["id", "kind", "recipient", "phone", "line1", "line2", "city", "state", "pin_code", "country", "is_default"]
