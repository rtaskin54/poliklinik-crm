from django.test import SimpleTestCase

from crm.telefon import GecersizTelefon, normalize_et


class NormalizeTests(SimpleTestCase):
    def test_turkiye_yazimlari_ayni_e164e_cevrilir(self):
        for ham in ["0555 000 00 01", "555 000 00 01", "+90 555 000 0001", "90(555)0000001", "0090 555 000 00 01"]:
            with self.subTest(ham=ham):
                self.assertEqual(normalize_et(ham), "+905550000001")

    def test_yabanci_numara_korunur(self):
        self.assertEqual(normalize_et("+49 30 123456"), "+4930123456")

    def test_anlamsiz_girdi_reddedilir(self):
        for ham in ["", "abc", "123"]:
            with self.subTest(ham=ham), self.assertRaises(GecersizTelefon):
                normalize_et(ham)
