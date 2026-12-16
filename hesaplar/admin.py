from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Kullanici


@admin.register(Kullanici)
class KullaniciAdmin(UserAdmin):
    list_display = ("username", "first_name", "last_name", "rol", "durum", "is_active")
    list_filter = ("rol", "durum", "is_active")
    fieldsets = UserAdmin.fieldsets + (("CRM", {"fields": ("rol", "durum", "son_atama")}),)
