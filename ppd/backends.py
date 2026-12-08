from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend
from .models import Staff

AuthUser = get_user_model()


class EmailAuthBackend(ModelBackend):
    def authenticate(self, request, username=None, password=None, email=None, **kwargs):
        login_email = (email or username or '').strip().lower()
        if not login_email or not password:
            return None

        staff = Staff.objects.select_related('user').filter(email__iexact=login_email).first()
        if staff:
            if not staff.check_password(password):
                return None
            if staff.user and self.user_can_authenticate(staff.user):
                return staff.user
            user, created = AuthUser.objects.get_or_create(username=staff.email, defaults={'email': staff.email})
            if created:
                user.set_password(password)
                user.save()
            staff.user = user
            staff.save(update_fields=['user'])
            return user if self.user_can_authenticate(user) else None

        user = AuthUser.objects.filter(email__iexact=login_email).first()
        return user if user and user.check_password(password) and self.user_can_authenticate(user) else None