from rest_framework.authentication import ( # type: ignore
    TokenAuthentication,
    CSRFCheck,
)
from rest_framework.exceptions import PermissionDenied # type: ignore


class CookieTokenAuthentication(TokenAuthentication):
    """
    Authenticate users using an HttpOnly access_token cookie
    and enforce CSRF protection for unsafe HTTP requests.
    """

    cookie_name = "access_token"

    def authenticate(self, request):
        token = request.COOKIES.get(self.cookie_name)

        if not token:
            return None

       
        user, auth_token = self.authenticate_credentials(token)

       
        self.enforce_csrf(request)

        return user, auth_token

    def enforce_csrf(self, request):
        def dummy_get_response(request):
            return None

        check = CSRFCheck(dummy_get_response)
        check.process_request(request)

        reason = check.process_view(
            request,
            None,
            (),
            {},
        )

        if reason:
            raise PermissionDenied(
                f"CSRF validation failed: {reason}"
            )

    def authenticate_header(self, request):
        return "Cookie"
