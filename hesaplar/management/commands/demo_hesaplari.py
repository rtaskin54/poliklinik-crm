import os

from django.core.management.base import BaseCommand, CommandError

from hesaplar.demo import demo_hesaplarini_kur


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

        for kullanici, olustu in demo_hesaplarini_kur(sifre):
            self.stdout.write(
                f"{'Oluşturuldu' if olustu else 'Güncellendi'}: {kullanici.username} ({kullanici.get_rol_display()})"
            )
