from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from crm import gelen_kutusu as gk
from crm.models import Basvuru, Kanal, Temas
from crm.temas_girisi import GelenTemas, temas_al
from hesaplar.models import Kullanici


def temsilci(ad, durum=Kullanici.Durum.MUSAIT):
    return Kullanici.objects.create_user(ad, password="x", rol=Kullanici.Rol.TEMSILCI, durum=durum)


def gelen(telefon, kanal=Kanal.WHATSAPP, dk_once=0, **kw):
    return temas_al(GelenTemas(kanal, telefon, zaman=timezone.now() - timedelta(minutes=dk_once), **kw))


def giden(basvuru, dk_once=0):
    return Temas.objects.create(
        kisi=basvuru.kisi, basvuru=basvuru, kanal=Kanal.WHATSAPP, yon=Temas.Yon.GIDEN,
        zaman=timezone.now() - timedelta(minutes=dk_once),
    )


class SekmeTests(TestCase):
    def setUp(self):
        self.elif_ = temsilci("elif")

    def test_benim_ortak_ve_gorevler_ayrimi(self):
        benim = gelen("05000000001").basvuru
        Kullanici.objects.filter(pk=self.elif_.pk).update(durum=Kullanici.Durum.CEVRIMDISI)
        ortak = gelen("05000000002").basvuru
        Basvuru.objects.filter(pk=benim.pk).update(takip_tarihi=timezone.now())

        self.assertEqual([b.pk for b in gk.isler(self.elif_, gk.BENIM)], [benim.pk])
        self.assertEqual([b.pk for b in gk.isler(self.elif_, gk.ORTAK)], [ortak.pk])
        self.assertEqual([b.pk for b in gk.isler(self.elif_, gk.GOREVLER)], [benim.pk])
        self.assertEqual(gk.sekme_sayilari(self.elif_), {gk.BENIM: 1, gk.ORTAK: 1, gk.GOREVLER: 1})

    def test_kapali_basvuru_gelen_kutusunda_yok(self):
        b = gelen("05000000001").basvuru
        Basvuru.objects.filter(pk=b.pk).update(asama=Basvuru.Asama.ILGILENMIYOR, kapanis=timezone.now())
        self.assertEqual(list(gk.isler(self.elif_, gk.BENIM)), [])


class DonusHedefiTests(TestCase):
    def setUp(self):
        self.elif_ = temsilci("elif")

    def test_hedef_bekleyen_en_eski_gelen_temastan_bes_dakika_sonra(self):
        t = gelen("05000000001", dk_once=3)
        gelen("05000000001", dk_once=1)
        b = gk.isler(self.elif_, gk.BENIM).get()
        self.assertEqual(gk.donus_hedefi(b), t.zaman + gk.ILK_DONUS_HEDEFI)
        self.assertEqual(b.yanitsiz_whatsapp, 2)

    def test_giden_temas_bekleyenleri_sifirlar_sonraki_gelen_yeni_hedef_acar(self):
        b = gelen("05000000001", dk_once=10).basvuru
        giden(b, dk_once=8)
        self.assertIsNone(gk.donus_hedefi(gk.isler(self.elif_, gk.BENIM).get()))

        t = gelen("05000000001", dk_once=2)
        b = gk.isler(self.elif_, gk.BENIM).get()
        self.assertEqual(gk.donus_hedefi(b), t.zaman + gk.ILK_DONUS_HEDEFI)
        self.assertEqual(b.yanitsiz_whatsapp, 1)

    def test_yanitsiz_whatsapp_sayisina_form_ve_arama_girmez(self):
        gelen("05000000001", kanal=Kanal.META_FORMU)
        gelen("05000000001", kanal=Kanal.ARAMA)
        self.assertEqual(gk.isler(self.elif_, gk.BENIM).get().yanitsiz_whatsapp, 0)

    def test_en_acil_is_en_ustte_bekleyen_yoksa_en_alta(self):
        cevaplanmis = gelen("05000000001", dk_once=30).basvuru
        giden(cevaplanmis, dk_once=29)
        yeni = gelen("05000000002", dk_once=1).basvuru
        eski = gelen("05000000003", dk_once=4).basvuru
        self.assertEqual(
            [b.pk for b in gk.isler(self.elif_, gk.BENIM)], [eski.pk, yeni.pk, cevaplanmis.pk]
        )


class GelenKutusuEkraniTests(TestCase):
    def setUp(self):
        self.elif_ = temsilci("elif")
        self.murat = temsilci("murat", durum=Kullanici.Durum.CEVRIMDISI)
        self.client.force_login(self.elif_)

    def test_listede_kisi_ve_geri_sayim_gorunur(self):
        gelen("05000000001", ad="Deneme Kişi")
        yanit = self.client.get(reverse("gelen_kutusu"))
        self.assertContains(yanit, "Deneme Kişi")
        self.assertContains(yanit, "data-hedef=")

    def test_liste_parcasi_yoklama_icin_doner(self):
        gelen("05000000001", ad="Deneme Kişi")
        yanit = self.client.get(reverse("gelen_kutusu_listesi"), {"sekme": "benim"})
        self.assertContains(yanit, "Deneme Kişi")
        self.assertNotContains(yanit, "<html")

    def test_baskasinin_basvurusu_acilamaz(self):
        b = gelen("05000000001").basvuru
        Basvuru.objects.filter(pk=b.pk).update(sorumlu=self.murat)
        yanit = self.client.get(reverse("gelen_kutusu"), {"basvuru": b.pk})
        self.assertEqual(yanit.status_code, 404)

    def test_secilen_basvurunun_temaslari_gorunur(self):
        b = gelen("05000000001", icerik="Cumartesi açık mısınız?").basvuru
        yanit = self.client.get(reverse("gelen_kutusu"), {"basvuru": b.pk})
        self.assertContains(yanit, "Cumartesi açık mısınız?")

    def test_durum_degistirince_round_robin_kapsamina_girer(self):
        self.client.force_login(self.murat)
        self.client.post(reverse("durum_degistir"), {"durum": "musait"}, HTTP_HX_REQUEST="true")
        self.murat.refresh_from_db()
        self.assertEqual(self.murat.durum, Kullanici.Durum.MUSAIT)
