from django.contrib import admin
from .models import Department, Staff, ppd

admin.site.register([Department, Staff, ppd])