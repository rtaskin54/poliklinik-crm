from .models import Kullanici

# Ad ve soyadlar uydurmadır.
DEMO_HESAPLARI = [
    ("yonetici", "Deniz", "Yönetici", Kullanici.Rol.YONETICI),
    ("temsilci1", "Elif", "Kaya", Kullanici.Rol.TEMSILCI),
    ("temsilci2", "Murat", "Aydın", Kullanici.Rol.TEMSILCI),
    ("temsilci3", "Zeynep", "Çelik", Kullanici.Rol.TEMSILCI),
]


def demo_hesaplarini_kur(sifre):
    """Demo hesaplarını ortak şifreyle oluşturur ya da günceller; (Kullanıcı, oluştu mu) listesi döner."""
    sonuc = []
    for kullanici_adi, ad, soyad, rol in DEMO_HESAPLARI:
        kullanici, olustu = Kullanici.objects.update_or_create(
            username=kullanici_adi,
            defaults={
                "first_name": ad,
                "last_name": soyad,
                "rol": rol,
                "is_active": True,
                # Yönetici, demoda Şube ve doktor listesini yönetim ekranından düzenleyebilsin.
                "is_staff": rol == Kullanici.Rol.YONETICI,
                "is_superuser": rol == Kullanici.Rol.YONETICI,
                "durum": Kullanici.Durum.MUSAIT if rol == Kullanici.Rol.TEMSILCI else Kullanici.Durum.CEVRIMDISI,
            },
        )
        kullanici.set_password(sifre)
        kullanici.save()
        sonuc.append((kullanici, olustu))
    return sonuc
