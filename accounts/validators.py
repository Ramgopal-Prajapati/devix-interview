import re
from django.core.exceptions import ValidationError
from django.utils.translation import gettext as _

class MinimumLength12Validator:
    def __init__(self, min_length=12):
        self.min_length = min_length

    def validate(self, password, user=None):
        if len(password) < self.min_length:
            raise ValidationError(
                _(f"This password must contain at least {self.min_length} characters."),
                code='password_too_short',
                params={'min_length': self.min_length},
            )

    def get_help_text(self):
        return _(f"Your password must contain at least {self.min_length} characters.")


class ComplexityPasswordValidator:
    def validate(self, password, user=None):
        errors = []
        if not re.search(r'[A-Z]', password):
            errors.append(_("at least one uppercase letter (A-Z)"))
        if not re.search(r'[a-z]', password):
            errors.append(_("at least one lowercase letter (a-z)"))
        if not re.search(r'[0-9]', password):
            errors.append(_("at least one digit (0-9)"))
        if not re.search(r'[^A-Za-z0-9]', password):
            errors.append(_("at least one special character (e.g. !@#$%^&*()_+=-)"))

        if errors:
            raise ValidationError(
                _("Password must include: " + ", ".join(errors) + "."),
                code='password_lacks_complexity',
            )

    def get_help_text(self):
        return _("Your password must include at least one uppercase letter, one lowercase letter, one digit, and one special character.")
