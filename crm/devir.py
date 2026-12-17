"""Yöneticinin elle iş devri. Otomatik devir yoktur (Aday kuralları kararı).

İki yol var: ŞİMDİ bandındaki geciken bir işi bir Temsilciye vermek (ata) ve bir Temsilcinin
(ör. giriş yapmamış olanın) seçilen açık işlerini başkalarına devretmek (devret). Hedef seçenekleri:
müsait Temsilcilere sırayla dağıt, tek bir Temsilciye ver ya da ortak kuyruğa bırak.

Devir Başvurunun sorumlusunu değiştirir ve zaman çizelgesine Atama Olayı olarak yazılır. Ölçütler
işi kim yaparsa ona yazılır (bkz. crm.pano). Demoda geçici devir, geri alma ve erişim kaydı yoktur.
"""

from django.db import transaction
from django.db.models import F
from django.utils import timezone

from hesaplar.models import Kullanici, Temsilci

from .aday_karti import GecersizIslem, olay_yaz
from .models import Basvuru, Olay

SIRAYLA = "sirayla"
TEK = "tek"
ORTAK = "ortak"
HEDEFLER = [(SIRAYLA, "Müsait Temsilcilere sırayla dağıt"), (TEK, "Tek Temsilciye ver"), (ORTAK, "Ortak kuyruğa bırak")]


def _sorumlu_adi(kullanici):
    return str(kullanici) if kullanici else "ortak kuyruk"


def _degistir(basvuru, yeni, yonetici):
    eski = basvuru.sorumlu
    if (eski and eski.pk) == (yeni and yeni.pk):
        return False
    basvuru.sorumlu = yeni
    basvuru.save(update_fields=["sorumlu"])
    olay_yaz(
        basvuru,
        Olay.Tur.ATAMA,
        f"{yonetici} işi devretti: {_sorumlu_adi(eski)} → {_sorumlu_adi(yeni)}.",
        yonetici,
    )
    return True


def _hedef_temsilci(temsilci):
    if temsilci is None or not temsilci.is_active or temsilci.rol != Kullanici.Rol.TEMSILCI:
        raise GecersizIslem("Temsilci seçin.")
    return temsilci


def ata(basvuru, temsilci, yonetici):
    """Tek bir açık işi bir Temsilciye verir (ŞİMDİ bandındaki geciken işler)."""
    if not basvuru.acik_mi:
        raise GecersizIslem("Bu Başvuru kapalı.")
    with transaction.atomic():
        return _degistir(basvuru, _hedef_temsilci(temsilci), yonetici)


def devret(kaynak, basvuru_idleri, hedef, yonetici, hedef_temsilci=None) -> int:
    """Kaynak Temsilcinin seçilen açık işlerini devreder; devredilen iş sayısını döner."""
    if hedef not in dict(HEDEFLER):
        raise GecersizIslem("Devir hedefini seçin.")
    basvurular = list(
        Basvuru.objects.acik().filter(sorumlu=kaynak, pk__in=basvuru_idleri).select_related("sorumlu").order_by("acilis")
    )
    if not basvurular:
        raise GecersizIslem("Devredilecek iş seçin.")

    with transaction.atomic():
        if hedef == ORTAK:
            alicilar = [None]
        elif hedef == TEK:
            alici = _hedef_temsilci(hedef_temsilci)
            if alici.pk == kaynak.pk:
                raise GecersizIslem("İşler aynı Temsilciye devredilemez.")
            alicilar = [alici]
        else:
            alicilar = list(
                Temsilci.objects.musait()
                .exclude(pk=kaynak.pk)
                .select_for_update()
                .order_by(F("son_atama").asc(nulls_first=True), "pk")
            )
            if not alicilar:
                raise GecersizIslem("Müsait Temsilci yok.")

        for i, basvuru in enumerate(basvurular):
            alici = alicilar[i % len(alicilar)]
            _degistir(basvuru, alici, yonetici)
            if hedef == SIRAYLA:
                alici.son_atama = timezone.now()
                alici.save(update_fields=["son_atama"])
    return len(basvurular)
