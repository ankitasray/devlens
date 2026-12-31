
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken
from rest_framework.exceptions import AuthenticationFailed


class CookieJWTAuthentication(JWTAuthentication):

    def authenticate(self, request):
        raw_token = request.COOKIES.get("devlens_access")

        if not raw_token:
            return None

        try:
            validated_token = self.get_validated_token(raw_token)
            user = self.get_user(validated_token)

            return user, validated_token

        except (InvalidToken, AuthenticationFailed):
            # Ignore expired or invalid cookies.
            # Public endpoints can still be accessed.
            # Protected endpoints will require authentication.
            return None
