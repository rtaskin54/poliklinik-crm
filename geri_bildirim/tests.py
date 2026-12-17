from django.test import TestCase
from django.urls import reverse

from crm.models import Kisi
from crm.simulator import temas_uret
from hesaplar.models import Kullanici

from .models import GeriBildirim


class GeriBildirimGondermeTests(TestCase):
    def setUp(self):
        self.temsilci = Kullanici.objects.create_user("temsilci1", rol=Kullanici.Rol.TEMSILCI)
        self.client.force_login(self.temsilci)

    def test_her_ekranda_geri_bildirim_dugmesi_var(self):
        for ad in ("gelen_kutusu", "randevular"):
            self.assertContains(self.client.get(reverse(ad)), "Geri bildirim")

    def test_metin_ekran_ve_yazan_hesap_kaydedilir(self):
        yanit = self.client.post(
            reverse("geri_bildirim_gonder"),
            {"metin": "Randevu saatleri daha büyük olsun.", "ekran": "/randevular/?gun=2027-01-07"},
            HTTP_HX_REQUEST="true",
        )
        self.assertContains(yanit, "Kaydedildi")
        g = GeriBildirim.objects.get()
        self.assertEqual(g.metin, "Randevu saatleri daha büyük olsun.")
        self.assertEqual(g.ekran, "/randevular/?gun=2027-01-07")
        self.assertEqual(g.ekran_adi, "Randevular")
        self.assertEqual(g.yazan, self.temsilci)
        self.assertEqual(g.yazan_adi, "temsilci1")
        self.assertEqual(g.yazan_rol, Kullanici.Rol.TEMSILCI)

    def test_bos_metin_kaydedilmez(self):
        yanit = self.client.post(
            reverse("geri_bildirim_gonder"), {"metin": "   ", "ekran": "/"}, HTTP_HX_REQUEST="true"
        )
        self.assertContains(yanit, "Boş geri bildirim")
        self.assertFalse(GeriBildirim.objects.exists())

    def test_dis_adres_ekran_olarak_kaydedilmez_ve_yonlendirilmez(self):
        yanit = self.client.post(reverse("geri_bildirim_gonder"), {"metin": "x", "ekran": "https://kotu.example/"})
        self.assertRedirects(yanit, "/", fetch_redirect_response=False)
        self.assertEqual(GeriBildirim.objects.get().ekran, "?")

    def test_js_olmadan_ayni_ekrana_doner(self):
        yanit = self.client.post(reverse("geri_bildirim_gonder"), {"metin": "x", "ekran": "/randevular/"})
        self.assertRedirects(yanit, "/randevular/", fetch_redirect_response=False)

    def test_giris_yapmadan_gonderilemez(self):
        self.client.logout()
        self.client.post(reverse("geri_bildirim_gonder"), {"metin": "x", "ekran": "/"})
        self.assertFalse(GeriBildirim.objects.exists())


class GeriBildirimListesiTests(TestCase):
    def setUp(self):
        self.yonetici = Kullanici.objects.create_user("yonetici", rol=Kullanici.Rol.YONETICI)
        self.temsilci = Kullanici.objects.create_user("temsilci1", rol=Kullanici.Rol.TEMSILCI)
        GeriBildirim.objects.create(
            metin="=HYPERLINK(\"x\")", ekran="/pano/", ekran_adi="Pano", yazan_adi="yonetici", yazan_rol="yonetici"
        )
        GeriBildirim.objects.create(
            metin="Kart çok kalabalık.", ekran="/basvuru/3/kart/", ekran_adi="Aday kartı",
            yazan=self.temsilci, yazan_adi="temsilci1", yazan_rol="temsilci",
        )

    def test_yonetici_hepsini_listeler(self):
        self.client.force_login(self.yonetici)
        yanit = self.client.get(reverse("geri_bildirimler"))
        self.assertContains(yanit, "Kart çok kalabalık.")
        self.assertContains(yanit, "Aday kartı")
        self.assertContains(yanit, "temsilci1")

    def test_temsilci_listeyi_ve_disa_aktarimi_goremez(self):
        self.client.force_login(self.temsilci)
        self.assertEqual(self.client.get(reverse("geri_bildirimler")).status_code, 403)
        self.assertEqual(self.client.get(reverse("geri_bildirimler_csv")).status_code, 403)

    def test_csv_disa_aktarim(self):
        self.client.force_login(self.yonetici)
        yanit = self.client.get(reverse("geri_bildirimler_csv"))
        self.assertIn("attachment", yanit["Content-Disposition"])
        icerik = yanit.content.decode("utf-8")
        self.assertTrue(icerik.startswith("\ufeffZaman;Yazan hesap"))
        self.assertIn("Kart çok kalabalık.", icerik)
        self.assertIn("Temsilci", icerik)
        # Formül olarak çalışmasın
        self.assertIn("'=HYPERLINK", icerik)


class SifirlamaTests(TestCase):
    def test_demo_verisi_ve_hesaplar_silinse_de_geri_bildirim_kalir(self):
        temsilci = Kullanici.objects.create_user("temsilci1", rol=Kullanici.Rol.TEMSILCI, durum="musait")
        temas_uret("whatsapp")
        GeriBildirim.objects.create(
            metin="Güzel", ekran="/", yazan=temsilci, yazan_adi="temsilci1", yazan_rol="temsilci"
        )
        Kisi.objects.all().delete()
        Kullanici.objects.all().delete()
        g = GeriBildirim.objects.get()
        self.assertIsNone(g.yazan)
        self.assertEqual(g.yazan_adi, "temsilci1")
