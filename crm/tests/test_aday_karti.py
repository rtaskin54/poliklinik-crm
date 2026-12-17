from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from crm import aday_karti as ak
from crm import gelen_kutusu as gk
from crm.models import Basvuru, Kanal, Olay, Temas
from crm.temas_girisi import GelenTemas, temas_al
from hesaplar.models import Kullanici


def temsilci(ad, durum=Kullanici.Durum.MUSAIT):
    return Kullanici.objects.create_user(ad, password="x", rol=Kullanici.Rol.TEMSILCI, durum=durum)


def gelen(telefon="05000000001", kanal=Kanal.WHATSAPP, dk_once=0, **kw):
    return temas_al(GelenTemas(kanal, telefon, zaman=timezone.now() - timedelta(minutes=dk_once), **kw))


def benim_isim(kullanici):
    return gk.isler(kullanici, gk.BENIM).get()


class YazismaTests(TestCase):
    def setUp(self):
        self.elif_ = temsilci("elif")
        self.basvuru = gelen(dk_once=2).basvuru

    def test_giden_mesaj_kaydedilir_ve_donus_hedefini_kapatir(self):
        t = ak.mesaj_gonder(self.basvuru, self.elif_, "  Merhaba, nasıl yardımcı olabilirim?  ")
        self.assertEqual((t.kanal, t.yon, t.icerik, t.temsilci), (Kanal.WHATSAPP, Temas.Yon.GIDEN,
                         "Merhaba, nasıl yardımcı olabilirim?", self.elif_))
        self.assertIsNone(gk.donus_hedefi(benim_isim(self.elif_)))

    def test_bos_mesaj_gonderilmez(self):
        with self.assertRaises(ak.GecersizIslem):
            ak.mesaj_gonder(self.basvuru, self.elif_, "   ")

    def test_not_zaman_cizelgesine_temaslarla_birlikte_girer(self):
        ak.not_ekle(self.basvuru, self.elif_, "Öğleden sonra aranmak istiyor.")
        cizelge = ak.zaman_cizelgesi(self.basvuru)
        self.assertIsNotNone(cizelge[0].temas)
        self.assertEqual(cizelge[1].olay.metin, "Öğleden sonra aranmak istiyor.")


class YetkiTests(TestCase):
    def setUp(self):
        self.elif_ = temsilci("elif")
        self.murat = temsilci("murat", durum=Kullanici.Durum.CEVRIMDISI)

    def test_baskasinin_basvurusunda_eylem_yapilamaz(self):
        b = gelen().basvuru
        with self.assertRaises(ak.GecersizIslem):
            ak.mesaj_gonder(b, self.murat, "selam")

    def test_ortak_kuyruktaki_is_once_ustune_alinir(self):
        Kullanici.objects.filter(pk=self.elif_.pk).update(durum=Kullanici.Durum.CEVRIMDISI)
        b = gelen().basvuru
        self.assertIsNone(b.sorumlu)
        with self.assertRaises(ak.GecersizIslem):
            ak.mesaj_gonder(b, self.murat, "selam")

        ak.ustume_al(b, self.murat)
        b.refresh_from_db()
        self.assertEqual(b.sorumlu, self.murat)
        self.assertTrue(b.olaylar.filter(tur=Olay.Tur.ATAMA).exists())
        with self.assertRaises(ak.GecersizIslem):
            ak.ustume_al(b, self.elif_)

    def test_kapali_basvuruda_eylem_yapilamaz(self):
        b = gelen().basvuru
        ak.ilgilenmiyor(b, self.elif_)
        with self.assertRaises(ak.GecersizIslem):
            ak.not_ekle(b, self.elif_, "not")


class AramaTests(TestCase):
    def setUp(self):
        self.elif_ = temsilci("elif")

    def gelen_arama(self, dk_once=0):
        return gelen(kanal=Kanal.ARAMA, temsilci=self.elif_, dk_once=dk_once)

    def test_gelen_arama_sonuclanana_kadar_aktif(self):
        t = self.gelen_arama()
        self.assertEqual(ak.aktif_arama(self.elif_), t)
        ak.arama_sonuclandir(t, self.elif_, Temas.AramaSonucu.CEVAPLANDI, "Fiyat sordu.")
        self.assertIsNone(ak.aktif_arama(self.elif_))
        t.refresh_from_db()
        self.assertEqual(t.notu, "Fiyat sordu.")

    def test_kacan_arama_on_bes_dakika_geri_donus_hedefiyle_gelen_kutusuna_duser(self):
        t = self.gelen_arama(dk_once=1)
        ak.arama_sonuclandir(t, self.elif_, Temas.AramaSonucu.KACTI)
        self.assertEqual(gk.donus_hedefi(benim_isim(self.elif_)), t.zaman + gk.KACAN_ARAMA_HEDEFI)

    def test_kacan_aramadan_once_bekleyen_mesajin_bes_dakikalik_hedefi_once_gelir(self):
        mesaj = gelen(dk_once=3)
        t = self.gelen_arama(dk_once=1)
        ak.arama_sonuclandir(t, self.elif_, Temas.AramaSonucu.KACTI)
        self.assertEqual(gk.donus_hedefi(benim_isim(self.elif_)), mesaj.zaman + gk.ILK_DONUS_HEDEFI)

    def test_gorusulen_gelen_arama_bekleyenleri_sifirlar(self):
        gelen(dk_once=3)
        t = self.gelen_arama(dk_once=1)
        ak.arama_sonuclandir(t, self.elif_, Temas.AramaSonucu.CEVAPLANDI)
        self.assertIsNone(gk.donus_hedefi(benim_isim(self.elif_)))

    def test_gelen_aramaya_cevap_yok_secilemez(self):
        with self.assertRaises(ak.GecersizIslem):
            ak.arama_sonuclandir(self.gelen_arama(), self.elif_, Temas.AramaSonucu.CEVAPSIZ)

    def test_sonuc_iki_kez_kaydedilemez(self):
        t = self.gelen_arama()
        ak.arama_sonuclandir(t, self.elif_, Temas.AramaSonucu.KACTI)
        with self.assertRaises(ak.GecersizIslem):
            ak.arama_sonuclandir(t, self.elif_, Temas.AramaSonucu.CEVAPLANDI)

    def test_suren_arama_varken_yeni_arama_baslatilamaz(self):
        b = gelen().basvuru
        ak.arama_baslat(b, self.elif_)
        with self.assertRaises(ak.GecersizIslem):
            ak.arama_baslat(b, self.elif_)


class UlasilamadiTests(TestCase):
    def setUp(self):
        self.elif_ = temsilci("elif")
        self.basvuru = gelen(kanal=Kanal.META_FORMU, dk_once=60).basvuru

    def cevapsiz_ara(self):
        t = ak.arama_baslat(self.basvuru, self.elif_)
        ak.arama_sonuclandir(t, self.elif_, Temas.AramaSonucu.CEVAPSIZ)
        self.basvuru.refresh_from_db()

    def test_uc_basarisiz_denemede_ulasilamadi_olarak_kapanir(self):
        self.cevapsiz_ara()
        self.cevapsiz_ara()
        self.assertEqual(ak.basarisiz_deneme_sayisi(self.basvuru), 2)
        self.assertEqual(self.basvuru.asama, Basvuru.Asama.YENI)

        self.cevapsiz_ara()
        self.assertEqual(self.basvuru.asama, Basvuru.Asama.ULASILAMADI)
        self.assertIsNotNone(self.basvuru.kapanis)
        self.assertTrue(self.basvuru.olaylar.filter(tur=Olay.Tur.ASAMA).exists())

    def test_kisi_yazinca_deneme_sayaci_sifirlanir(self):
        self.cevapsiz_ara()
        self.cevapsiz_ara()
        gelen(icerik="Müsait değildim, yazabilirsiniz.")
        self.assertEqual(ak.basarisiz_deneme_sayisi(self.basvuru), 0)
        self.cevapsiz_ara()
        self.assertEqual(self.basvuru.asama, Basvuru.Asama.YENI)

    def test_kacan_gelen_arama_sayaci_sifirlamaz(self):
        self.cevapsiz_ara()
        self.cevapsiz_ara()
        t = gelen(kanal=Kanal.ARAMA, temsilci=self.elif_)
        ak.arama_sonuclandir(t, self.elif_, Temas.AramaSonucu.KACTI)
        self.assertEqual(ak.basarisiz_deneme_sayisi(self.basvuru), 2)


class AsamaTests(TestCase):
    def setUp(self):
        self.elif_ = temsilci("elif")
        self.basvuru = gelen().basvuru

    def test_ulasildi_takip_tarihi_ister(self):
        with self.assertRaises(ak.GecersizIslem):
            ak.ulasildi(self.basvuru, self.elif_, None)
        self.assertEqual(self.basvuru.asama, Basvuru.Asama.YENI)

    def test_ulasildi_takip_tarihiyle_gorevlere_duser(self):
        yarin = timezone.now() + timedelta(days=1)
        ak.ulasildi(self.basvuru, self.elif_, yarin)
        self.basvuru.refresh_from_db()
        self.assertEqual((self.basvuru.asama, self.basvuru.takip_tarihi), (Basvuru.Asama.ULASILDI, yarin))
        self.assertEqual([b.pk for b in gk.isler(self.elif_, gk.GOREVLER)], [self.basvuru.pk])

    def test_ilgilenmiyor_basvuruyu_kapatir(self):
        ak.ilgilenmiyor(self.basvuru, self.elif_, "Başka yere gitti.")
        self.basvuru.refresh_from_db()
        self.assertEqual(self.basvuru.asama, Basvuru.Asama.ILGILENMIYOR)
        self.assertIsNotNone(self.basvuru.kapanis)
        self.assertIn("Başka yere gitti.", self.basvuru.olaylar.get().metin)

    def test_aile_basvurusu_ayni_kisiye_acilir_ve_yeni_temaslar_ona_baglanir(self):
        yeni = ak.aile_basvurusu_ac(self.basvuru, self.elif_, "Deneme Çocuk")
        self.assertEqual((yeni.kisi, yeni.sorumlu, yeni.hasta_adi), (self.basvuru.kisi, self.elif_, "Deneme Çocuk"))
        self.assertEqual(gelen().basvuru, yeni)


class KartEkraniTests(TestCase):
    def setUp(self):
        self.elif_ = temsilci("elif")
        self.client.force_login(self.elif_)

    def test_kartta_numara_maskeli_goster_ile_acilir(self):
        b = gelen("05001234567", ad="Deneme Kişi").basvuru
        # Tam sayfadaki simülatör son numaraları bilerek önerir; kartın kendisine bakılır.
        yanit = self.client.get(reverse("aday_karti", args=[b.pk]))
        self.assertContains(yanit, "+90 500 *** ** 67")
        self.assertNotContains(yanit, "+905001234567")
        self.assertContains(self.client.get(reverse("telefon_goster", args=[b.pk])), "+905001234567")

    def test_mesaj_gonderince_kart_yazismayla_doner(self):
        b = gelen().basvuru
        yanit = self.client.post(
            reverse("kart_eylemi", args=[b.pk, "mesaj"]), {"metin": "Yarın 10:00 uygun mu?"}, HTTP_HX_REQUEST="true"
        )
        self.assertContains(yanit, "Yarın 10:00 uygun mu?")
        self.assertEqual(yanit["HX-Trigger"], "kartGuncellendi")

    def test_kural_hatasi_kartta_gosterilir(self):
        b = gelen().basvuru
        yanit = self.client.post(reverse("kart_eylemi", args=[b.pk, "ulasildi"]), {}, HTTP_HX_REQUEST="true")
        self.assertContains(yanit, "Takip tarihi zorunlu.")

    def test_ulasildi_formu_takip_tarihini_kaydeder(self):
        b = gelen().basvuru
        self.client.post(reverse("kart_eylemi", args=[b.pk, "ulasildi"]), {"takip_tarihi": "2027-01-08T10:30"})
        b.refresh_from_db()
        self.assertEqual(b.asama, Basvuru.Asama.ULASILDI)
        self.assertEqual(timezone.localtime(b.takip_tarihi).strftime("%d.%m.%Y %H:%M"), "08.01.2027 10:30")

    def test_simule_gelen_arama_cubukta_acilir_kacti_secilince_kapanir(self):
        self.client.post(reverse("temas_uret"), {"kanal": "arama", "ad": "Deneme Arayan"}, HTTP_HX_REQUEST="true")
        cubuk = self.client.get(reverse("arama_cubugu"))
        self.assertContains(cubuk, "Gelen arama · çalıyor: Deneme Arayan")

        temas = Temas.objects.get(kanal=Kanal.ARAMA)
        yanit = self.client.post(
            reverse("arama_sonucu", args=[temas.pk]), {"sonuc": "kacti", "notu": "Toplantıdaydım"}, HTTP_HX_REQUEST="true"
        )
        self.assertNotContains(yanit, "çalıyor")
        self.assertEqual(yanit["HX-Trigger"], "aramaSonuclandi")
        temas.refresh_from_db()
        self.assertEqual((temas.arama_sonucu, temas.notu), ("kacti", "Toplantıdaydım"))

    def test_baskasinin_aramasi_sonuclandirilamaz(self):
        murat = temsilci("murat")
        t = gelen(kanal=Kanal.ARAMA, temsilci=murat)
        yanit = self.client.post(reverse("arama_sonucu", args=[t.pk]), {"sonuc": "kacti"})
        self.assertEqual(yanit.status_code, 404)

    def test_aile_basvurusu_yeni_karta_yonlendirir(self):
        b = gelen().basvuru
        yanit = self.client.post(
            reverse("kart_eylemi", args=[b.pk, "aile-basvurusu"]), {"hasta_adi": "Deneme Çocuk"}, HTTP_HX_REQUEST="true"
        )
        yeni = Basvuru.objects.exclude(pk=b.pk).get()
        self.assertEqual(yanit["HX-Redirect"], f"{reverse('gelen_kutusu')}?basvuru={yeni.pk}")
