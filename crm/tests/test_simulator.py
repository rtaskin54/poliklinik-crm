from django.test import TestCase
from django.urls import reverse

from crm.models import Basvuru, Kanal, Kisi, Temas
from crm.simulator import temas_uret
from hesaplar.models import Kullanici


class TemasUretTests(TestCase):
    def setUp(self):
        self.elif_ = Kullanici.objects.create_user(
            "elif", rol=Kullanici.Rol.TEMSILCI, durum=Kullanici.Durum.MUSAIT
        )

    def test_bos_alanlar_rastgele_dolar_ve_yeni_kisi_basvuru_acilir(self):
        temas = temas_uret(Kanal.WHATSAPP)
        self.assertTrue(temas.kisi.telefon.startswith("+90500"))
        self.assertTrue(temas.kisi.ad)
        self.assertTrue(temas.icerik)
        self.assertEqual(temas.basvuru.sorumlu, self.elif_)

    def test_ayni_numara_ayni_kisi_ve_basvuruda_birlesir(self):
        t1 = temas_uret(Kanal.META_FORMU, telefon="0500 111 22 33", kaynak="Kampanya A")
        t2 = temas_uret(Kanal.WHATSAPP, telefon="+905001112233")
        self.assertEqual(Kisi.objects.count(), 1)
        self.assertEqual(t1.basvuru, t2.basvuru)

    def test_her_uretim_ayri_temas(self):
        temas_uret(Kanal.WHATSAPP, telefon="05001112233", icerik="a")
        temas_uret(Kanal.WHATSAPP, telefon="05001112233", icerik="a")
        self.assertEqual(Temas.objects.count(), 2)

    def test_gelen_aramada_simulatoru_kullanan_temsilci_aramayi_acar(self):
        diger = Kullanici.objects.create_user("murat", rol=Kullanici.Rol.TEMSILCI, durum="cevrimdisi")
        temas = temas_uret(Kanal.ARAMA, temsilci=diger)
        self.assertEqual(temas.temsilci, diger)
        self.assertEqual(temas.basvuru.sorumlu, diger)

    def test_arama_disi_kanalda_temsilci_yok_sayilir(self):
        diger = Kullanici.objects.create_user("murat", rol=Kullanici.Rol.TEMSILCI, durum="cevrimdisi")
        temas = temas_uret(Kanal.WEB_FORMU, temsilci=diger)
        self.assertIsNone(temas.temsilci)
        self.assertEqual(temas.basvuru.sorumlu, self.elif_)


class SimulatorEkraniTests(TestCase):
    def setUp(self):
        self.yonetici = Kullanici.objects.create_user("yonetici", rol=Kullanici.Rol.YONETICI)
        self.client.force_login(self.yonetici)

    def test_her_ekranda_simulator_dugmesi_var(self):
        self.assertContains(self.client.get(reverse("pano")), "Demo: Temas üret")

    def test_yonetici_de_temas_uretebilir_ve_sonuc_gorunur(self):
        yanit = self.client.post(
            reverse("temas_uret"), {"kanal": "web_formu", "ad": "Deneme Kişi"}, HTTP_HX_REQUEST="true"
        )
        self.assertContains(yanit, "Deneme Kişi")
        self.assertContains(yanit, "yeni Başvuru açıldı")
        self.assertContains(yanit, "ortak kuyruğa düştü")
        self.assertEqual(yanit["HX-Trigger"], "temasUretildi")
        self.assertEqual(Basvuru.objects.get().kanal, Kanal.WEB_FORMU)

    def test_gecersiz_telefon_hata_mesaji_doner(self):
        yanit = self.client.post(
            reverse("temas_uret"), {"kanal": "whatsapp", "telefon": "12"}, HTTP_HX_REQUEST="true"
        )
        self.assertContains(yanit, "geçersiz")
        self.assertEqual(Temas.objects.count(), 0)

    def test_htmx_olmadan_geri_doner(self):
        yanit = self.client.post(reverse("temas_uret"), {"kanal": "whatsapp", "sonra": "/pano/"})
        self.assertRedirects(yanit, "/pano/")
        self.assertEqual(Temas.objects.count(), 1)

    def test_dis_adrese_yonlendirmez(self):
        yanit = self.client.post(reverse("temas_uret"), {"kanal": "whatsapp", "sonra": "https://ornek.invalid/"})
        self.assertEqual(yanit["Location"], "/")
