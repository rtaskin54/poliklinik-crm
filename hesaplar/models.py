from django.contrib.auth.models import AbstractUser, UserManager
from django.db import models


class Kullanici(AbstractUser):
    """CRM'e giriş yapan herkes. Demoda iki rol var: Yönetici ve Temsilci."""

    class Rol(models.TextChoices):
        YONETICI = "yonetici", "Yönetici"
        TEMSILCI = "temsilci", "Temsilci"

    class Durum(models.TextChoices):
        MUSAIT = "musait", "Müsait"
        MOLADA = "molada", "Molada"
        CEVRIMDISI = "cevrimdisi", "Çevrimdışı"

    rol = models.CharField(max_length=16, choices=Rol, default=Rol.TEMSILCI)
    durum = models.CharField(max_length=16, choices=Durum, default=Durum.CEVRIMDISI)
    # Round-robin atamada sıradaki Temsilciyi bulmak için: en uzun süredir iş almamış olan önce.
    son_atama = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Kullanıcı"
        verbose_name_plural = "Kullanıcılar"

    def __str__(self):
        return self.get_full_name() or self.username

    @property
    def yonetici_mi(self):
        return self.rol == self.Rol.YONETICI

    @property
    def temsilci_mi(self):
        return self.rol == self.Rol.TEMSILCI


class TemsilciManager(UserManager):
    def get_queryset(self):
        return super().get_queryset().filter(rol=Kullanici.Rol.TEMSILCI)

    def musait(self):
        return self.filter(is_active=True, durum=Kullanici.Durum.MUSAIT)


class Temsilci(Kullanici):
    """Çağrı Merkezi'nde Adaylarla Temas kuran ve Başvuruları yürüten Kullanıcı."""

    objects = TemsilciManager()

    class Meta:
        proxy = True
        verbose_name = "Temsilci"
        verbose_name_plural = "Temsilciler"

    def save(self, *args, **kwargs):
        self.rol = Kullanici.Rol.TEMSILCI
        super().save(*args, **kwargs)
