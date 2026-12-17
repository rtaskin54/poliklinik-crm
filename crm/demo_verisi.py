"""Demo verisi: tüm CRM verisini silip son GUN günün inandırıcı sahte geçmişini kurar.

Pano ilk açılışta dolu görünsün diye Şubeler, doktorlar, demo hesapları ve geçmiş Başvurular
(Temaslar, aşama geçişleri, verilen / gelen / gelmeyen Randevular) üretilir. Her Başvuru,
gerçek akıştaki sırayla zaman içinde "oynatılır"; şimdiden sonraya düşen adım oynatılmaz, böylece
son günlerin Başvuruları doğal olarak açık kalır (yanıt bekleyen, takipte, Randevusu gelecekte).

Gelen Temaslar gerçek akıştaki gibi temas_al()'dan geçer (birleştirme ve Başvuru kuralları
aynı çalışsın diye). Temsilci eylemleri ise geçmiş zamana yazılamadığı (ör. geçmişe Randevu
verilemez) için aday_karti / randevu modüllerinin yazdığı kayıtların aynısını doğrudan yazar.

Tüm adlar, mesajlar ve numaralar uydurmadır; telefonlar 0500 000 xx xx aralığındandır.
Geri bildirimler (ayrı uygulama) silinmez.
"""

import math
import random
from dataclasses import dataclass
from datetime import datetime, time, timedelta

from django.db import transaction
from django.utils import timezone

from hesaplar.demo import demo_hesaplarini_kur
from hesaplar.models import Kullanici

from .models import Basvuru, Doktor, Kanal, Kisi, Olay, Randevu, Sube, Temas
from .randevu import randevu_ozeti
from .simulator import ADLAR, MESAJLAR, SOYADLAR
from .temas_girisi import GelenTemas, temas_al

Asama = Basvuru.Asama
Sonuc = Temas.AramaSonucu
Durum = Randevu.Durum

GUN = 30

SUBELER = ["Merkez", "Kuzey", "Güney"]
# (ad, branş, Şubeler); adlar uydurmadır.
DOKTORLAR = [
    ("Dr. Ayhan Sezer", "Ortopedi", ["Merkez", "Kuzey"]),
    ("Dr. Nilay Ergin", "Ortopedi", ["Güney"]),
    ("Dr. Selim Akgün", "Dahiliye", ["Merkez"]),
    ("Dr. Berna Tunç", "Dahiliye", ["Kuzey", "Güney"]),
    ("Dr. Okan Yalçın", "Çocuk sağlığı", ["Merkez", "Güney"]),
    ("Dr. Pelin Uysal", "Çocuk sağlığı", ["Kuzey"]),
    ("Dr. Cenk Ilgaz", "Göz", ["Merkez", "Kuzey"]),
    ("Dr. Melis Ateş", "KBB", ["Güney"]),
]

# Kampanya → (branş, randevuya dönüşme çarpanı): pano Kampanya tablosunda fark görünsün.
KAMPANYALAR = {
    "Meta · Diz ağrısı": ("Ortopedi", 1.1),
    "Meta · Check-up": ("Dahiliye", 0.8),
    "Google · Ortopedi": ("Ortopedi", 1.25),
    "Meta · Çocuk sağlığı": ("Çocuk sağlığı", 1.0),
    "Google · Göz muayenesi": ("Göz", 0.9),
}
ORGANIK_CARPAN = 1.15

# Temsilci kullanıcı adı → (pay, ilk dönüş medyanı dk, kaçan aramaya dönüş medyanı dk, randevuya dönüşme çarpanı).
# Pano 5 dk hedefini profile göre yaklaşık %95 / %85 / %68 tutturur (ekipte ~%80–88); kaçan aramaya dönüş
# medyanı 15 dk hedefini ayrıca belirler.
TEMSILCI_PROFILI = {
    "temsilci1": (0.38, 1.5, 3.125, 1.15),
    "temsilci2": (0.34, 2.5, 6.25, 1.0),
    "temsilci3": (0.28, 4.0, 11.25, 0.85),
}
KANALLAR = {Kanal.WHATSAPP: 35, Kanal.ARAMA: 30, Kanal.META_FORMU: 25, Kanal.WEB_FORMU: 10}
# Saat → ağırlık. Mesajlar ve formlar az da olsa gece de gelir; insanlar kapalı saatte nadiren arar.
SAAT_AGIRLIKLARI = [1, 0, 0, 0, 0, 0, 1, 2, 4, 7, 9, 9, 8, 8, 8, 8, 8, 8, 7, 7, 6, 5, 3, 2]
ARAMA_SAAT_AGIRLIKLARI = [0, 0, 0, 0, 0, 0, 0, 0, 1, 7, 9, 9, 8, 8, 8, 8, 8, 8, 7, 7, 1, 1, 0, 0]
MESAIDE_KACMA = 0.08  # Mesai içinde gelen aramanın kaçma olasılığı (hat dolu, herkes görüşmede)

MESAI = (time(9, 0), time(20, 0))  # Temsilcilerin çalıştığı saatler; settings.MESAI ile aynı tutulmalı

KARSILAMA = [
    "Merhaba, Örnek Poliklinik'ten yazıyorum. Size nasıl yardımcı olabilirim?",
    "İyi günler, mesajınız için teşekkürler. Hangi bölüm için randevu düşünüyorsunuz?",
    "Merhaba, talebinizi aldık. Uygunsanız sizi kısaca arayabilir miyim?",
]
CEVAPLAR = [
    "Evet, uygunum.",
    "Bu hafta içi olur mu?",
    "Ücret ne kadar acaba?",
    "Öğleden sonra daha iyi olur.",
    "Teşekkürler, düşüneyim.",
    "Hangi şubeniz bana yakın?",
]
GORUSME_NOTLARI = [
    "Bilgi verildi, randevu konuşuldu.",
    "Ücret ve sigorta soruldu, bilgi verildi.",
    "Uygun gün için eşiyle konuşacak.",
    "Şikayetini anlattı, doktor önerildi.",
    "Hafta sonu muayene sordu.",
]
TAKIP_NOTLARI = [
    "Düşünüp dönecek; tekrar aranacak.",
    "Maaş gününden sonra aranmak istiyor.",
    "Eşine danışacak, yarın aranacak.",
]
ILGILENMIYOR_NEDENLERI = [
    "Fiyatı yüksek buldu.",
    "Başka bir kuruma gitmiş.",
    "Yanlışlıkla form doldurmuş.",
    "Şikayeti geçmiş.",
    "Konuma uzak buldu.",
]


@dataclass
class Ozet:
    kisi: int
    basvuru: int
    temas: int
    randevu: int


def demo_verisini_kur(sifre, tohum=None, gun=GUN, simdi=None) -> Ozet:
    """Tüm CRM verisini (Kullanıcılar dahil, geri bildirimler hariç) siler ve demo verisini kurar."""
    with transaction.atomic():
        veriyi_sil()
        demo_hesaplarini_kur(sifre)
        _Uretici(random.Random(tohum), simdi or timezone.now(), gun).kur()
    return Ozet(Kisi.objects.count(), Basvuru.objects.count(), Temas.objects.count(), Randevu.objects.count())


def veriyi_sil():
    # Randevu, Şube ve doktoru PROTECT ile tuttuğu için önce o gider.
    Randevu.objects.all().delete()
    Temas.objects.all().delete()
    Olay.objects.all().delete()
    Basvuru.objects.all().delete()
    Kisi.objects.all().delete()
    Doktor.objects.all().delete()
    Sube.objects.all().delete()
    Kullanici.objects.all().delete()


class _Bitti(Exception):
    """Oynatılan adım şimdiden sonraya düştü: Başvuru o andaki hâliyle kalır."""


class _Uretici:
    def __init__(self, rng, simdi, gun):
        self.rng = rng
        self.simdi = simdi
        self.gun = gun
        self.tz = timezone.get_current_timezone()
        self.telefon_sirasi = 0
        self.dis_kimlik_sirasi = 0
        self.dolu = {}  # doktor pk → dolu Randevu başlangıçları
        self.kisiler = []  # (telefon, ad): geri dönen Kişiler için

    # --- Kurulum ---

    def kur(self):
        self.subeler = [Sube.objects.create(ad=ad, sira=i) for i, ad in enumerate(SUBELER)]
        sube = {s.ad: s for s in self.subeler}
        self.doktorlar = []
        for ad, brans, subeler in DOKTORLAR:
            doktor = Doktor.objects.create(ad=ad, brans=brans)
            doktor.subeler.set([sube[s] for s in subeler])
            doktor.sube_pkleri = {sube[s].pk for s in subeler}
            self.doktorlar.append(doktor)
        temsilciler = {k.username: k for k in Kullanici.objects.filter(rol=Kullanici.Rol.TEMSILCI)}
        self.profiller = [(temsilciler[ad], profil) for ad, profil in TEMSILCI_PROFILI.items()]

        baslangic = timezone.localtime(self.simdi, self.tz).date() - timedelta(days=self.gun - 1)
        for i in range(self.gun):
            gun = baslangic + timedelta(days=i)
            # Hafta sonu daha az başvuru gelir; son günler biraz daha yoğun (kampanya ısınıyor).
            ortalama = (6 if gun.weekday() >= 5 else 11) + 3 * i / self.gun
            for _ in range(self._poisson(ortalama)):
                kanal = self.rng.choices(list(KANALLAR), weights=list(KANALLAR.values()))[0]
                zaman = self._gun_icinde_zaman(gun, kanal)
                if zaman < self.simdi:
                    self._basvuru_oynat(kanal, zaman)
        self._simdiki_isler()

    def _simdiki_isler(self):
        """Toplantıda ŞİMDİ bandı ve gelen kutusu boş görünmesin: son dakikalarda yanıt bekleyen işler."""
        for dk, kanal, ortak in [(3, Kanal.WHATSAPP, False), (7, Kanal.META_FORMU, True),
                                 (12, Kanal.ARAMA, False), (18, Kanal.WHATSAPP, True)]:
            temsilci = None if ortak else self._temsilci_sec()[0]
            temas = self._gelen_yeni(kanal, self.simdi - timedelta(minutes=dk), temsilci)
            if kanal == Kanal.ARAMA:
                self._arama_sonucu(temas, Sonuc.KACTI)

    # --- Bir Başvurunun hikâyesi ---

    def _basvuru_oynat(self, kanal, t0):
        temsilci, (_, medyan, kacan_medyani, temsilci_carpani) = self._temsilci_sec()
        temas = self._gelen_yeni(kanal, t0, temsilci)
        basvuru = temas.basvuru
        if basvuru.acilis != t0:
            return  # Geri dönen Kişinin açık Başvurusuna eklendi: o Başvurunun hikâyesi zaten oynatıldı.
        kaynak_carpani = KAMPANYALAR[basvuru.kaynak][1] if basvuru.kaynak in KAMPANYALAR else ORGANIK_CARPAN
        carpan = temsilci_carpani * kaynak_carpani
        try:
            ulasma = self._ilk_temas(basvuru, temas, temsilci, medyan, kacan_medyani)
            if ulasma is None:
                return
            self._ulasildi(basvuru, temsilci, ulasma)
            self._sonuca_git(basvuru, temsilci, ulasma, carpan)
        except _Bitti:
            pass

    def _ilk_temas(self, basvuru, temas, temsilci, medyan, kacan_medyani):
        """İlk dönüş ve ulaşma denemeleri; Kişiye ulaşılan an ya da (Ulaşılamadı ise) None."""
        t = temas.zaman
        if temas.kanal == Kanal.ARAMA:
            if self.rng.random() >= MESAIDE_KACMA and self._mesaide(t):
                self._arama_sonucu(temas, Sonuc.CEVAPLANDI, temsilci, self.rng.choice(GORUSME_NOTLARI))
                return t + timedelta(minutes=self.rng.randint(2, 6))
            self._arama_sonucu(temas, Sonuc.KACTI)
        elif temas.kanal == Kanal.WHATSAPP:
            t = self._donus(t, medyan)
            self._giden(basvuru, Kanal.WHATSAPP, t, temsilci, self.rng.choice(KARSILAMA))
            if self.rng.random() < 0.75:
                t += timedelta(minutes=self.rng.randint(1, 40))
                self._gelen(basvuru, Kanal.WHATSAPP, t, self.rng.choice(CEVAPLAR))
                t = self._donus(t, medyan)
                self._giden(basvuru, Kanal.WHATSAPP, t, temsilci, "Sizi hemen arıyorum.")
                return self._gorusulen_arama(basvuru, temsilci, t + timedelta(minutes=1))

        # Form, kaçan arama ya da yanıtsız WhatsApp: Temsilci arar; en fazla 3 deneme.
        kacti = temas.kanal == Kanal.ARAMA
        for deneme in range(3):
            if deneme:
                t = self._sonraki_gun_mesai(t)
            else:
                t = self._kacana_donus(t, kacan_medyani) if kacti else self._donus(t, medyan)
            if self.rng.random() < (0.6 if deneme == 0 else 0.35):
                return self._gorusulen_arama(basvuru, temsilci, t)
            self._giden_arama(basvuru, t, temsilci, Sonuc.CEVAPSIZ)
        self._asama(basvuru, Asama.ULASILAMADI, t, temsilci, "3 deneme sonuçsuz.")
        return None

    def _ulasildi(self, basvuru, temsilci, t):
        kampanya = KAMPANYALAR.get(basvuru.kaynak)
        if kampanya and kampanya[0] == "Çocuk sağlığı" and self.rng.random() < 0.8:
            basvuru.hasta_adi = f"{self.rng.choice(ADLAR)} {basvuru.kisi.ad.split()[-1]}"
        basvuru.tercih_sube = self.rng.choices(self.subeler, weights=[45, 30, 25])[0]
        basvuru.save(update_fields=["hasta_adi", "tercih_sube"])
        self._asama(basvuru, Asama.ULASILDI, t, temsilci)

    def _sonuca_git(self, basvuru, temsilci, t, carpan):
        """Ulaşılan Başvuru: Randevu, takip ya da İlgilenmiyor; Randevu sonucuna göre devam."""
        p_randevu = min(0.8, 0.38 * carpan)
        for tur in range(3):
            secim = self.rng.random()
            if secim < p_randevu:
                randevu = self._randevu_ver(basvuru, temsilci, t + timedelta(minutes=self.rng.randint(1, 8)))
                if randevu is None:
                    return
                t = self._randevu_sonuclandir(basvuru, randevu, temsilci)
                if basvuru.asama == Asama.GELDI:
                    return
                # Gelmedi / iptal: ertesi gün yeniden aranır.
                t = self._sonraki_gun_mesai(t)
                self._gorusulen_arama(basvuru, temsilci, t, "Yeniden randevu için arandı.")
                p_randevu *= 0.7
            elif secim < p_randevu + 0.28:
                t += timedelta(minutes=self.rng.randint(1, 5))
                self._asama(basvuru, Asama.ILGILENMIYOR, t, temsilci, self.rng.choice(ILGILENMIYOR_NEDENLERI))
                return
            else:
                takip = self._sonraki_gun_mesai(t + timedelta(days=self.rng.randint(0, 2)))
                basvuru.takip_tarihi = takip
                basvuru.save(update_fields=["takip_tarihi"])
                self._olay(basvuru, Olay.Tur.NOT, self.rng.choice(TAKIP_NOTLARI), temsilci, t)
                self._zaman_kontrol(takip)
                basvuru.takip_tarihi = None
                basvuru.save(update_fields=["takip_tarihi"])
                t = self._gorusulen_arama(basvuru, temsilci, takip, "Takip araması.")
        self._asama(basvuru, Asama.ILGILENMIYOR, t + timedelta(minutes=3), temsilci, "Karar veremedi, kapatıldı.")

    # --- Randevu ---

    def _randevu_ver(self, basvuru, temsilci, t):
        self._zaman_kontrol(t)
        brans = KAMPANYALAR.get(basvuru.kaynak, (None,))[0]
        sube = basvuru.tercih_sube
        doktorlar = [d for d in self.doktorlar if sube.pk in d.sube_pkleri and (brans is None or d.brans == brans)]
        if not doktorlar:  # tercih edilen Şubede o branş yok: branşın olduğu bir Şubeye verilir
            doktorlar = [d for d in self.doktorlar if d.brans == brans]
            sube = next(s for s in self.subeler if s.pk in doktorlar[0].sube_pkleri)
            doktorlar = [d for d in doktorlar if sube.pk in d.sube_pkleri]
        for _ in range(40):
            doktor = self.rng.choice(doktorlar)
            gun = timezone.localtime(t, self.tz).date() + timedelta(days=self.rng.choices(range(8), [2, 5, 5, 4, 3, 2, 2, 1])[0])
            if gun.weekday() == 6:
                continue
            zaman = datetime.combine(gun, time(9, 0), tzinfo=self.tz) + timedelta(minutes=30 * self.rng.randint(0, 17))
            if zaman < t + timedelta(hours=2) or zaman in self.dolu.setdefault(doktor.pk, set()):
                continue
            self.dolu[doktor.pk].add(zaman)
            randevu = Randevu.objects.create(basvuru=basvuru, sube=sube, doktor=doktor, zaman=zaman, veren=temsilci)
            Randevu.objects.filter(pk=randevu.pk).update(olusturma=t)
            randevu.verilis = t
            self._asama(basvuru, Asama.RANDEVU_VERILDI, t, temsilci, randevu_ozeti(randevu))
            if basvuru.kanal == Kanal.WHATSAPP:
                self._giden(basvuru, Kanal.WHATSAPP, t + timedelta(minutes=1), temsilci,
                            f"Randevunuz oluşturuldu: {randevu_ozeti(randevu)}. Görüşmek üzere!")
            return randevu
        return None  # Uygun saat bulunamadı: Başvuru Ulaşıldı'da kalır.

    def _randevu_sonuclandir(self, basvuru, randevu, temsilci):
        durum = self.rng.choices([Durum.GELDI, Durum.GELMEDI, Durum.IPTAL], weights=[70, 20, 10])[0]
        if durum == Durum.IPTAL:
            t = randevu.zaman - timedelta(hours=self.rng.randint(3, 30))
            t = max(t, randevu.verilis + timedelta(minutes=self.rng.randint(10, 120)))
        else:
            t = randevu.zaman + timedelta(minutes=self.rng.randint(10, 90))
        self._zaman_kontrol(t)
        Randevu.objects.filter(pk=randevu.pk).update(durum=durum, sonuc_zamani=t)
        randevu.durum = durum
        ozet = randevu_ozeti(randevu)
        if durum == Durum.GELDI:
            self._asama(basvuru, Asama.GELDI, t, temsilci, f"Randevuya geldi: {ozet}")
            return t
        if durum == Durum.IPTAL:
            self.dolu[randevu.doktor_id].discard(randevu.zaman)
        neden = "Randevuya gelmedi" if durum == Durum.GELMEDI else "Randevu iptal"
        self._asama(basvuru, Asama.ULASILDI, t, temsilci, f"{neden}: {ozet}")
        basvuru.takip_tarihi = t
        basvuru.save(update_fields=["takip_tarihi"])
        self._olay(basvuru, Olay.Tur.NOT, "Görev: yeniden Randevu verin.", temsilci, t)
        self._zaman_kontrol(self._sonraki_gun_mesai(t))
        basvuru.takip_tarihi = None
        basvuru.save(update_fields=["takip_tarihi"])
        return t

    # --- Temas ve kayıt yazıcıları ---

    def _gelen_yeni(self, kanal, t, temsilci):
        """Yeni bir Başvuru açtıran ilk gelen Temas; ara sıra eski bir Kişi yeni kampanyayla döner."""
        kaynak = ""
        if kanal in (Kanal.META_FORMU,) or (kanal == Kanal.WEB_FORMU and self.rng.random() < 0.6) or (
            kanal == Kanal.WHATSAPP and self.rng.random() < 0.4
        ):
            kaynak = self.rng.choice(list(KAMPANYALAR))
        if kaynak and self.kisiler and self.rng.random() < 0.06:
            telefon, ad = self.rng.choice(self.kisiler)
        else:
            telefon, ad = self._yeni_kisi()
        temas = self._temas_al(kanal, telefon, ad, t, self.rng.choice(MESAJLAR[kanal]), kaynak,
                               temsilci if kanal == Kanal.ARAMA else None)
        basvuru = temas.basvuru
        if basvuru.acilis == t and basvuru.sorumlu_id != getattr(temsilci, "pk", None):
            # Round-robin yerine Temsilci profiline göre dağıt (Temsilci tablosu inandırıcı olsun).
            basvuru.sorumlu = temsilci
            basvuru.save(update_fields=["sorumlu"])
        if basvuru.kisi.olusturma > t:
            Kisi.objects.filter(pk=basvuru.kisi_id).update(olusturma=t)
        return temas

    def _gelen(self, basvuru, kanal, t, icerik):
        self._zaman_kontrol(t)
        kisi = basvuru.kisi
        return self._temas_al(kanal, kisi.telefon, kisi.ad, t, icerik, "", None)

    def _temas_al(self, kanal, telefon, ad, t, icerik, kaynak, temsilci):
        self.dis_kimlik_sirasi += 1
        return temas_al(GelenTemas(kanal=kanal, telefon=telefon, ad=ad, zaman=t, icerik=icerik, kaynak=kaynak,
                                   temsilci=temsilci, dis_kimlik=f"demo-{self.dis_kimlik_sirasi}"))

    def _giden(self, basvuru, kanal, t, temsilci, icerik, arama_sonucu="", notu=""):
        self._zaman_kontrol(t)
        return Temas.objects.create(kisi=basvuru.kisi, basvuru=basvuru, kanal=kanal, yon=Temas.Yon.GIDEN,
                                    zaman=t, icerik=icerik, temsilci=temsilci, arama_sonucu=arama_sonucu,
                                    notu=notu)

    def _giden_arama(self, basvuru, t, temsilci, sonuc, notu=""):
        return self._giden(basvuru, Kanal.ARAMA, t, temsilci, "Giden arama", sonuc, notu)

    def _gorusulen_arama(self, basvuru, temsilci, t, notu=None):
        self._giden_arama(basvuru, t, temsilci, Sonuc.CEVAPLANDI, notu or self.rng.choice(GORUSME_NOTLARI))
        return t + timedelta(minutes=self.rng.randint(2, 7))

    def _arama_sonucu(self, temas, sonuc, temsilci=None, notu=""):
        Temas.objects.filter(pk=temas.pk).update(arama_sonucu=sonuc, temsilci=temsilci, notu=notu)

    def _asama(self, basvuru, yeni, t, kullanici, aciklama=""):
        """aday_karti.asamaya_gec'in geçmiş zamana yazan eşi."""
        self._zaman_kontrol(t)
        eski = basvuru.get_asama_display()
        basvuru.asama = yeni
        basvuru.kapanis = None if basvuru.acik_mi else t
        if not basvuru.acik_mi:
            basvuru.takip_tarihi = None
        basvuru.save(update_fields=["asama", "kapanis", "takip_tarihi"])
        metin = f"{eski} → {basvuru.get_asama_display()}"
        self._olay(basvuru, Olay.Tur.ASAMA, f"{metin}: {aciklama}" if aciklama else metin, kullanici, t)

    def _olay(self, basvuru, tur, metin, kullanici, t):
        Olay.objects.create(basvuru=basvuru, tur=tur, metin=metin, kullanici=kullanici, zaman=t)

    # --- Zaman ve rastgelelik ---

    def _zaman_kontrol(self, t):
        if t >= self.simdi:
            raise _Bitti

    def _temsilci_sec(self):
        temsilci, profil = self.rng.choices(self.profiller, weights=[p[0] for _, p in self.profiller])[0]
        return temsilci, profil

    def _yeni_kisi(self):
        self.telefon_sirasi += 1
        n = self.telefon_sirasi
        telefon = f"0500 000 {n // 100 % 100:02d} {n % 100:02d}"
        ad = f"{self.rng.choice(ADLAR)} {self.rng.choice(SOYADLAR)}"
        self.kisiler.append((telefon, ad))
        return telefon, ad

    def _mesaide(self, t):
        yerel = timezone.localtime(t, self.tz)
        return MESAI[0] <= yerel.time() < MESAI[1]

    def _mesai_basi(self, t):
        """t mesai içindeyse t; değilse bir sonraki mesai başlangıcı (gece birikenler açılışta sırayla ele alınır)."""
        yerel = timezone.localtime(t, self.tz)
        if self._mesaide(t):
            return t
        gun = yerel.date() + timedelta(days=1 if yerel.time() >= MESAI[1] else 0)
        return datetime.combine(gun, MESAI[0], tzinfo=self.tz) + timedelta(minutes=self.rng.randint(0, 3))

    def _donus(self, t, medyan):
        """Temsilcinin dönüş anı: mesai içinde medyanı çevresinde, kısa bir kuyrukla."""
        dakika = min(240.0, self.rng.lognormvariate(math.log(medyan), 0.6))
        return self._mesai_basi(t) + timedelta(minutes=dakika)

    def _kacana_donus(self, t, medyan):
        """Kaçan aramaya dönüş: öncelikli iş; gece kaçanlara sabah mesai açılır açılmaz dönülür.

        Pano 15 dk hedefini Temsilci profiline göre yaklaşık %100 / %96 / %72 tutturur."""
        yerel = timezone.localtime(t, self.tz)
        if not self._mesaide(t):
            gun = yerel.date() + timedelta(days=1 if yerel.time() >= MESAI[1] else 0)
            t = datetime.combine(gun, MESAI[0], tzinfo=self.tz)
        return t + timedelta(minutes=min(240.0, self.rng.lognormvariate(math.log(medyan), 0.5)))

    def _sonraki_gun_mesai(self, t):
        gun = timezone.localtime(t, self.tz).date() + timedelta(days=1)
        return datetime.combine(gun, MESAI[0], tzinfo=self.tz) + timedelta(minutes=self.rng.randint(0, 9 * 60))

    def _gun_icinde_zaman(self, gun, kanal):
        agirliklar = ARAMA_SAAT_AGIRLIKLARI if kanal == Kanal.ARAMA else SAAT_AGIRLIKLARI
        saat = self.rng.choices(range(24), weights=agirliklar)[0]
        return datetime.combine(gun, time(saat, self.rng.randint(0, 59)), tzinfo=self.tz)

    def _poisson(self, ortalama):
        esik, k, p = math.exp(-ortalama), 0, 1.0
        while True:
            p *= self.rng.random()
            if p < esik:
                return k
            k += 1
