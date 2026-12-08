from django.contrib.auth.backends import ModelBackend
from django.contrib.auth import get_user_model


class CaseInsensitiveEmailBackend(ModelBackend):
    """
    Authenticates users using case-insensitive email lookup.
    Prevents SQLite case-sensitive email lookup mismatches during login.
    """

    def authenticate(self, request, email=None, username=None, password=None, **kwargs):
        User = get_user_model()
        target_email = email or username or kwargs.get('email') or kwargs.get('username')
        if not target_email or not password:
            return None

        clean_email = str(target_email).strip()
        try:
            user = User.objects.get(email__iexact=clean_email)
        except User.DoesNotExist:
            return None
        except User.MultipleObjectsReturned:
            user = User.objects.filter(email__iexact=clean_email).first()

        if user and user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None
