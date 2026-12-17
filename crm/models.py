from datetime import timedelta

from django.conf import settings
from django.db import models
from django.db.models import Q


class Kanal(models.TextChoices):
    WHATSAPP = "whatsapp", "WhatsApp"
    ARAMA = "arama", "Arama"
    META_FORMU = "meta_formu", "Meta formu"
    WEB_FORMU = "web_formu", "Web formu"


class Sube(models.Model):
    """Polikliniğin fiziksel lokasyonlarından biri. Sayısı sabit kodlanmaz."""

    ad = models.CharField(max_length=100, unique=True)
    aktif = models.BooleanField(default=True)
    sira = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["sira", "ad"]
        verbose_name = "Şube"
        verbose_name_plural = "Şubeler"

    def __str__(self):
        return self.ad


class Doktor(models.Model):
    ad = models.CharField(max_length=150)
    brans = models.CharField("branş", max_length=100, blank=True)
    subeler = models.ManyToManyField(Sube, related_name="doktorlar", verbose_name="şubeler")
    aktif = models.BooleanField(default=True)

    class Meta:
        ordering = ["ad"]
        verbose_name = "Doktor"
        verbose_name_plural = "Doktorlar"

    def __str__(self):
        return self.ad


class Kisi(models.Model):
    """Telefon numarasıyla (E.164) tekil olarak tanınan insan. Telefonsuz Kişi ayrı tutulur."""

    telefon = models.CharField(max_length=20, unique=True, null=True, blank=True)
    ad = models.CharField(max_length=150, blank=True)
    olusturma = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Kişi"
        verbose_name_plural = "Kişiler"

    def __str__(self):
        return self.ad or self.telefon or f"Kişi {self.pk}"

    @property
    def hasta_mi(self):
        return self.basvurular.filter(asama=Basvuru.Asama.GELDI).exists()


class BasvuruQuerySet(models.QuerySet):
    def acik(self):
        return self.exclude(asama__in=Basvuru.KAPALI_ASAMALAR)


class Basvuru(models.Model):
    """Bir Kişinin polikliniğe tek bir yolculuğu."""

    class Asama(models.TextChoices):
        YENI = "yeni", "Yeni"
        ULASILDI = "ulasildi", "Ulaşıldı"
        RANDEVU_VERILDI = "randevu_verildi", "Randevu verildi"
        GELDI = "geldi", "Geldi"
        ULASILAMADI = "ulasilamadi", "Ulaşılamadı"
        ILGILENMIYOR = "ilgilenmiyor", "İlgilenmiyor"

    KAPALI_ASAMALAR = (Asama.GELDI, Asama.ULASILAMADI, Asama.ILGILENMIYOR)

    kisi = models.ForeignKey(Kisi, on_delete=models.CASCADE, related_name="basvurular")
    kanal = models.CharField("ilk kanal", max_length=16, choices=Kanal)
    kaynak = models.CharField(
        "reklam kaynağı", max_length=150, blank=True, help_text="Kampanya / reklam adı; boşsa organik."
    )
    asama = models.CharField(max_length=20, choices=Asama, default=Asama.YENI)
    sorumlu = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="basvurular",
        verbose_name="sorumlu Temsilci",
        limit_choices_to={"rol": "temsilci"},
    )
    tercih_sube = models.ForeignKey(
        Sube, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="tercih edilen Şube"
    )
    hasta_adi = models.CharField(
        max_length=150, blank=True, help_text="Hasta Kişinin kendisi değilse (ör. çocuğu)."
    )
    takip_tarihi = models.DateTimeField(null=True, blank=True)
    acilis = models.DateTimeField()
    kapanis = models.DateTimeField(null=True, blank=True)

    objects = BasvuruQuerySet.as_manager()

    class Meta:
        ordering = ["-acilis"]
        verbose_name = "Başvuru"
        verbose_name_plural = "Başvurular"
        constraints = [
            models.CheckConstraint(
                condition=Q(kapanis__isnull=True) | Q(asama__in=["geldi", "ulasilamadi", "ilgilenmiyor"]),
                name="basvuru_kapanis_yalnizca_kapali_asamada",
            )
        ]

    def __str__(self):
        return f"{self.kisi} · {self.get_asama_display()}"

    @property
    def acik_mi(self):
        return self.asama not in self.KAPALI_ASAMALAR


class Temas(models.Model):
    """Bir Kişiyle tek bir etkileşim. Gelen Temaslar yalnızca crm.temas_girisi.temas_al() ile oluşur."""

    class Yon(models.TextChoices):
        GELEN = "gelen", "Gelen"
        GIDEN = "giden", "Giden"

    class AramaSonucu(models.TextChoices):
        # Boş: arama henüz sonuçlanmadı (çalıyor / aranıyor).
        CEVAPLANDI = "cevaplandi", "Görüşüldü"
        KACTI = "kacti", "Kaçan arama"  # gelen arama açılmadı
        CEVAPSIZ = "cevapsiz", "Cevap yok"  # giden arama açılmadı: başarısız deneme

    kisi = models.ForeignKey(Kisi, on_delete=models.CASCADE, related_name="temaslar")
    basvuru = models.ForeignKey(
        Basvuru, on_delete=models.SET_NULL, null=True, blank=True, related_name="temaslar"
    )
    kanal = models.CharField(max_length=16, choices=Kanal)
    yon = models.CharField(max_length=8, choices=Yon, default=Yon.GELEN)
    zaman = models.DateTimeField()
    icerik = models.TextField(blank=True)
    kaynak = models.CharField("reklam kaynağı", max_length=150, blank=True)
    temsilci = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="temaslar",
        help_text="Temasa katılan Temsilci (ör. aramayı açan).",
    )
    arama_sonucu = models.CharField(max_length=12, choices=AramaSonucu, blank=True)
    notu = models.TextField("Temsilci notu", blank=True)
    # Gerçek entegrasyonda kanalın kendi kimliği (mesaj / çağrı / form id); tekrar gelen olayı yutmak için.
    dis_kimlik = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["-zaman"]
        verbose_name = "Temas"
        verbose_name_plural = "Temaslar"
        constraints = [
            models.UniqueConstraint(
                fields=["kanal", "dis_kimlik"],
                condition=~Q(dis_kimlik=""),
                name="temas_kanal_dis_kimlik_tekil",
            )
        ]

    def __str__(self):
        return f"{self.get_kanal_display()} · {self.kisi} · {self.zaman:%d.%m.%Y %H:%M}"


class Olay(models.Model):
    """Başvurunun zaman çizelgesine giren, Temas olmayan kayıt: Temsilci notu ya da sistem olayı."""

    class Tur(models.TextChoices):
        NOT = "not", "Not"
        ASAMA = "asama", "Aşama değişikliği"
        ATAMA = "atama", "Atama"

    basvuru = models.ForeignKey(Basvuru, on_delete=models.CASCADE, related_name="olaylar")
    tur = models.CharField(max_length=8, choices=Tur)
    metin = models.TextField()
    kullanici = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    zaman = models.DateTimeField()

    class Meta:
        ordering = ["zaman"]
        verbose_name = "Olay"
        verbose_name_plural = "Olaylar"

    def __str__(self):
        return f"{self.get_tur_display()} · {self.metin[:40]}"


class Randevu(models.Model):
    """Bir Başvurunun Şube ve doktordaki randevusu. Kurallar crm.randevu'dadır; klinik veri tutulmaz."""

    class Durum(models.TextChoices):
        VERILDI = "verildi", "Verildi"
        GELDI = "geldi", "Geldi"
        GELMEDI = "gelmedi", "Gelmedi"
        IPTAL = "iptal", "İptal"

    basvuru = models.ForeignKey(Basvuru, on_delete=models.CASCADE, related_name="randevular")
    sube = models.ForeignKey(Sube, on_delete=models.PROTECT, related_name="randevular")
    doktor = models.ForeignKey(Doktor, on_delete=models.PROTECT, related_name="randevular")
    zaman = models.DateTimeField()
    sure = models.DurationField("süre", default=timedelta(minutes=30))
    durum = models.CharField(max_length=10, choices=Durum, default=Durum.VERILDI)
    veren = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="verdigi_randevular",
        help_text="Randevuyu veren Temsilci; randevu ölçütleri ona yazılır.",
    )
    olusturma = models.DateTimeField(auto_now_add=True)
    sonuc_zamani = models.DateTimeField("sonuçlanma", null=True, blank=True)

    class Meta:
        ordering = ["zaman"]
        verbose_name = "Randevu"
        verbose_name_plural = "Randevular"
        constraints = [
            models.UniqueConstraint(
                fields=["basvuru"], condition=Q(durum="verildi"), name="randevu_basvuru_basina_tek_bekleyen"
            )
        ]

    @property
    def bitis(self):
        return self.zaman + self.sure

    def __str__(self):
        return f"{self.basvuru.kisi} · {self.sube} · {self.zaman:%d.%m.%Y %H:%M}"
