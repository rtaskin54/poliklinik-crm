from datetime import date, timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from crm import gelen_kutusu as gk
from crm import randevu as rd
from crm.aday_karti import GecersizIslem
from crm.models import Basvuru, Doktor, Olay, Randevu, Sube
from crm.tests.test_aday_karti import gelen, temsilci
from hesaplar.models import Kullanici

Asama = Basvuru.Asama
Durum = Randevu.Durum


def yarin(saat=10, dakika=0):
    return (timezone.localtime() + timedelta(days=1)).replace(hour=saat, minute=dakika, second=0, microsecond=0)


class RandevuTestu(TestCase):
    def setUp(self):
        self.elif_ = temsilci("elif")
        self.sube = Sube.objects.create(ad="Merkez")
        self.diger_sube = Sube.objects.create(ad="Yeni Şube")
        self.doktor = Doktor.objects.create(ad="Dr. Örnek", brans="Dahiliye")
        self.doktor.subeler.add(self.sube)
        self.basvuru = gelen().basvuru  # müsait tek Temsilci: elif'e atanır

    def ver(self, basvuru=None, zaman=None, doktor=None, sube=None, sure=rd.VARSAYILAN_SURE):
        return rd.randevu_ver(
            basvuru or self.basvuru, self.elif_, sube or self.sube, doktor or self.doktor, zaman or yarin(), sure
        )


class RandevuVermeTests(RandevuTestu):
    def test_randevu_verilince_basvuru_randevu_verildiye_gecer(self):
        self.basvuru.takip_tarihi = timezone.now()
        self.basvuru.save()
        r = self.ver()
        self.basvuru.refresh_from_db()
        self.assertEqual(self.basvuru.asama, Asama.RANDEVU_VERILDI)
        self.assertIsNone(self.basvuru.takip_tarihi)
        self.assertEqual((r.durum, r.veren), (Durum.VERILDI, self.elif_))
        olay = self.basvuru.olaylar.get(tur=Olay.Tur.ASAMA)
        self.assertIn("Yeni → Randevu verildi", olay.metin)
        self.assertIn("Dr. Örnek", olay.metin)

    def test_bekleyen_randevu_varken_ikincisi_verilemez(self):
        self.ver()
        with self.assertRaisesMessage(GecersizIslem, "bekleyen"):
            self.ver(zaman=yarin(14))

    def test_doktorun_calismadigi_subeye_verilemez(self):
        with self.assertRaisesMessage(GecersizIslem, "çalışmıyor"):
            self.ver(sube=self.diger_sube)

    def test_gecmis_saate_verilemez(self):
        with self.assertRaises(GecersizIslem):
            self.ver(zaman=timezone.now() - timedelta(hours=1))

    def test_ayni_doktora_cakisan_saate_verilemez(self):
        self.ver(zaman=yarin(10, 0))  # 10:00-10:30
        ikinci = gelen("05000000002").basvuru
        with self.assertRaisesMessage(GecersizIslem, "dolu"):
            self.ver(basvuru=ikinci, zaman=yarin(10, 15))
        r = self.ver(basvuru=ikinci, zaman=yarin(10, 30))  # bitişik saat serbest
        self.assertEqual(r.basvuru, ikinci)

    def test_onceki_saatteki_uzun_randevu_da_cakisir(self):
        self.ver(zaman=yarin(9, 30), sure=timedelta(minutes=60))  # 09:30-10:30
        with self.assertRaises(GecersizIslem):
            self.ver(basvuru=gelen("05000000002").basvuru, zaman=yarin(10, 0))

    def test_iptal_edilen_randevunun_saati_bosalir(self):
        r = self.ver()
        rd.randevu_sonuclandir(r, self.elif_, Durum.IPTAL)
        self.ver(basvuru=gelen("05000000002").basvuru)

    def test_baska_doktor_ayni_saatte_randevu_verebilir(self):
        self.ver()
        diger = Doktor.objects.create(ad="Dr. Başka")
        diger.subeler.add(self.sube)
        self.ver(basvuru=gelen("05000000002").basvuru, doktor=diger)

    def test_sorumlu_olmayan_randevu_veremez(self):
        murat = temsilci("murat", durum=Kullanici.Durum.CEVRIMDISI)
        with self.assertRaises(GecersizIslem):
            rd.randevu_ver(self.basvuru, murat, self.sube, self.doktor, yarin())


class RandevuSonucuTests(RandevuTestu):
    def setUp(self):
        super().setUp()
        self.randevu = self.ver()

    def test_geldi_basvuruyu_kapatir_ve_kisi_hasta_olur(self):
        self.assertFalse(self.basvuru.kisi.hasta_mi)
        rd.randevu_sonuclandir(self.randevu, self.elif_, Durum.GELDI)
        self.basvuru.refresh_from_db()
        self.assertEqual(self.basvuru.asama, Asama.GELDI)
        self.assertIsNotNone(self.basvuru.kapanis)
        self.assertTrue(self.basvuru.kisi.hasta_mi)
        self.randevu.refresh_from_db()
        self.assertEqual(self.randevu.durum, Durum.GELDI)
        self.assertIsNotNone(self.randevu.sonuc_zamani)

    def test_gelmedi_ulasildiya_dondurur_ve_gorevlere_duser(self):
        rd.randevu_sonuclandir(self.randevu, self.elif_, Durum.GELMEDI)
        self.basvuru.refresh_from_db()
        self.assertEqual(self.basvuru.asama, Asama.ULASILDI)
        self.assertIsNone(self.basvuru.kapanis)
        self.assertIn(self.basvuru, gk.isler(self.elif_, gk.GOREVLER))
        self.assertTrue(self.basvuru.olaylar.filter(metin__contains="yeniden Randevu").exists())

    def test_iptal_ulasildiya_dondurur_ve_yeniden_randevu_verilebilir(self):
        rd.randevu_sonuclandir(self.randevu, self.elif_, Durum.IPTAL)
        self.basvuru.refresh_from_db()
        self.assertEqual(self.basvuru.asama, Asama.ULASILDI)
        self.ver(zaman=yarin(15))
        self.basvuru.refresh_from_db()
        self.assertEqual(self.basvuru.asama, Asama.RANDEVU_VERILDI)

    def test_sonuclanan_randevu_yeniden_isaretlenemez(self):
        rd.randevu_sonuclandir(self.randevu, self.elif_, Durum.GELMEDI)
        with self.assertRaisesMessage(GecersizIslem, "zaten"):
            rd.randevu_sonuclandir(self.randevu, self.elif_, Durum.GELDI)

    def test_gecersiz_sonuc_reddedilir(self):
        with self.assertRaises(GecersizIslem):
            rd.randevu_sonuclandir(self.randevu, self.elif_, Durum.VERILDI)


class RandevuEkranlariTests(RandevuTestu):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.elif_)

    def test_karttan_randevu_verilir(self):
        zaman = yarin(11)
        yanit = self.client.post(
            reverse("kart_eylemi", args=[self.basvuru.pk, "randevu"]),
            {"sube": self.sube.pk, "doktor": self.doktor.pk, "zaman": f"{zaman:%Y-%m-%dT%H:%M}", "sure": "30"},
            HTTP_HX_REQUEST="true",
        )
        self.assertEqual(yanit.status_code, 200)
        self.assertNotContains(yanit, 'class="hata"')
        r = self.basvuru.randevular.get()
        self.assertEqual((r.zaman, r.sure), (zaman, timedelta(minutes=30)))
        self.assertContains(yanit, "Dr. Örnek")

    def test_karttan_geldi_isaretlenir(self):
        self.ver()
        self.client.post(reverse("kart_eylemi", args=[self.basvuru.pk, "randevu-geldi"]))
        self.basvuru.refresh_from_db()
        self.assertEqual(self.basvuru.asama, Asama.GELDI)

    def test_subenin_doktorlari_listelenir(self):
        Doktor.objects.create(ad="Dr. Başka Şubede").subeler.add(self.diger_sube)
        yanit = self.client.get(reverse("subenin_doktorlari"), {"sube": self.sube.pk})
        self.assertContains(yanit, "Dr. Örnek")
        self.assertNotContains(yanit, "Dr. Başka Şubede")

    def test_randevular_ekraninda_gunun_randevulari_ve_isaretleme(self):
        r = self.ver(zaman=yarin(9))
        yonetici = Kullanici.objects.create_user("yon", password="x", rol=Kullanici.Rol.YONETICI)
        self.client.force_login(yonetici)
        gun = yarin().date()
        yanit = self.client.get(reverse("randevular"), {"gun": gun.isoformat()})
        self.assertContains(yanit, "Dr. Örnek")
        self.assertNotContains(
            self.client.get(reverse("randevular"), {"gun": (gun + timedelta(days=1)).isoformat()}), "Dr. Örnek"
        )
        self.client.post(reverse("randevu_sonucu", args=[r.pk]), {"durum": "gelmedi", "sonra": "/randevular/"})
        r.refresh_from_db()
        self.assertEqual(r.durum, Durum.GELMEDI)

    def test_gunun_randevulari_sube_filtresi(self):
        diger = Doktor.objects.create(ad="Dr. Yeni")
        diger.subeler.add(self.diger_sube)
        self.ver(zaman=yarin(9))
        self.ver(basvuru=gelen("05000000002").basvuru, sube=self.diger_sube, doktor=diger, zaman=yarin(9))
        gun: date = yarin().date()
        self.assertEqual(rd.gunun_randevulari(gun).count(), 2)
        self.assertEqual(rd.gunun_randevulari(gun, self.diger_sube).get().doktor, diger)
