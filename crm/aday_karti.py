"""Aday kartındaki Temsilci eylemleri: yazışma, arama, not ve aşama ilerletme.

Her eylem bir Başvuru üzerinde çalışır ve kurala aykırıysa GecersizIslem yükseltir; görünüm
mesajı Temsilciye gösterir. Aşama değişiklikleri ve notlar zaman çizelgesine Olay olarak girer.

Ulaşılamadı: Kişiye ulaşılamayan her giden arama (Cevap yok) bir başarısız denemedir; Kişi
yazınca ya da bir arama görüşülünce sayaç sıfırlanır. DENEME_SINIRI'na ulaşan deneme Başvuruyu
Ulaşılamadı olarak kapatır. (Kuraldaki "en az 2 gün, farklı saatlerde" şartı demoda aranmaz.)
"""

from dataclasses import dataclass
from datetime import datetime

from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from .models import Basvuru, Kanal, Olay, Temas

DENEME_SINIRI = 3

Asama = Basvuru.Asama


class GecersizIslem(ValueError):
    pass


def eylem_yapabilir_mi(basvuru, kullanici):
    """Kart eylemleri yalnızca Başvurunun sorumlusuna ve yalnızca açık Başvuruda açıktır."""
    return basvuru.acik_mi and basvuru.sorumlu_id == kullanici.pk


def eylem_kontrolu(basvuru, kullanici):
    if not basvuru.acik_mi:
        raise GecersizIslem("Bu Başvuru kapalı.")
    if basvuru.sorumlu_id is None:
        raise GecersizIslem("Önce işi üstünüze alın.")
    if basvuru.sorumlu_id != kullanici.pk:
        raise GecersizIslem("Bu Başvurunun sorumlusu siz değilsiniz.")


def olay_yaz(basvuru, tur, metin, kullanici):
    return Olay.objects.create(basvuru=basvuru, tur=tur, metin=metin, kullanici=kullanici, zaman=timezone.now())


def asamaya_gec(basvuru, yeni, kullanici, aciklama=""):
    eski = basvuru.get_asama_display()
    basvuru.asama = yeni
    basvuru.kapanis = None if basvuru.acik_mi else timezone.now()
    if not basvuru.acik_mi:
        basvuru.takip_tarihi = None
    basvuru.save(update_fields=["asama", "kapanis", "takip_tarihi"])
    metin = f"{eski} → {basvuru.get_asama_display()}"
    olay_yaz(basvuru, Olay.Tur.ASAMA, f"{metin}: {aciklama}" if aciklama else metin, kullanici)


# --- Atama ve Başvuru ---


def ustume_al(basvuru, kullanici):
    with transaction.atomic():
        guncellenen = Basvuru.objects.filter(pk=basvuru.pk, sorumlu__isnull=True).update(sorumlu=kullanici)
        if not guncellenen:
            raise GecersizIslem("Bu iş artık ortak kuyrukta değil.")
        basvuru.sorumlu = kullanici
        olay_yaz(basvuru, Olay.Tur.ATAMA, f"{kullanici} işi üstüne aldı.", kullanici)


def aile_basvurusu_ac(basvuru, kullanici, hasta_adi):
    """Aynı Kişinin bir yakını için ayrı Başvuru; yeni Temaslar artık buna bağlanır."""
    hasta_adi = hasta_adi.strip()
    if not hasta_adi:
        raise GecersizIslem("Hastanın adını yazın.")
    eylem_kontrolu(basvuru, kullanici)
    with transaction.atomic():
        yeni = Basvuru.objects.create(
            kisi=basvuru.kisi,
            kanal=basvuru.kanal,
            kaynak=basvuru.kaynak,
            hasta_adi=hasta_adi,
            tercih_sube=basvuru.tercih_sube,
            sorumlu=kullanici,
            acilis=timezone.now(),
        )
        olay_yaz(yeni, Olay.Tur.ATAMA, f"{hasta_adi} için ayrı Başvuru açıldı.", kullanici)
    return yeni


def bilgileri_guncelle(basvuru, kullanici, ad, hasta_adi, tercih_sube):
    eylem_kontrolu(basvuru, kullanici)
    kisi = basvuru.kisi
    kisi.ad = ad.strip()
    kisi.save(update_fields=["ad"])
    basvuru.hasta_adi = hasta_adi.strip()
    basvuru.tercih_sube = tercih_sube
    basvuru.save(update_fields=["hasta_adi", "tercih_sube"])


# --- Yazışma ve not ---


def mesaj_gonder(basvuru, kullanici, metin) -> Temas:
    """Giden WhatsApp mesajı. Demoda gerçek kanal yok: mesaj yalnızca kaydedilir."""
    metin = metin.strip()
    if not metin:
        raise GecersizIslem("Mesaj boş.")
    eylem_kontrolu(basvuru, kullanici)
    # Gerçek entegrasyonda mesaj burada WhatsApp BSP'ye gönderilir.
    return Temas.objects.create(
        kisi=basvuru.kisi,
        basvuru=basvuru,
        kanal=Kanal.WHATSAPP,
        yon=Temas.Yon.GIDEN,
        zaman=timezone.now(),
        icerik=metin,
        temsilci=kullanici,
    )


def not_ekle(basvuru, kullanici, metin):
    metin = metin.strip()
    if not metin:
        raise GecersizIslem("Not boş.")
    eylem_kontrolu(basvuru, kullanici)
    return olay_yaz(basvuru, Olay.Tur.NOT, metin, kullanici)


# --- Arama ---


def aktif_arama(kullanici) -> Temas | None:
    """Temsilcinin sonucu henüz kaydedilmemiş en yeni araması (çalan ya da aranan)."""
    return (
        Temas.objects.filter(kanal=Kanal.ARAMA, temsilci=kullanici, arama_sonucu="")
        .select_related("kisi", "basvuru")
        .order_by("-zaman")
        .first()
    )


def arama_baslat(basvuru, kullanici) -> Temas:
    eylem_kontrolu(basvuru, kullanici)
    if aktif_arama(kullanici):
        raise GecersizIslem("Önce süren aramanın sonucunu kaydedin.")
    # Gerçek entegrasyonda arama burada santrale verilir.
    return Temas.objects.create(
        kisi=basvuru.kisi,
        basvuru=basvuru,
        kanal=Kanal.ARAMA,
        yon=Temas.Yon.GIDEN,
        zaman=timezone.now(),
        icerik="Giden arama",
        temsilci=kullanici,
    )


ARAMA_SONUCLARI = {
    Temas.Yon.GELEN: (Temas.AramaSonucu.CEVAPLANDI, Temas.AramaSonucu.KACTI),
    Temas.Yon.GIDEN: (Temas.AramaSonucu.CEVAPLANDI, Temas.AramaSonucu.CEVAPSIZ),
}


def arama_sonuclandir(temas, kullanici, sonuc, notu=""):
    """Aramanın sonucunu ve notunu kaydeder; DENEME_SINIRI'ncı başarısız deneme Başvuruyu kapatır."""
    if temas.kanal != Kanal.ARAMA or temas.temsilci_id != kullanici.pk:
        raise GecersizIslem("Bu arama size ait değil.")
    if temas.arama_sonucu:
        raise GecersizIslem("Bu aramanın sonucu zaten kaydedildi.")
    if sonuc not in ARAMA_SONUCLARI[temas.yon]:
        raise GecersizIslem("Arama sonucunu seçin.")
    with transaction.atomic():
        temas.arama_sonucu = sonuc
        temas.notu = notu.strip()
        temas.save(update_fields=["arama_sonucu", "notu"])
        basvuru = temas.basvuru
        if (
            sonuc == Temas.AramaSonucu.CEVAPSIZ
            and basvuru is not None
            and basvuru.acik_mi
            and basarisiz_deneme_sayisi(basvuru) >= DENEME_SINIRI
        ):
            asamaya_gec(basvuru, Asama.ULASILAMADI, kullanici, f"{DENEME_SINIRI} deneme sonuçsuz.")


def basarisiz_deneme_sayisi(basvuru):
    """Son ulaşmadan (Kişinin herhangi bir gelen Teması ya da görüşülen arama) bu yana Cevap yok sayısı."""
    temaslar = basvuru.temaslar
    son_ulasma = (
        temaslar.filter(Q(yon=Temas.Yon.GELEN) | Q(arama_sonucu=Temas.AramaSonucu.CEVAPLANDI))
        .exclude(arama_sonucu=Temas.AramaSonucu.KACTI)
        .order_by("-zaman")
        .values_list("zaman", flat=True)
        .first()
    )
    denemeler = temaslar.filter(arama_sonucu=Temas.AramaSonucu.CEVAPSIZ)
    if son_ulasma:
        denemeler = denemeler.filter(zaman__gt=son_ulasma)
    return denemeler.count()


# --- Aşama ---


def ulasildi(basvuru, kullanici, takip_tarihi: datetime | None):
    """Ulaşıldı'da bırakılan Başvurunun takip tarihi zorunludur; tarih gelince Görevler'e düşer."""
    eylem_kontrolu(basvuru, kullanici)
    if takip_tarihi is None:
        raise GecersizIslem("Takip tarihi zorunlu.")
    if basvuru.asama not in (Asama.YENI, Asama.ULASILDI):
        raise GecersizIslem(f"{basvuru.get_asama_display()} aşamasındaki Başvuru Ulaşıldı'ya alınamaz.")
    with transaction.atomic():
        basvuru.takip_tarihi = takip_tarihi
        basvuru.save(update_fields=["takip_tarihi"])
        if basvuru.asama == Asama.YENI:
            asamaya_gec(basvuru, Asama.ULASILDI, kullanici)
        olay_yaz(basvuru, Olay.Tur.NOT, f"Takip tarihi: {timezone.localtime(takip_tarihi):%d.%m.%Y %H:%M}", kullanici)


def ilgilenmiyor(basvuru, kullanici, neden=""):
    eylem_kontrolu(basvuru, kullanici)
    with transaction.atomic():
        asamaya_gec(basvuru, Asama.ILGILENMIYOR, kullanici, neden.strip())


# --- Görünüm ---


@dataclass(frozen=True)
class CizelgeOgesi:
    zaman: datetime
    temas: Temas | None = None
    olay: Olay | None = None


def zaman_cizelgesi(basvuru) -> list[CizelgeOgesi]:
    """Başvurunun Temasları ve Olayları, eskiden yeniye."""
    ogeler = [CizelgeOgesi(t.zaman, temas=t) for t in basvuru.temaslar.select_related("temsilci")]
    ogeler += [CizelgeOgesi(o.zaman, olay=o) for o in basvuru.olaylar.select_related("kullanici")]
    return sorted(ogeler, key=lambda o: o.zaman)


def maskeli_telefon(telefon):
    """"+905001234567" → "+90 500 *** ** 67"; tam numara yalnızca "Göster" ile istenir."""
    if not telefon:
        return ""
    if telefon.startswith("+90") and len(telefon) == 13:
        return f"+90 {telefon[3:6]} *** ** {telefon[-2:]}"
    return telefon[:4] + "*" * max(len(telefon) - 6, 0) + telefon[-2:]
