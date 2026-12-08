from django.conf import settings
from django.contrib.auth.hashers import check_password, make_password
from django.db import models


class Department(models.Model):
    department_id = models.IntegerField(primary_key=True)
    department_name = models.CharField(max_length=150, unique=True)

    def __str__(self):
        return f"{self.department_id} - {self.department_name}"


class Staff(models.Model):
    ROLE_INCHARGE = 'student_in_charge'
    ROLE_HOD = 'hod'
    ROLE_PRINCIPAL = 'principal'
    ROLE_CHOICES = [
        (ROLE_INCHARGE, 'Student in charge'),
        (ROLE_HOD, 'HOD'),
        (ROLE_PRINCIPAL, 'Principal'),
    ]

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='staff_profile', null=True, blank=True)
    email = models.EmailField(unique=True)
    password = models.CharField(max_length=255)
    designation = models.CharField(max_length=30, choices=ROLE_CHOICES)
    department = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True, blank=True, related_name='staff_members')

    def set_password(self, raw_password):
        self.password = make_password(raw_password)

    def check_password(self, raw_password):
        if not self.password:
            return False
        if self.password.startswith(('pbkdf2_', 'argon2$', 'bcrypt$', 'scrypt$')):
            return check_password(raw_password, self.password)
        return self.password == raw_password

    def __str__(self):
        return f"{self.email} ({self.get_designation_display()})"


class ppd(models.Model):
    Name = models.CharField(max_length=255)
    Roll = models.IntegerField(null=True, blank=True)
    section = models.CharField(max_length=255, null=True, blank=True)
    cgpa = models.FloatField(null=True, blank=True)
    mentor = models.CharField(max_length=255, null=True, blank=True)
    department = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True, blank=True, related_name='students')

    def __str__(self):
        return self.Name