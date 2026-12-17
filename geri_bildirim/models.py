from django.conf import settings
from django.db import models

METIN_SINIRI = 4000


class GeriBildirim(models.Model):
    """Demoyu deneyen müşterinin uygulama içinden yazdığı not.

    Demo verisinden bilerek ayrı bir uygulamada durur: demo verisi sıfırlanırken (Kullanıcılar dahil)
    silinmez. Bu yüzden yazan hesap, Kullanıcı silinse de okunabilsin diye adıyla birlikte saklanır.
    """

    metin = models.TextField(max_length=METIN_SINIRI)
    ekran = models.CharField("ekran adresi", max_length=500)
    ekran_adi = models.CharField("ekran", max_length=100, blank=True)
    yazan = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    yazan_adi = models.CharField("yazan hesap", max_length=150)
    yazan_rol = models.CharField(max_length=16, blank=True)
    olusturma = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-olusturma"]
        verbose_name = "Geri bildirim"
        verbose_name_plural = "Geri bildirimler"

    def __str__(self):
        return f"{self.yazan_adi} · {self.ekran_adi or self.ekran}"
