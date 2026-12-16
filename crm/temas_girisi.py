"""Tüm kanal girişlerinin geçtiği tek giriş noktası.

Bugün Temas simülatörü buraya çağırır; gerçek entegrasyonlar (WhatsApp BSP webhook'u,
santral olayı, Meta lead webhook'u, web formu) yalnızca kendi olaylarını GelenTemas'a
çevirip temas_al()'ı çağıran ince bir bağdaştırıcı olarak eklenir.

Kurallar: Aday kuralları kararı (birleştirme, Başvuru açma, atama).
"""

from dataclasses import dataclass
from datetime import datetime, timedelta

from django.db import IntegrityError, transaction
from django.db.models import F
from django.utils import timezone

from hesaplar.models import Kullanici, Temsilci

from .models import Basvuru, Kanal, Kisi, Temas
from .telefon import normalize_et

# Son Başvuru bundan daha önce kapandıysa yeni Temas yeni bir Başvuru açar.
YENIDEN_ACMA_SURESI = timedelta(days=30)


@dataclass(frozen=True)
class GelenTemas:
    kanal: Kanal
    telefon: str | None
    icerik: str = ""
    kaynak: str = ""
    ad: str = ""
    zaman: datetime | None = None
    # Gelen aramada aramayı açan Temsilci; yeni Kişiyse Başvuru ona atanır.
    temsilci: Kullanici | None = None
    # Kanalın kendi olay kimliği; aynı olay iki kez gelirse ikinci kez Temas açılmaz.
    dis_kimlik: str = ""


def temas_al(gelen: GelenTemas) -> Temas:
    """Gelen Teması Kişiye bağlar, gerekirse Başvuru açar ve sorumlusunu atar."""
    if gelen.dis_kimlik:
        onceki = Temas.objects.filter(kanal=gelen.kanal, dis_kimlik=gelen.dis_kimlik).first()
        if onceki:
            return onceki

    zaman = gelen.zaman or timezone.now()
    with transaction.atomic():
        kisi = _kisiyi_bul_ya_da_olustur(gelen)
        basvuru = _basvuruyu_sec(kisi, gelen, zaman) or _basvuru_ac(kisi, gelen, zaman)
        return Temas.objects.create(
            kisi=kisi,
            basvuru=basvuru,
            kanal=gelen.kanal,
            yon=Temas.Yon.GELEN,
            zaman=zaman,
            icerik=gelen.icerik,
            kaynak=gelen.kaynak,
            temsilci=gelen.temsilci,
            dis_kimlik=gelen.dis_kimlik,
        )


def _kisiyi_bul_ya_da_olustur(gelen: GelenTemas) -> Kisi:
    if not gelen.telefon:
        # Telefonsuz başvuru ayrı Kişi açar; Temsilci gerekirse elle birleştirir.
        return Kisi.objects.create(ad=gelen.ad)

    telefon = normalize_et(gelen.telefon)
    try:
        with transaction.atomic():
            kisi, _ = Kisi.objects.get_or_create(telefon=telefon, defaults={"ad": gelen.ad})
    except IntegrityError:  # aynı numaradan eşzamanlı iki Temas
        kisi = Kisi.objects.get(telefon=telefon)
    if gelen.ad and not kisi.ad:
        kisi.ad = gelen.ad
        kisi.save(update_fields=["ad"])
    return kisi


def _basvuruyu_sec(kisi: Kisi, gelen: GelenTemas, zaman: datetime) -> Basvuru | None:
    """Temasın ekleneceği mevcut Başvuru; yeni Başvuru gerekiyorsa None."""
    hedef = kisi.basvurular.acik().order_by("-acilis").first() or kisi.basvurular.order_by("-acilis").first()
    if hedef is None:
        return None
    if gelen.kaynak and gelen.kaynak != hedef.kaynak:
        return None
    if not hedef.acik_mi and (hedef.kapanis or hedef.acilis) < zaman - YENIDEN_ACMA_SURESI:
        return None
    # Aşama değişmez; Temas sahibinin gelen kutusuna düşer.
    return hedef


def _basvuru_ac(kisi: Kisi, gelen: GelenTemas, zaman: datetime) -> Basvuru:
    return Basvuru.objects.create(
        kisi=kisi,
        kanal=gelen.kanal,
        kaynak=gelen.kaynak,
        acilis=zaman,
        sorumlu=_sorumlu_sec(gelen),
    )


def _sorumlu_sec(gelen: GelenTemas) -> Kullanici | None:
    if gelen.kanal == Kanal.ARAMA and gelen.temsilci is not None:
        return gelen.temsilci
    # Round-robin: müsait Temsilciler arasında en uzun süredir iş almamış olan.
    sira = (
        Temsilci.objects.musait()
        .select_for_update()
        .order_by(F("son_atama").asc(nulls_first=True), "pk")
        .first()
    )
    if sira is None:
        return None  # Kimse müsait değil: ortak kuyruk.
    sira.son_atama = timezone.now()
    sira.save(update_fields=["son_atama"])
    return sira
