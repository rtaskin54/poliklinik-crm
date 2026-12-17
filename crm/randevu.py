"""Randevu modülü: Aday kartından Randevu verme ve Randevunun sonucunu işaretleme.

Randevu verilince Başvuru "Randevu verildi"ye geçer. Randevu "geldi" işaretlenince Başvuru
"Geldi" olarak kapanır ve Kişi Hasta sayılır. "Gelmedi" ya da "iptal" Başvuruyu Ulaşıldı'ya
döndürür ve takip tarihini şimdiye çeker: iş, "yeniden randevu ver" görevi olarak Temsilcinin
Görevler sekmesine düşer.

Bir Başvurunun aynı anda tek bekleyen Randevusu olur; aynı doktora çakışan saatte Randevu
verilmez. Demoda Resepsiyon rolü yok: sonucu Temsilci karttan, herkes Randevular ekranından
işaretler; randevu saatinden önce de işaretlenebilir (toplantıda gösterilebilsin diye).
"""

from datetime import date, datetime, time, timedelta

from django.db import transaction
from django.db.models import DateTimeField, ExpressionWrapper, F
from django.utils import timezone

from . import aday_karti as ak
from .aday_karti import GecersizIslem
from .models import Basvuru, Doktor, Olay, Randevu, Sube

Asama = Basvuru.Asama
Durum = Randevu.Durum

SURELER = [timedelta(minutes=d) for d in (15, 30, 45, 60)]
VARSAYILAN_SURE = timedelta(minutes=30)

# Randevu verilebilen aşamalar; "Randevu verildi"deki Başvurunun önce bekleyen Randevusu sonuçlanır.
_VERILEBILIR = (Asama.YENI, Asama.ULASILDI)


def bekleyen_randevu(basvuru) -> Randevu | None:
    return basvuru.randevular.select_related("sube", "doktor").filter(durum=Durum.VERILDI).first()


def subenin_doktorlari(sube):
    if sube is None:
        return Doktor.objects.none()
    return sube.doktorlar.filter(aktif=True)


def cakisan_randevu(doktor, zaman, sure, haric=None) -> Randevu | None:
    """Doktorun [zaman, zaman+sure) aralığıyla örtüşen, iptal edilmemiş Randevusu."""
    bitis = ExpressionWrapper(F("zaman") + F("sure"), output_field=DateTimeField())
    adaylar = (
        Randevu.objects.filter(doktor=doktor, durum__in=(Durum.VERILDI, Durum.GELDI), zaman__lt=zaman + sure)
        .annotate(bitis_zamani=bitis)
        .filter(bitis_zamani__gt=zaman)
    )
    if haric is not None:
        adaylar = adaylar.exclude(pk=haric.pk)
    return adaylar.order_by("zaman").first()


def randevu_ver(basvuru, kullanici, sube, doktor, zaman: datetime | None, sure=VARSAYILAN_SURE) -> Randevu:
    ak.eylem_kontrolu(basvuru, kullanici)
    if bekleyen_randevu(basvuru):
        raise GecersizIslem("Bu Başvurunun bekleyen bir Randevusu var; önce onu sonuçlandırın.")
    if basvuru.asama not in _VERILEBILIR:
        raise GecersizIslem(f"{basvuru.get_asama_display()} aşamasındaki Başvuruya Randevu verilemez.")
    if sube is None or not sube.aktif:
        raise GecersizIslem("Şube seçin.")
    if doktor is None or not doktor.aktif:
        raise GecersizIslem("Doktor seçin.")
    if not doktor.subeler.filter(pk=sube.pk).exists():
        raise GecersizIslem(f"{doktor} {sube} şubesinde çalışmıyor.")
    if zaman is None:
        raise GecersizIslem("Randevu tarih ve saatini seçin.")
    if zaman < timezone.now():
        raise GecersizIslem("Geçmiş bir saate Randevu verilemez.")
    if sure not in SURELER:
        raise GecersizIslem("Süreyi seçin.")

    with transaction.atomic():
        # Aynı doktora eşzamanlı iki Randevu verilmesin: doktor satırını kilitle (PostgreSQL).
        Doktor.objects.select_for_update().filter(pk=doktor.pk).first()
        cakisan = cakisan_randevu(doktor, zaman, sure)
        if cakisan:
            yerel = timezone.localtime(cakisan.zaman)
            raise GecersizIslem(
                f"{doktor} o saatte dolu ({yerel:%d.%m %H:%M}, {int(cakisan.sure.total_seconds() // 60)} dk)."
            )
        randevu = Randevu.objects.create(
            basvuru=basvuru, sube=sube, doktor=doktor, zaman=zaman, sure=sure, veren=kullanici
        )
        basvuru.takip_tarihi = None
        basvuru.save(update_fields=["takip_tarihi"])
        ak.asamaya_gec(basvuru, Asama.RANDEVU_VERILDI, kullanici, randevu_ozeti(randevu))
    return randevu


def randevu_sonuclandir(randevu, kullanici, durum):
    """Randevuyu geldi / gelmedi / iptal olarak işaretler ve Başvurunun aşamasını ona göre taşır."""
    if durum not in (Durum.GELDI, Durum.GELMEDI, Durum.IPTAL):
        raise GecersizIslem("Randevu sonucunu seçin.")
    with transaction.atomic():
        guncellenen = Randevu.objects.filter(pk=randevu.pk, durum=Durum.VERILDI).update(
            durum=durum, sonuc_zamani=timezone.now()
        )
        if not guncellenen:
            raise GecersizIslem("Bu Randevu zaten sonuçlandı.")
        randevu.refresh_from_db()
        basvuru = Basvuru.objects.select_for_update().get(pk=randevu.basvuru_id)
        ozet = randevu_ozeti(randevu)
        if not basvuru.acik_mi:
            # Başvuru bu arada kapatıldıysa yalnızca Randevu işaretlenir.
            ak.olay_yaz(basvuru, Olay.Tur.NOT, f"Randevu {randevu.get_durum_display().lower()}: {ozet}", kullanici)
        elif durum == Durum.GELDI:
            ak.asamaya_gec(basvuru, Asama.GELDI, kullanici, f"Randevuya geldi: {ozet}")
        else:
            neden = "Randevuya gelmedi" if durum == Durum.GELMEDI else "Randevu iptal"
            ak.asamaya_gec(basvuru, Asama.ULASILDI, kullanici, f"{neden}: {ozet}")
            basvuru.takip_tarihi = timezone.now()
            basvuru.save(update_fields=["takip_tarihi"])
            ak.olay_yaz(basvuru, Olay.Tur.NOT, "Görev: yeniden Randevu verin.", kullanici)
    randevu.basvuru = basvuru
    return randevu


def randevu_ozeti(randevu):
    return f"{timezone.localtime(randevu.zaman):%d.%m.%Y %H:%M} · {randevu.sube} · {randevu.doktor}"


def gunun_randevulari(gun: date, sube=None):
    """Randevular ekranı: bir günün Randevuları, saat sırasıyla."""
    tz = timezone.get_current_timezone()
    bas = datetime.combine(gun, time.min, tzinfo=tz)
    randevular = Randevu.objects.filter(zaman__gte=bas, zaman__lt=bas + timedelta(days=1))
    if sube is not None:
        randevular = randevular.filter(sube=sube)
    return randevular.select_related("sube", "doktor", "basvuru__kisi", "basvuru__sorumlu", "veren").order_by(
        "zaman", "sube__sira", "doktor__ad"
    )
