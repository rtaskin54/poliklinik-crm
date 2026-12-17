from django.contrib import admin

from .models import GeriBildirim


@admin.register(GeriBildirim)
class GeriBildirimAdmin(admin.ModelAdmin):
    list_display = ("olusturma", "yazan_adi", "ekran_adi", "metin")
    list_filter = ("ekran_adi", "yazan_adi")
    readonly_fields = [f.name for f in GeriBildirim._meta.fields]

    def has_add_permission(self, request):
        return False
