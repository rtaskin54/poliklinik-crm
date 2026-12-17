from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.test import TestCase, override_settings

from crm import gelen_kutusu as gk
from crm import mesai
from crm import pano as pn
from crm.models import Kanal, Temas
from crm.temas_girisi import GelenTemas, temas_al
from crm.tests.test_gelen_kutusu import temsilci

IST = ZoneInfo("Europe/Istanbul")
MESAI = (time(9, 0), time(20, 0))


def an(gun, saat, dakika=0):
    return datetime(2026, 12, gun, saat, dakika, tzinfo=IST)


@override_settings(MESAI=MESAI)
class HedefTests(TestCase):
    def test_mesai_icinde_sure_hemen_isler(self):
        self.assertEqual(mesai.hedef(an(10, 14), timedelta(minutes=15)), an(10, 14, 15))

    def test_gece_gelenin_suresi_ertesi_mesai_basinda_baslar(self):
        self.assertEqual(mesai.hedef(an(10, 23, 40), timedelta(minutes=15)), an(11, 9, 15))

    def test_sabah_mesaiden_once_gelenin_suresi_ayni_gun_baslar(self):
        self.assertEqual(mesai.hedef(an(10, 7, 30), timedelta(minutes=5)), an(10, 9, 5))

    def test_mesai_bitiminde_dolmayan_sure_ertesi_mesaiye_devreder(self):
        self.assertEqual(mesai.hedef(an(10, 19, 55), timedelta(minutes=15)), an(11, 9, 10))

    @override_settings(MESAI=None)
    def test_mesai_tanimsizsa_duvar_saati(self):
        self.assertEqual(mesai.hedef(an(10, 23, 40), timedelta(minutes=15)), an(10, 23, 55))


@override_settings(MESAI=MESAI)
class GostergeVeGelenKutusuTests(TestCase):
    def setUp(self):
        self.elif_ = temsilci("elif")

    def kacan_arama(self, zaman):
        t = temas_al(GelenTemas(Kanal.ARAMA, "05000000001", zaman=zaman))
        t.arama_sonucu = Temas.AramaSonucu.KACTI
        t.save()
        return t

    def test_gece_kacan_aramaya_sabah_mesai_basinda_donus_hedefte_sayilir(self):
        t = self.kacan_arama(an(10, 23, 40))
        Temas.objects.create(kisi=t.kisi, basvuru=t.basvuru, kanal=Kanal.ARAMA, yon=Temas.Yon.GIDEN,
                             zaman=an(11, 9, 12), temsilci=self.elif_)
        simdi = an(11, 12)
        kayitlar = pn.kayitlari_yukle(pn.Filtre(), an(10, 0), simdi)
        self.assertEqual(pn.olc(kayitlar, simdi)["on_bes_dk"], 100)

    def test_gece_kacan_arama_sabah_hedefinden_once_geciken_sayilmaz(self):
        t = self.kacan_arama(an(10, 23, 40))
        b = gk.isler(self.elif_, gk.BENIM)[0]
        self.assertEqual(gk.donus_hedefi(b), an(11, 9, 15))
        self.assertEqual(gk.geciken_isler(an(11, 9, 5)), [])
        self.assertEqual([g.pk for g in gk.geciken_isler(an(11, 9, 20))], [t.basvuru_id])
