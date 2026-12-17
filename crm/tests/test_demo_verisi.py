from io import StringIO

from django.core.management import call_command
from django.db.models import Count
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from crm.demo_verisi import demo_verisini_kur
from crm.models import Basvuru, Doktor, Kisi, Olay, Randevu, Sube, Temas
from geri_bildirim.models import GeriBildirim
from hesaplar.models import Kullanici

Asama = Basvuru.Asama


class DemoVerisiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.simdi = timezone.now()
        demo_verisini_kur("demo", tohum=7, gun=14, simdi=cls.simdi)

    def test_subeler_doktorlar_ve_demo_hesaplari_kurulur(self):
        self.assertEqual(Sube.objects.count(), 3)
        self.assertTrue(Doktor.objects.exists())
        self.assertEqual(Kullanici.objects.filter(rol=Kullanici.Rol.YONETICI).count(), 1)
        self.assertEqual(Kullanici.objects.filter(rol=Kullanici.Rol.TEMSILCI).count(), 3)
        self.assertTrue(Kullanici.objects.get(username="temsilci1").check_password("demo"))

    def test_telefonlar_sahte_araliktan(self):
        telefonlar = Kisi.objects.values_list("telefon", flat=True)
        self.assertTrue(telefonlar)
        self.assertTrue(all(t.startswith("+90500000") for t in telefonlar))

    def test_gecmis_cesitli_ve_gelecege_tasmaz(self):
        asamalar = set(Basvuru.objects.values_list("asama", flat=True))
        self.assertTrue({Asama.YENI, Asama.ULASILDI, Asama.GELDI, Asama.ILGILENMIYOR} <= asamalar)
        self.assertEqual(set(Temas.objects.values_list("kanal", flat=True)), {"whatsapp", "arama", "meta_formu",
                                                                              "web_formu"})
        self.assertTrue(Randevu.objects.filter(durum=Randevu.Durum.GELDI).exists())
        self.assertTrue(Randevu.objects.filter(durum=Randevu.Durum.GELMEDI).exists())
        self.assertFalse(Temas.objects.filter(zaman__gt=self.simdi).exists())
        self.assertFalse(Olay.objects.filter(zaman__gt=self.simdi).exists())
        self.assertFalse(Randevu.objects.filter(sonuc_zamani__gt=self.simdi).exists())
        self.assertFalse(Randevu.objects.filter(olusturma__gt=self.simdi).exists())

    def test_kayitlar_kurallarla_tutarli(self):
        for b in Basvuru.objects.all():
            self.assertEqual(b.kapanis is None, b.acik_mi, b)
            geldi = b.randevular.filter(durum=Randevu.Durum.GELDI).exists()
            self.assertEqual(b.asama == Asama.GELDI, geldi, b)
            self.assertEqual(b.asama == Asama.RANDEVU_VERILDI,
                             b.randevular.filter(durum=Randevu.Durum.VERILDI).exists(), b)
            if b.asama != Asama.YENI:
                self.assertTrue(b.olaylar.filter(tur=Olay.Tur.ASAMA).exists(), b)
        for r in Randevu.objects.select_related("doktor"):
            self.assertTrue(r.doktor.subeler.filter(pk=r.sube_id).exists())
        cakisan = (Randevu.objects.exclude(durum=Randevu.Durum.IPTAL).values("doktor", "zaman")
                   .annotate(n=Count("pk")).filter(n__gt=1))
        self.assertFalse(cakisan.exists())

    def test_ekranlar_acilir(self):
        for kullanici, adresler in [
            ("temsilci1", [reverse("gelen_kutusu"), reverse("randevular")]),
            ("yonetici", [reverse("pano"), reverse("randevular")]),
        ]:
            self.client.force_login(Kullanici.objects.get(username=kullanici))
            for adres in adresler:
                self.assertEqual(self.client.get(adres).status_code, 200, adres)
        temsilci = Kullanici.objects.get(username="temsilci1")
        self.client.force_login(temsilci)
        basvuru = Basvuru.objects.filter(sorumlu=temsilci).first()
        self.assertEqual(self.client.get(reverse("aday_karti", args=[basvuru.pk])).status_code, 200)


class DemoVerisiKomutuTests(TestCase):
    def test_yeniden_calisinca_eski_veriyi_siler_geri_bildirimlere_dokunmaz(self):
        GeriBildirim.objects.create(metin="Güzel olmuş", ekran="/", yazan_adi="yonetici")
        Kullanici.objects.create_user("eski", password="x")
        call_command("demo_verisi", "--sifre", "demo", "--tohum", "1", "--gun", "3", "--noinput", stdout=StringIO())
        ilk = Basvuru.objects.count()
        call_command("demo_verisi", "--sifre", "demo", "--tohum", "1", "--gun", "3", "--noinput", stdout=StringIO())
        self.assertEqual(Basvuru.objects.count(), ilk)
        self.assertEqual(Sube.objects.count(), 3)
        self.assertFalse(Kullanici.objects.filter(username="eski").exists())
        self.assertEqual(GeriBildirim.objects.count(), 1)
