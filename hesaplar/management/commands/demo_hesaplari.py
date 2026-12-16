import os

from django.core.management.base import BaseCommand, CommandError

from hesaplar.models import Kullanici

# Ad ve soyadlar uydurmadır.
DEMO_HESAPLARI = [
    ("yonetici", "Deniz", "Yönetici", Kullanici.Rol.YONETICI),
    ("temsilci1", "Elif", "Kaya", Kullanici.Rol.TEMSILCI),
    ("temsilci2", "Murat", "Aydın", Kullanici.Rol.TEMSILCI),
    ("temsilci3", "Zeynep", "Çelik", Kullanici.Rol.TEMSILCI),
]


class Command(BaseCommand):
    help = "Demo hesaplarını (1 Yönetici + 3 Temsilci) ortak demo şifresiyle oluşturur ya da günceller."

    def add_arguments(self, parser):
        parser.add_argument(
            "--sifre",
            help="Ortak demo şifresi. Verilmezse DEMO_SIFRESI ortam değişkeni kullanılır.",
        )

    def handle(self, *args, **options):
        sifre = options["sifre"] or os.environ.get("DEMO_SIFRESI")
        if not sifre:
            raise CommandError("Şifre yok: --sifre verin ya da DEMO_SIFRESI tanımlayın.")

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
                    "durum": Kullanici.Durum.MUSAIT
                    if rol == Kullanici.Rol.TEMSILCI
                    else Kullanici.Durum.CEVRIMDISI,
                },
            )
            kullanici.set_password(sifre)
            kullanici.save()
            self.stdout.write(f"{'Oluşturuldu' if olustu else 'Güncellendi'}: {kullanici_adi} ({kullanici.get_rol_display()})")
