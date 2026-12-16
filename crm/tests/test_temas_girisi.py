from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from crm.models import Basvuru, Kanal, Kisi, Temas
from crm.temas_girisi import GelenTemas, temas_al
from hesaplar.models import Kullanici

TEL = "0555 000 00 01"


def temsilci(kullanici_adi, durum=Kullanici.Durum.MUSAIT):
    return Kullanici.objects.create_user(kullanici_adi, rol=Kullanici.Rol.TEMSILCI, durum=durum)


class KimlikTests(TestCase):
    def test_farkli_kanallardan_ayni_numara_ayni_kisi_ve_basvuruda_birlesir(self):
        t1 = temas_al(GelenTemas(Kanal.WHATSAPP, TEL, icerik="Merhaba"))
        t2 = temas_al(GelenTemas(Kanal.WEB_FORMU, "+905550000001"))

        self.assertEqual(Kisi.objects.count(), 1)
        self.assertEqual(t1.kisi.telefon, "+905550000001")
        self.assertEqual(t1.basvuru, t2.basvuru)

    def test_telefonsuz_temas_her_seferinde_ayri_kisi_acar(self):
        temas_al(GelenTemas(Kanal.WEB_FORMU, None, ad="A"))
        temas_al(GelenTemas(Kanal.WEB_FORMU, None, ad="A"))
        self.assertEqual(Kisi.objects.count(), 2)

    def test_ad_bossa_sonradan_gelen_adla_doldurulur_doluysa_ezilmez(self):
        temas_al(GelenTemas(Kanal.WHATSAPP, TEL))
        temas_al(GelenTemas(Kanal.META_FORMU, TEL, ad="Ayşe"))
        temas_al(GelenTemas(Kanal.WEB_FORMU, TEL, ad="Başka"))
        self.assertEqual(Kisi.objects.get().ad, "Ayşe")

    def test_ayni_dis_kimlik_ikinci_kez_temas_acmaz(self):
        t1 = temas_al(GelenTemas(Kanal.WHATSAPP, TEL, dis_kimlik="wamid.1"))
        t2 = temas_al(GelenTemas(Kanal.WHATSAPP, TEL, dis_kimlik="wamid.1"))
        self.assertEqual(t1.pk, t2.pk)
        self.assertEqual(Temas.objects.count(), 1)


class BasvuruKurallariTests(TestCase):
    def test_ilk_temas_yeni_asamada_basvuru_acar(self):
        temas = temas_al(GelenTemas(Kanal.META_FORMU, TEL, kaynak="Kampanya A"))
        self.assertEqual(temas.basvuru.asama, Basvuru.Asama.YENI)
        self.assertEqual(temas.basvuru.kaynak, "Kampanya A")
        self.assertEqual(temas.basvuru.kanal, Kanal.META_FORMU)

    def test_yeni_reklam_kaynagi_yeni_basvuru_acar(self):
        t1 = temas_al(GelenTemas(Kanal.META_FORMU, TEL, kaynak="Kampanya A"))
        t2 = temas_al(GelenTemas(Kanal.META_FORMU, TEL, kaynak="Kampanya B"))
        self.assertNotEqual(t1.basvuru, t2.basvuru)

    def test_kaynaksiz_temas_acik_basvuruya_eklenir_ve_asamayi_degistirmez(self):
        t1 = temas_al(GelenTemas(Kanal.META_FORMU, TEL, kaynak="Kampanya A"))
        Basvuru.objects.filter(pk=t1.basvuru_id).update(asama=Basvuru.Asama.ULASILDI)

        t2 = temas_al(GelenTemas(Kanal.WHATSAPP, TEL))

        self.assertEqual(t2.basvuru_id, t1.basvuru_id)
        self.assertEqual(t2.basvuru.asama, Basvuru.Asama.ULASILDI)

    def test_30_gun_icinde_kapanan_basvuruya_eklenir(self):
        simdi = timezone.now()
        t1 = temas_al(GelenTemas(Kanal.WHATSAPP, TEL, zaman=simdi - timedelta(days=40)))
        Basvuru.objects.filter(pk=t1.basvuru_id).update(
            asama=Basvuru.Asama.ILGILENMIYOR, kapanis=simdi - timedelta(days=29)
        )
        t2 = temas_al(GelenTemas(Kanal.WHATSAPP, TEL, zaman=simdi))
        self.assertEqual(t2.basvuru_id, t1.basvuru_id)

    def test_30_gunden_once_kapanan_basvuru_yerine_yeni_basvuru_acar(self):
        simdi = timezone.now()
        t1 = temas_al(GelenTemas(Kanal.WHATSAPP, TEL, zaman=simdi - timedelta(days=60)))
        Basvuru.objects.filter(pk=t1.basvuru_id).update(
            asama=Basvuru.Asama.GELDI, kapanis=simdi - timedelta(days=31)
        )
        t2 = temas_al(GelenTemas(Kanal.WHATSAPP, TEL, zaman=simdi))
        self.assertNotEqual(t2.basvuru_id, t1.basvuru_id)
        self.assertTrue(t2.basvuru.acik_mi)

    def test_birden_cok_acik_basvuruda_en_sonuncuya_eklenir(self):
        simdi = timezone.now()
        t1 = temas_al(GelenTemas(Kanal.WHATSAPP, TEL, zaman=simdi - timedelta(days=2)))
        # Aile bireyi için Temsilcinin elle açtığı ek Başvuru:
        ek = Basvuru.objects.create(kisi=t1.kisi, kanal=Kanal.WHATSAPP, acilis=simdi - timedelta(days=1))
        t2 = temas_al(GelenTemas(Kanal.WHATSAPP, TEL, zaman=simdi))
        self.assertEqual(t2.basvuru, ek)


class AtamaTests(TestCase):
    def test_yeni_basvurular_musait_temsilcilere_sirayla_dagitilir(self):
        a, b = temsilci("a"), temsilci("b")
        temsilci("molada", Kullanici.Durum.MOLADA)

        sorumlular = [
            temas_al(GelenTemas(Kanal.WHATSAPP, f"0555 000 00 0{i}")).basvuru.sorumlu for i in range(4)
        ]

        self.assertEqual(sorumlular, [a, b, a, b])

    def test_kimse_musait_degilse_basvuru_ortak_kuyrukta_kalir(self):
        temsilci("a", Kullanici.Durum.CEVRIMDISI)
        self.assertIsNone(temas_al(GelenTemas(Kanal.WHATSAPP, TEL)).basvuru.sorumlu)

    def test_yonetici_round_robine_girmez(self):
        Kullanici.objects.create_user("y", rol=Kullanici.Rol.YONETICI, durum=Kullanici.Durum.MUSAIT)
        self.assertIsNone(temas_al(GelenTemas(Kanal.WHATSAPP, TEL)).basvuru.sorumlu)

    def test_gelen_aramada_yeni_basvuru_aramayi_acana_atanir(self):
        temsilci("a")
        acan = temsilci("b", Kullanici.Durum.MOLADA)
        temas = temas_al(GelenTemas(Kanal.ARAMA, TEL, temsilci=acan))
        self.assertEqual(temas.basvuru.sorumlu, acan)

    def test_acik_basvurunun_sahibi_sabit_kalir(self):
        a, b = temsilci("a"), temsilci("b")
        t1 = temas_al(GelenTemas(Kanal.WHATSAPP, TEL))
        t2 = temas_al(GelenTemas(Kanal.ARAMA, TEL, temsilci=b))
        self.assertEqual(t1.basvuru.sorumlu, a)
        self.assertEqual(t2.basvuru.sorumlu, a)
