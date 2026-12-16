import os
from io import StringIO
from unittest import mock

from django.core.management import CommandError, call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from hesaplar.models import Kullanici, Temsilci


class DemoHesaplariTests(TestCase):
    def test_bir_yonetici_ve_uc_temsilci_olusturur_ve_tekrar_calistirilabilir(self):
        call_command("demo_hesaplari", sifre="deneme-1", stdout=StringIO())
        call_command("demo_hesaplari", sifre="deneme-2", stdout=StringIO())

        self.assertEqual(Kullanici.objects.filter(rol=Kullanici.Rol.YONETICI).count(), 1)
        self.assertEqual(Temsilci.objects.count(), 3)
        self.assertEqual(Temsilci.objects.musait().count(), 3)
        self.assertTrue(Kullanici.objects.get(username="temsilci1").check_password("deneme-2"))

    def test_sifre_yoksa_hata_verir(self):
        with mock.patch.dict(os.environ, clear=True), self.assertRaises(CommandError):
            call_command("demo_hesaplari", stdout=StringIO())


class RolTests(TestCase):
    def setUp(self):
        call_command("demo_hesaplari", sifre="deneme", stdout=StringIO())

    def test_girissiz_istek_giris_sayfasina_yonlenir(self):
        yanit = self.client.get(reverse("pano"))
        self.assertRedirects(yanit, f"{reverse('giris')}?next={reverse('pano')}")

    def test_giris_sonrasi_rolune_gore_yonlenir(self):
        for kullanici_adi, hedef in [("yonetici", "pano"), ("temsilci1", "gelen_kutusu")]:
            with self.subTest(kullanici_adi=kullanici_adi):
                self.client.post(reverse("giris"), {"username": kullanici_adi, "password": "deneme"})
                self.assertRedirects(self.client.get(reverse("ana_sayfa")), reverse(hedef))
                self.client.post(reverse("cikis"))

    def test_temsilci_panoya_yonetici_gelen_kutusuna_giremez(self):
        self.client.login(username="temsilci1", password="deneme")
        self.assertEqual(self.client.get(reverse("pano")).status_code, 403)
        self.client.login(username="yonetici", password="deneme")
        self.assertEqual(self.client.get(reverse("gelen_kutusu")).status_code, 403)

    @override_settings(MARKA_ADI="Deneme Marka")
    def test_marka_adi_ayardan_gelir(self):
        self.client.login(username="yonetici", password="deneme")
        self.assertContains(self.client.get(reverse("pano")), "Deneme Marka")
