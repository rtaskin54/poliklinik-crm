"""Temsilci gelen kutusu: hangi Başvuru hangi sekmede, hangi sırada ve dönüş hedefine ne kadar kaldı.

Dönüş bekleyen Temas: Başvurunun son giden Temasından sonra gelen her Temas (hiç giden yoksa tüm
gelenler). Dönüş hedefi, bekleyenlerin en eskisinden ILK_DONUS_HEDEFI sonrasıdır; Temsilci giden
bir Temas kaydedince (yazışma, arama) bekleyenler sıfırlanır.
"""

from datetime import UTC, datetime, timedelta

from django.db.models import Count, DateTimeField, F, IntegerField, OuterRef, Q, Subquery, Value
from django.db.models.functions import Coalesce

from .models import Basvuru, Kanal, Temas

ILK_DONUS_HEDEFI = timedelta(minutes=5)

BENIM = "benim"
ORTAK = "ortak"
GOREVLER = "gorevler"
SEKMELER = [(BENIM, "Benim"), (ORTAK, "Ortak kuyruk"), (GOREVLER, "Görevler")]

_EN_ESKI = Value(datetime(2000, 1, 1, tzinfo=UTC), output_field=DateTimeField())


def _isaretle(basvurular):
    """Her Başvuruya son Temas, bekleyen ilk gelen Temas, dönüş hedefi ve yanıtsız WhatsApp sayısını ekler."""
    temaslar = Temas.objects.filter(basvuru=OuterRef("pk")).order_by("-zaman")
    bekleyen = Temas.objects.filter(
        basvuru=OuterRef("pk"),
        yon=Temas.Yon.GELEN,
        zaman__gt=Coalesce(OuterRef("son_giden"), _EN_ESKI),
    )
    return basvurular.select_related("kisi", "sorumlu").annotate(
        son_temas=Subquery(temaslar.values("zaman")[:1]),
        son_icerik=Subquery(temaslar.values("icerik")[:1]),
        son_kanal=Subquery(temaslar.values("kanal")[:1]),
        son_giden=Subquery(temaslar.filter(yon=Temas.Yon.GIDEN).values("zaman")[:1]),
        ilk_bekleyen=Subquery(bekleyen.order_by("zaman").values("zaman")[:1]),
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
        F("ilk_bekleyen").asc(nulls_last=True), F("son_temas").desc(nulls_last=True)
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


def donus_hedefi(basvuru):
    """_isaretle'den geçmiş bir Başvurunun dönüş hedefi; bekleyen Temas yoksa None."""
    return basvuru.ilk_bekleyen + ILK_DONUS_HEDEFI if basvuru.ilk_bekleyen else None
