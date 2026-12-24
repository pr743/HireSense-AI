
from django.conf import settings # type: ignore
from django.contrib.auth import authenticate, get_user_model # type: ignore
from django.db import transaction # type: ignore
from django.db.models import Q # type: ignore
from django.middleware.csrf import get_token # type: ignore
from django.utils.decorators import method_decorator # type: ignore
from django.views.decorators.csrf import ( # type: ignore
    csrf_protect,
    ensure_csrf_cookie,
)

from rest_framework import generics, status, serializers # type: ignore
from rest_framework.response import Response # type: ignore
from rest_framework.views import APIView # type: ignore
from rest_framework.permissions import AllowAny, IsAuthenticated # type: ignore
from rest_framework.authtoken.models import Token # type: ignore
from rest_framework.exceptions import PermissionDenied # type: ignore

from drf_spectacular.utils import extend_schema, inline_serializer # type: ignore

from .serializers import (
    UserRegistrationSerializer,
    UserProfileSerializer,
    AdminUserSerializer,
    AdminCreateUserSerializer,
)

User = get_user_model()

AUTH_COOKIE_NAME = "access_token"
AUTH_COOKIE_SAMESITE = "Lax" if settings.DEBUG else "None"
AUTH_COOKIE_MAX_AGE = 60 * 60 * 24 * 7


class AdminOnlyView(APIView):
    permission_classes = [IsAuthenticated]

    def check_admin(self, request):
        if getattr(request.user, "role", None) != User.Role.ADMIN:
            raise PermissionDenied(
                "Only administrators can manage users."
            )


class RegisterView(generics.CreateAPIView):
    serializer_class = UserRegistrationSerializer
    permission_classes = [AllowAny]


@method_decorator(
    [ensure_csrf_cookie, csrf_protect],
    name="dispatch",
)
class LoginView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(
        responses={
            200: inline_serializer(
                name="CSRFTokenResponse",
                fields={
                    "csrfToken": serializers.CharField(),
                },
            )
        }
    )
    def get(self, request):
        return Response({
            "csrfToken": get_token(request),
        })

    @extend_schema(
        request=inline_serializer(
            name="LoginRequest",
            fields={
                "username": serializers.CharField(),
                "password": serializers.CharField(),
            },
        ),
        responses={
            200: inline_serializer(
                name="LoginResponse",
                fields={
                    "message": serializers.CharField(),
                    "user": UserProfileSerializer(),
                },
            )
        },
    )
    def post(self, request):
        username = request.data.get("username")
        password = request.data.get("password")

        if not username or not password:
            return Response(
                {"error": "Username and password are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = authenticate(
            request,
            username=username,
            password=password,
        )

        if user is None:
            return Response(
                {"error": "Invalid username or password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        if not user.is_active:
            return Response(
                {"error": "This account is inactive."},
                status=status.HTTP_403_FORBIDDEN,
            )

        token, _ = Token.objects.get_or_create(user=user)

        response = Response(
            {
                "message": "Login successful.",
                "user": UserProfileSerializer(user).data,
            },
            status=status.HTTP_200_OK,
        )

        response.set_cookie(
            key=AUTH_COOKIE_NAME,
            value=token.key,
            max_age=AUTH_COOKIE_MAX_AGE,
            httponly=True,
            secure=not settings.DEBUG,
            samesite=AUTH_COOKIE_SAMESITE,
            path="/",
        )

        return response


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        request=None,
        responses={
            200: inline_serializer(
                name="LogoutResponse",
                fields={
                    "message": serializers.CharField(),
                },
            )
        },
    )
    def post(self, request):
        Token.objects.filter(user=request.user).delete()

        response = Response(
            {"message": "Logout successful."},
            status=status.HTTP_200_OK,
        )

        response.delete_cookie(
            key=AUTH_COOKIE_NAME,
            path="/",
            samesite=AUTH_COOKIE_SAMESITE,
        )

        return response


class UserProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = UserProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user


class AdminUserListCreateView(AdminOnlyView):

    @extend_schema(
        responses={
            200: AdminUserSerializer(many=True),
        }
    )
    def get(self, request):
        self.check_admin(request)

        users = User.objects.all().order_by("-date_joined")

        search = request.query_params.get("search", "").strip()
        role = request.query_params.get("role", "").strip()
        is_active = request.query_params.get("is_active", "").strip()

        if search:
            users = users.filter(
                Q(username__icontains=search)
                | Q(email__icontains=search)
            )

        if role in User.Role.values:
            users = users.filter(role=role)

        if is_active in ["true", "false"]:
            users = users.filter(
                is_active=(is_active == "true")
            )

        serializer = AdminUserSerializer(users, many=True)

        return Response(serializer.data)

    @extend_schema(
        request=AdminCreateUserSerializer,
        responses={
            201: inline_serializer(
                name="AdminUserCreateResponse",
                fields={
                    "message": serializers.CharField(),
                    "user": AdminUserSerializer(),
                },
            )
        },
    )
    def post(self, request):
        self.check_admin(request)

        serializer = AdminCreateUserSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = serializer.save()

        return Response(
            {
                "message": "User created successfully.",
                "user": AdminUserSerializer(user).data,
            },
            status=status.HTTP_201_CREATED,
        )


class AdminUserStatusView(AdminOnlyView):

    @extend_schema(
        request=inline_serializer(
            name="AdminUserStatusRequest",
            fields={
                "is_active": serializers.BooleanField(),
            },
        ),
        responses={
            200: inline_serializer(
                name="AdminUserStatusResponse",
                fields={
                    "message": serializers.CharField(),
                    "user": AdminUserSerializer(),
                },
            )
        },
    )
    def patch(self, request, user_id):
        self.check_admin(request)

        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            return Response(
                {"error": "User not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if user.id == request.user.id:
            return Response(
                {
                    "error": "You cannot change your own account status."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        is_active = request.data.get("is_active")

        if not isinstance(is_active, bool):
            return Response(
                {"error": "is_active must be true or false."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        with transaction.atomic():

            if (
                user.role == User.Role.ADMIN
                and user.is_active
                and not is_active
            ):
                active_admin_ids = list(
                    User.objects.select_for_update()
                    .filter(
                        role=User.Role.ADMIN,
                        is_active=True,
                    )
                    .values_list("id", flat=True)
                )

                if len(active_admin_ids) <= 1:
                    return Response(
                        {
                            "error": (
                                "The last active Admin account "
                                "cannot be deactivated."
                            )
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )

            user.is_active = is_active
            user.save(update_fields=["is_active"])

            if not is_active:
                Token.objects.filter(user=user).delete()

        return Response(
            {
                "message": "User status updated successfully.",
                "user": AdminUserSerializer(user).data,
            },
            status=status.HTTP_200_OK,
        )
