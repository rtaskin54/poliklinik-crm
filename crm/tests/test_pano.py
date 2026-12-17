from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from crm import devir
from crm import pano as pn
from crm.aday_karti import GecersizIslem
from crm.models import Basvuru, Doktor, Kanal, Kisi, Olay, Randevu, Sube, Temas
from crm.tests.test_aday_karti import temsilci
from hesaplar.models import Kullanici

Asama = Basvuru.Asama
Sonuc = Temas.AramaSonucu


def yonetici():
    return Kullanici.objects.create_user("yonetici", password="x", rol=Kullanici.Rol.YONETICI)


class Kurgu(TestCase):
    """Saatleri elle kurulan küçük bir geçmiş: ölçütler bilinen değerlerle karşılaştırılır."""

    def setUp(self):
        self.simdi = timezone.now()
        self.elif_ = temsilci("elif", durum=Kullanici.Durum.CEVRIMDISI)
        self.murat = temsilci("murat")
        self.sube = Sube.objects.create(ad="Merkez")
        self.doktor = Doktor.objects.create(ad="Dr. Örnek")
        self.doktor.subeler.add(self.sube)
        self.sira = 0

    def basvuru(self, dk_once, sorumlu=None, kanal=Kanal.WHATSAPP, kaynak="", asama=Asama.YENI, sube=None):
        self.sira += 1
        kisi = Kisi.objects.create(telefon=f"+9050000000{self.sira:02d}", ad=f"Kişi {self.sira}")
        return Basvuru.objects.create(
            kisi=kisi, kanal=kanal, kaynak=kaynak, asama=asama, sorumlu=sorumlu, tercih_sube=sube,
            acilis=self.simdi - timedelta(minutes=dk_once),
            kapanis=self.simdi if asama in Basvuru.KAPALI_ASAMALAR else None,
        )

    def temas(self, b, dk_once, yon=Temas.Yon.GELEN, kanal=Kanal.WHATSAPP, temsilci=None, sonuc=""):
        return Temas.objects.create(
            kisi=b.kisi, basvuru=b, kanal=kanal, yon=yon, zaman=self.simdi - timedelta(minutes=dk_once),
            temsilci=temsilci, arama_sonucu=sonuc,
        )

    def yanit(self, b, dk_once, temsilci):
        return self.temas(b, dk_once, yon=Temas.Yon.GIDEN, temsilci=temsilci)

    def randevu(self, b, dk_once, durum, veren):
        return Randevu.objects.create(
            basvuru=b, sube=self.sube, doktor=self.doktor, zaman=self.simdi - timedelta(minutes=dk_once),
            durum=durum, veren=veren,
        )

    def olc(self, filtre=None, **kw):
        filtre = filtre or pn.Filtre(gun=7)
        donem, _ = pn.donemler(filtre.gun, self.simdi)
        kayitlar = pn.kayitlari_yukle(filtre, donem.bas, self.simdi)
        return pn.olc(kayitlar, self.simdi, **kw)


class GostergeTests(Kurgu):
    def test_ilk_donus_medyani_ve_bes_dakika(self):
        for gecikme in (2, 4, 10):
            b = self.basvuru(60, sorumlu=self.elif_)
            self.temas(b, 60)
            self.yanit(b, 60 - gecikme, self.elif_)
        olcu = self.olc()
        self.assertEqual(olcu["ilk_donus"], 4)
        self.assertAlmostEqual(olcu["bes_dk"], 200 / 3)

    def test_yanitsiz_basvuru_hedef_gecince_hedef_disi_sayilir_ama_medyana_girmez(self):
        b = self.basvuru(30, sorumlu=self.elif_)
        self.temas(b, 30)
        taze = self.basvuru(2, sorumlu=self.elif_)
        self.temas(taze, 2)  # hedefe daha 3 dk var: sayılmaz
        olcu = self.olc()
        self.assertIsNone(olcu["ilk_donus"])
        self.assertEqual(olcu["bes_dk"], 0)

    def test_gorusulen_gelen_aramayla_acilan_basvuruda_ilk_donus_sifir(self):
        b = self.basvuru(20, sorumlu=self.elif_, kanal=Kanal.ARAMA)
        self.temas(b, 20, kanal=Kanal.ARAMA, temsilci=self.elif_, sonuc=Sonuc.CEVAPLANDI)
        self.assertEqual(self.olc()["ilk_donus"], 0)

    def test_ilk_donus_devredilen_iste_yaniti_verene_yazilir(self):
        b = self.basvuru(60, sorumlu=self.elif_)
        self.temas(b, 60)
        self.yanit(b, 57, self.murat)
        self.assertEqual(self.olc(temsilci_id=self.murat.pk)["ilk_donus"], 3)
        self.assertIsNone(self.olc(temsilci_id=self.elif_.pk)["ilk_donus"])
        self.assertEqual(self.olc(temsilci_id=self.elif_.pk)["basvuru"], 1)  # Başvuru sorumluya

    def test_kacan_arama_orani_ve_15_dakikada_donus(self):
        b = self.basvuru(120, sorumlu=self.elif_, kanal=Kanal.ARAMA)
        self.temas(b, 120, kanal=Kanal.ARAMA, sonuc=Sonuc.KACTI)
        self.yanit(b, 110, self.elif_)  # 10 dk: hedefte
        self.temas(b, 90, kanal=Kanal.ARAMA, sonuc=Sonuc.KACTI)
        self.yanit(b, 60, self.elif_)  # 30 dk: hedef dışı
        self.temas(b, 50, kanal=Kanal.ARAMA, temsilci=self.elif_, sonuc=Sonuc.CEVAPLANDI)
        self.temas(b, 40, kanal=Kanal.ARAMA, temsilci=self.elif_, sonuc=Sonuc.CEVAPLANDI)
        self.temas(b, 1, kanal=Kanal.ARAMA)  # çalıyor: sayılmaz
        olcu = self.olc()
        self.assertEqual(olcu["kacan_oran"], 50)
        self.assertEqual(olcu["on_bes_dk"], 50)

    def test_arama_olmayan_kanal_secilince_arama_gostergeleri_bos(self):
        b = self.basvuru(60, kanal=Kanal.ARAMA)
        self.temas(b, 60, kanal=Kanal.ARAMA, sonuc=Sonuc.KACTI)
        olcu = self.olc(pn.Filtre(gun=7, kanal=Kanal.WHATSAPP))
        self.assertIsNone(olcu["kacan_oran"])
        self.assertIsNone(olcu["on_bes_dk"])

    def test_randevuya_donusme_ve_gelme_iptal_sayilmaz(self):
        verildi = self.basvuru(300, sorumlu=self.elif_, asama=Asama.GELDI)
        self.randevu(verildi, 100, Randevu.Durum.GELDI, self.elif_)
        gelmedi = self.basvuru(300, sorumlu=self.elif_, asama=Asama.ULASILDI)
        self.randevu(gelmedi, 100, Randevu.Durum.GELMEDI, self.elif_)
        iptal = self.basvuru(300, sorumlu=self.elif_, asama=Asama.ULASILDI)
        self.randevu(iptal, 100, Randevu.Durum.IPTAL, self.elif_)
        self.basvuru(300, sorumlu=self.elif_)
        olcu = self.olc()
        self.assertEqual(olcu["donusme"], 75)
        self.assertEqual(olcu["gelme"], 50)
        self.assertIsNone(self.olc(temsilci_id=self.murat.pk)["gelme"])

    def test_sube_filtresi_basvuruya_ve_randevuya_uygulanir(self):
        diger = Sube.objects.create(ad="Kuzey")
        self.basvuru(60, sube=self.sube)
        self.basvuru(60, sube=diger)
        self.assertEqual(self.olc(pn.Filtre(gun=7, sube=self.sube))["basvuru"], 1)

    def test_donem_disindaki_basvuru_sayilmaz(self):
        self.basvuru(60 * 24 * 10)
        self.basvuru(60)
        self.assertEqual(self.olc()["basvuru"], 1)
        self.assertEqual(self.olc(pn.Filtre(gun=30))["basvuru"], 2)


class BicimVeRenkTests(TestCase):
    def test_hedefli_gosterge_sabit_esikle_renklenir(self):
        self.assertEqual(pn.renk("bes_dk", 90), "iyi")
        self.assertEqual(pn.renk("bes_dk", 75), "orta")
        self.assertEqual(pn.renk("bes_dk", 50), "kotu")

    def test_hedefsiz_gosterge_ekibe_gore_renklenir(self):
        self.assertEqual(pn.renk("donusme", 40, ekip=40), "")
        self.assertEqual(pn.renk("donusme", 32, ekip=40), "orta")
        self.assertEqual(pn.renk("donusme", 20, ekip=40), "kotu")
        self.assertEqual(pn.renk("ilk_donus", 10, ekip=4), "kotu")  # düşük olan iyi
        self.assertEqual(pn.renk("donusme", 20), "")

    def test_fark_dusuk_iyi_gostergede_dususu_iyi_sayar(self):
        self.assertEqual(pn.fark("ilk_donus", 3, 5), ("▼ 2,0 dk", "iyi"))
        self.assertEqual(pn.fark("donusme", 30, 40), ("▼ 10 puan", "kotu"))
        self.assertIsNone(pn.fark("donusme", None, 40))

    def test_bicim(self):
        self.assertEqual(pn.bicimle("ilk_donus", 2.5), "2,5 dk")
        self.assertEqual(pn.bicimle("gelme", 66.6), "%67")
        self.assertEqual(pn.bicimle("gelme", None), "—")


class BekleyenlerTests(Kurgu):
    def bekleyen(self, baslik_parcasi):
        return next(g for g in pn.bekleyenler(pn.Filtre(), self.simdi) if baslik_parcasi in g["baslik"])

    def test_takip_tarihi_gecmis(self):
        b = self.basvuru(60, sorumlu=self.elif_, asama=Asama.ULASILDI)
        b.takip_tarihi = self.simdi - timedelta(hours=1)
        b.save()
        self.assertEqual(self.bekleyen("Takip")["sayi"], 1)

    def test_saati_gecmis_isaretlenmemis_randevu(self):
        b = self.basvuru(600, sorumlu=self.elif_, asama=Asama.RANDEVU_VERILDI)
        self.randevu(b, 120, Randevu.Durum.VERILDI, self.elif_)
        gelecek = self.basvuru(600, sorumlu=self.elif_, asama=Asama.RANDEVU_VERILDI)
        self.randevu(gelecek, -120, Randevu.Durum.VERILDI, self.elif_)
        self.assertEqual(self.bekleyen("işaretlenmemiş")["sayi"], 1)

    def test_bir_gunden_uzun_yeni(self):
        self.basvuru(60 * 25)
        self.basvuru(60)
        self.assertEqual(self.bekleyen('"Yeni"')["sayi"], 1)

    def test_zaman_asimina_yaklasan_son_asama_degisikligine_gore(self):
        eski = self.basvuru(60 * 24 * 25, asama=Asama.ULASILDI)
        ilerleyen = self.basvuru(60 * 24 * 25, asama=Asama.ULASILDI)
        Olay.objects.create(basvuru=ilerleyen, tur=Olay.Tur.ASAMA, metin="x", zaman=self.simdi - timedelta(days=2))
        grup = self.bekleyen("zaman aşımına")
        self.assertEqual(grup["sayi"], 1)
        self.assertEqual(grup["kayitlar"][0][0], eski.kisi)
        self.assertIn("5 gün kaldı", grup["kayitlar"][0][2])


class DevirTests(Kurgu):
    def setUp(self):
        super().setUp()
        self.yonetici = yonetici()
        self.zeynep = temsilci("zeynep")
        self.isler = [self.basvuru(10 * i + 5, sorumlu=self.elif_) for i in range(4)]
        self.idler = [b.pk for b in self.isler]

    def sorumlular(self):
        return [Basvuru.objects.get(pk=pk).sorumlu for pk in self.idler]

    def test_musaitlere_sirayla_dagitir_ve_cizelgeye_yazar(self):
        self.assertEqual(devir.devret(self.elif_, self.idler, devir.SIRAYLA, self.yonetici), 4)
        sorumlular = self.sorumlular()
        self.assertEqual(sorted(s.username for s in sorumlular), ["murat", "murat", "zeynep", "zeynep"])
        olay = self.isler[0].olaylar.get(tur=Olay.Tur.ATAMA)
        self.assertIn("elif → ", olay.metin)
        self.assertEqual(olay.kullanici, self.yonetici)

    def test_yalnizca_secilen_isler_devredilir(self):
        devir.devret(self.elif_, self.idler[:1], devir.ORTAK, self.yonetici)
        self.assertEqual(self.sorumlular(), [None, self.elif_, self.elif_, self.elif_])

    def test_tek_temsilciye_verir(self):
        devir.devret(self.elif_, self.idler, devir.TEK, self.yonetici, self.zeynep)
        self.assertEqual(set(self.sorumlular()), {self.zeynep})

    def test_kimse_musait_degilse_sirayla_dagitilamaz(self):
        Kullanici.objects.update(durum=Kullanici.Durum.MOLADA)
        with self.assertRaisesMessage(GecersizIslem, "Müsait"):
            devir.devret(self.elif_, self.idler, devir.SIRAYLA, self.yonetici)

    def test_kapali_is_devredilmez(self):
        kapali = self.basvuru(5, sorumlu=self.elif_, asama=Asama.ILGILENMIYOR)
        with self.assertRaises(GecersizIslem):
            devir.devret(self.elif_, [kapali.pk], devir.ORTAK, self.yonetici)
        with self.assertRaises(GecersizIslem):
            devir.ata(kapali, self.murat, self.yonetici)

    def test_geciken_is_atanir(self):
        devir.ata(self.isler[0], self.murat, self.yonetici)
        self.isler[0].refresh_from_db()
        self.assertEqual(self.isler[0].sorumlu, self.murat)


class PanoEkraniTests(Kurgu):
    def setUp(self):
        super().setUp()
        self.yonetici = yonetici()
        b = self.basvuru(30, sorumlu=self.elif_, kaynak="Meta · Deneme")
        self.temas(b, 30)  # 5 dk hedefi geçti: ŞİMDİ bandında geciken
        self.geciken = b

    def test_yalnizca_yonetici_gorur(self):
        self.client.force_login(self.elif_)
        self.assertEqual(self.client.get(reverse("pano")).status_code, 403)

    def test_pano_tum_bolumlerle_acilir(self):
        self.client.force_login(self.yonetici)
        for sorgu in ("", "?gun=1", "?gun=30&kanal=arama", f"?temsilci={self.elif_.pk}&sube={self.sube.pk}",
                      f"?devret={self.elif_.pk}", "?gun=abc&kanal=yok"):
            yanit = self.client.get(reverse("pano") + sorgu)
            self.assertEqual(yanit.status_code, 200, sorgu)
        yanit = self.client.get(reverse("pano") + f"?devret={self.elif_.pk}")
        for metin in ("ŞİMDİ", "1</b> iş dönüş hedefini aştı", "Meta · Deneme", "Dönüşüm hunisi",
                      "Aşamada bekleyenler", "çevrimdışı ve 1 açık işi var", "işlerini devret"):
            self.assertContains(yanit, metin)

    def test_ata_ve_devret_formlari(self):
        self.client.force_login(self.yonetici)
        self.client.post(reverse("pano_ata", args=[self.geciken.pk]), {"temsilci": self.murat.pk})
        self.geciken.refresh_from_db()
        self.assertEqual(self.geciken.sorumlu, self.murat)
        yanit = self.client.post(
            reverse("pano_devret", args=[self.murat.pk]),
            {"basvuru": [self.geciken.pk], "hedef": devir.ORTAK, "sonra": reverse("pano")},
        )
        self.assertRedirects(yanit, reverse("pano"))
        self.geciken.refresh_from_db()
        self.assertIsNone(self.geciken.sorumlu)

    def test_temsilci_devir_yapamaz(self):
        self.client.force_login(self.murat)
        yanit = self.client.post(reverse("pano_ata", args=[self.geciken.pk]), {"temsilci": self.murat.pk})
        self.assertEqual(yanit.status_code, 403)
