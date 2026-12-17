"""Temsilci gelen kutusu: hangi Başvuru hangi sekmede, hangi sırada ve dönüş hedefine ne kadar kaldı.

Yanıt: giden her Temas (yazışma, arama denemesi) ve görüşülen gelen arama. Dönüş bekleyen Temas:
Başvurunun son yanıtından sonra gelen, görüşülmemiş her Temas (hiç yanıt yoksa tüm gelenler).
Her bekleyenin hedefi kendi zamanından ILK_DONUS_HEDEFI sonrasıdır, kaçan aramanınki
KACAN_ARAMA_HEDEFI sonrası; Başvurunun dönüş hedefi bunların en erkenidir. Yanıt kaydedilince
bekleyenler sıfırlanır.
"""

from datetime import UTC, datetime, timedelta

from django.db.models import (
    Case,
    Count,
    DateTimeField,
    ExpressionWrapper,
    F,
    IntegerField,
    OuterRef,
    Q,
    Subquery,
    Value,
    When,
)
from django.db.models.functions import Coalesce

from .models import Basvuru, Kanal, Temas

ILK_DONUS_HEDEFI = timedelta(minutes=5)
KACAN_ARAMA_HEDEFI = timedelta(minutes=15)

_YANIT = Q(yon=Temas.Yon.GIDEN) | Q(arama_sonucu=Temas.AramaSonucu.CEVAPLANDI)

BENIM = "benim"
ORTAK = "ortak"
GOREVLER = "gorevler"
SEKMELER = [(BENIM, "Benim"), (ORTAK, "Ortak kuyruk"), (GOREVLER, "Görevler")]

_EN_ESKI = Value(datetime(2000, 1, 1, tzinfo=UTC), output_field=DateTimeField())


def _hedef(sure):
    return ExpressionWrapper(F("zaman") + Value(sure), output_field=DateTimeField())


def _isaretle(basvurular):
    """Her Başvuruya son Temas, dönüş hedefi ve yanıtsız WhatsApp sayısını ekler."""
    temaslar = Temas.objects.filter(basvuru=OuterRef("pk")).order_by("-zaman")
    bekleyen = Temas.objects.filter(
        basvuru=OuterRef("pk"),
        yon=Temas.Yon.GELEN,
        zaman__gt=Coalesce(OuterRef("son_yanit"), _EN_ESKI),
    ).exclude(arama_sonucu=Temas.AramaSonucu.CEVAPLANDI)
    hedefler = bekleyen.annotate(
        hedef=Case(
            When(arama_sonucu=Temas.AramaSonucu.KACTI, then=_hedef(KACAN_ARAMA_HEDEFI)),
            default=_hedef(ILK_DONUS_HEDEFI),
            output_field=DateTimeField(),
        )
    ).order_by("hedef")
    return basvurular.select_related("kisi", "sorumlu").annotate(
        son_temas=Subquery(temaslar.values("zaman")[:1]),
        son_icerik=Subquery(temaslar.values("icerik")[:1]),
        son_kanal=Subquery(temaslar.values("kanal")[:1]),
        son_yanit=Subquery(temaslar.filter(_YANIT).values("zaman")[:1]),
        hedef=Subquery(hedefler.values("hedef")[:1]),
        yanitsiz_whatsapp=Coalesce(
            Subquery(
                bekleyen.filter(kanal=Kanal.WHATSAPP)
                .order_by()
                .values("basvuru")
                .annotate(n=Count("pk"))
                .values("n"),
                output_field=IntegerField(),
            ),
            0,
        ),
    )


def isler(kullanici, sekme):
    """Sekmedeki Başvurular, en acil olan en üstte."""
    acik = Basvuru.objects.acik()
    if sekme == GOREVLER:
        return _isaretle(acik.filter(sorumlu=kullanici, takip_tarihi__isnull=False)).order_by(
            "takip_tarihi"
        )
    kapsam = acik.filter(sorumlu__isnull=True) if sekme == ORTAK else acik.filter(sorumlu=kullanici)
    return _isaretle(kapsam).order_by(
        F("hedef").asc(nulls_last=True), F("son_temas").desc(nulls_last=True)
    )


def sekme_sayilari(kullanici):
    acik = Basvuru.objects.acik()
    return acik.aggregate(
        **{
            BENIM: Count("pk", filter=Q(sorumlu=kullanici)),
            ORTAK: Count("pk", filter=Q(sorumlu__isnull=True)),
            GOREVLER: Count("pk", filter=Q(sorumlu=kullanici, takip_tarihi__isnull=False)),
        }
    )


def geciken_isler(simdi):
    """Dönüş hedefi geçmiş açık Başvurular (Yönetici panosunun ŞİMDİ bandı), en çok geciken önce."""
    return _isaretle(Basvuru.objects.acik()).filter(hedef__lt=simdi).order_by("hedef")


def donus_hedefi(basvuru):
    """_isaretle'den geçmiş bir Başvurunun dönüş hedefi; bekleyen Temas yoksa None."""
    return basvuru.hedef
