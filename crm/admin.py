from django.contrib import admin

from .models import Basvuru, Doktor, Kisi, Randevu, Sube, Temas


@admin.register(Sube)
class SubeAdmin(admin.ModelAdmin):
    list_display = ("ad", "aktif", "sira")
    list_editable = ("aktif", "sira")


@admin.register(Doktor)
class DoktorAdmin(admin.ModelAdmin):
    list_display = ("ad", "brans", "aktif")
    list_filter = ("subeler", "aktif")
    filter_horizontal = ("subeler",)


class BasvuruInline(admin.TabularInline):
    model = Basvuru
    extra = 0
    fields = ("kanal", "kaynak", "asama", "sorumlu", "tercih_sube", "acilis")


@admin.register(Kisi)
class KisiAdmin(admin.ModelAdmin):
    list_display = ("__str__", "telefon", "olusturma")
    search_fields = ("ad", "telefon")
    inlines = [BasvuruInline]


@admin.register(Basvuru)
class BasvuruAdmin(admin.ModelAdmin):
    list_display = ("kisi", "kanal", "kaynak", "asama", "sorumlu", "tercih_sube", "acilis")
    list_filter = ("asama", "kanal", "tercih_sube", "sorumlu")
    search_fields = ("kisi__ad", "kisi__telefon", "kaynak")


@admin.register(Temas)
class TemasAdmin(admin.ModelAdmin):
    list_display = ("kisi", "kanal", "yon", "zaman", "basvuru")
    list_filter = ("kanal", "yon")


@admin.register(Randevu)
class RandevuAdmin(admin.ModelAdmin):
    list_display = ("basvuru", "sube", "doktor", "zaman", "durum")
    list_filter = ("durum", "sube", "doktor")
