"""Temsilci gelen kutusu: hangi Başvuru hangi sekmede, hangi sırada ve dönüş hedefine ne kadar kaldı.

Yanıt: giden her Temas (yazışma, arama denemesi) ve görüşülen gelen arama. Dönüş bekleyen Temas:
Başvurunun son yanıtından sonra gelen, görüşülmemiş her Temas (hiç yanıt yoksa tüm gelenler).
Her bekleyenin hedefi kendi zamanından ILK_DONUS_HEDEFI sonrasıdır, kaçan aramanınki
KACAN_ARAMA_HEDEFI sonrası; süreler yalnızca mesai içinde işler (bkz. mesai). Başvurunun dönüş hedefi
bunların en erkenidir. Yanıt kaydedilince bekleyenler sıfırlanır.

Mesai kuralı Python'da uygulanır: veritabanı yalnızca en eski bekleyenleri getirir (ve gecikenleri duvar
saatiyle kabaca süzer), hedef ve sıralama burada hesaplanır.
"""

from datetime import UTC, datetime, timedelta

from django.db.models import (
    Count,
    DateTimeField,
    F,
    IntegerField,
    OuterRef,
    Q,
    Subquery,
    Value,
)
from django.db.models.functions import Coalesce

from . import mesai
from .models import Basvuru, Kanal, Temas

ILK_DONUS_HEDEFI = timedelta(minutes=5)
KACAN_ARAMA_HEDEFI = timedelta(minutes=15)

_YANIT = Q(yon=Temas.Yon.GIDEN) | Q(arama_sonucu=Temas.AramaSonucu.CEVAPLANDI)

BENIM = "benim"
ORTAK = "ortak"
GOREVLER = "gorevler"
SEKMELER = [(BENIM, "Benim"), (ORTAK, "Ortak kuyruk"), (GOREVLER, "Görevler")]

_EN_ESKI_AN = datetime(2000, 1, 1, tzinfo=UTC)
_EN_ESKI = Value(_EN_ESKI_AN, output_field=DateTimeField())


def _isaretle(basvurular):
    """Her Başvuruya son Temas, dönüş hedefi ve yanıtsız WhatsApp sayısını ekler."""
    temaslar = Temas.objects.filter(basvuru=OuterRef("pk")).order_by("-zaman")
    bekleyen = Temas.objects.filter(
        basvuru=OuterRef("pk"),
        yon=Temas.Yon.GELEN,
        zaman__gt=Coalesce(OuterRef("son_yanit"), _EN_ESKI),
    ).exclude(arama_sonucu=Temas.AramaSonucu.CEVAPLANDI)
    kacan = Q(arama_sonucu=Temas.AramaSonucu.KACTI)
    return basvurular.select_related("kisi", "sorumlu").annotate(
        son_temas=Subquery(temaslar.values("zaman")[:1]),
        son_icerik=Subquery(temaslar.values("icerik")[:1]),
        son_kanal=Subquery(temaslar.values("kanal")[:1]),
        son_yanit=Subquery(temaslar.filter(_YANIT).values("zaman")[:1]),
        ilk_kacan=Subquery(bekleyen.filter(kacan).order_by("zaman").values("zaman")[:1]),
        ilk_bekleyen=Subquery(bekleyen.exclude(kacan).order_by("zaman").values("zaman")[:1]),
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


def _hedefle(basvurular):
    """_isaretle'den geçmiş Başvuruları listeye çevirir ve her birine dönüş hedefini (yoksa None) yazar."""
    basvurular = list(basvurular)
    for b in basvurular:
        hedefler = []
        if b.ilk_kacan:
            hedefler.append(mesai.hedef(b.ilk_kacan, KACAN_ARAMA_HEDEFI))
        if b.ilk_bekleyen:
            hedefler.append(mesai.hedef(b.ilk_bekleyen, ILK_DONUS_HEDEFI))
        b.hedef = min(hedefler, default=None)
    return basvurular


def _en_acil_once(b):
    return (b.hedef is None, b.hedef or _EN_ESKI_AN)


def isaretli(basvurular):
    """Başvurular dönüş hedefi, son Temas ve yanıtsız WhatsApp sayısıyla; liste döner."""
    return _hedefle(_isaretle(basvurular))


def isler(kullanici, sekme):
    """Sekmedeki Başvurular, en acil olan en üstte."""
    acik = Basvuru.objects.acik()
    if sekme == GOREVLER:
        return isaretli(acik.filter(sorumlu=kullanici, takip_tarihi__isnull=False).order_by("takip_tarihi"))
    kapsam = acik.filter(sorumlu__isnull=True) if sekme == ORTAK else acik.filter(sorumlu=kullanici)
    isler_ = _hedefle(_isaretle(kapsam).order_by(F("son_temas").desc(nulls_last=True)))
    return sorted(isler_, key=_en_acil_once)  # sıralama kararlı: eşit hedefte son Temas yenisi önce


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
    # Mesai hedefi duvar saatindekinden erken olamaz: önce duvar saatiyle geçmiş olanlar süzülür.
    adaylar = _isaretle(Basvuru.objects.acik()).filter(
        Q(ilk_kacan__lt=simdi - KACAN_ARAMA_HEDEFI) | Q(ilk_bekleyen__lt=simdi - ILK_DONUS_HEDEFI)
    )
    return sorted((b for b in _hedefle(adaylar) if b.hedef < simdi), key=_en_acil_once)


def donus_hedefi(basvuru):
    """isler / isaretli / geciken_isler'den gelen bir Başvurunun dönüş hedefi; bekleyen Temas yoksa None."""
    return basvuru.hedef
