import os
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from accounts.models import UserProfile
from mainadmin.models import AuditLog

User = get_user_model()

class Command(BaseCommand):
    help = "Bootstrap an administrator account from INITIAL_ADMIN_EMAIL / INITIAL_ADMIN_PASSWORD environment variables or CLI flags."

    def add_arguments(self, parser):
        parser.add_argument(
            '--email',
            type=str,
            help='Administrator ID/email (otherwise read from INITIAL_ADMIN_EMAIL env var)',
            default=None
        )
        parser.add_argument(
            '--password',
            type=str,
            help='Initial password for administrator (otherwise read from INITIAL_ADMIN_PASSWORD env var)',
            default=None
        )

    def handle(self, *args, **options):
        admin_email = (options['email'] or os.getenv('INITIAL_ADMIN_EMAIL', '')).strip()
        admin_password = options['password'] or os.getenv('INITIAL_ADMIN_PASSWORD')

        if not admin_email or not admin_password:
            self.stdout.write(self.style.ERROR("Error: Admin ID and password are required. Set INITIAL_ADMIN_EMAIL and INITIAL_ADMIN_PASSWORD env vars or pass --email and --password."))
            return

        user, created = User.objects.get_or_create(
            email=admin_email,
            defaults={
                'full_name': 'Ram DeviX Platform Administrator',
                'is_staff': True,
                'is_superuser': True,
                'is_active': True,
            }
        )

        user.set_password(admin_password)
        user.is_staff = True
        user.is_superuser = True
        user.is_active = True
        user.save()

        profile, _ = UserProfile.objects.get_or_create(
            user=user,
            defaults={
                'role': 'professional',
                'experience_level': '5+',
                'target_role': 'System Administrator',
                'bio': 'DeviX Platform Administrator and Interview Architect'
            }
        )

        AuditLog.log_action(
            action="ADMIN_BOOTSTRAP",
            user=user,
            target_model="User",
            target_id=str(user.id),
            details={"email": admin_email, "created": created}
        )

        status_str = "created" if created else "updated"
        self.stdout.write(self.style.SUCCESS(f"Successfully {status_str} administrator account for '{admin_email}'."))
