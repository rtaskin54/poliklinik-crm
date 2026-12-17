import os

from django.core.management.base import BaseCommand, CommandError

from crm.demo_verisi import GUN, demo_verisini_kur


class Command(BaseCommand):
    help = (
        "TÜM CRM verisini (Kişiler, Başvurular, Temaslar, Randevular, Şubeler, doktorlar, Kullanıcılar) siler; "
        f"demo hesaplarını ve son {GUN} günün sahte geçmişini kurar. Geri bildirimlere dokunmaz."
    )

    def add_arguments(self, parser):
        parser.add_argument("--sifre", help="Ortak demo şifresi. Verilmezse DEMO_SIFRESI ortam değişkeni kullanılır.")
        parser.add_argument("--tohum", type=int, help="Aynı veriyi yeniden üretmek için rastgelelik tohumu.")
        parser.add_argument("--gun", type=int, default=GUN, help=f"Kaç günlük geçmiş üretilsin (varsayılan {GUN}).")
        parser.add_argument("--noinput", "--no-input", action="store_false", dest="interactive",
                            help="Onay sormadan çalış.")

    def handle(self, *args, **options):
        sifre = options["sifre"] or os.environ.get("DEMO_SIFRESI")
        if not sifre:
            raise CommandError("Şifre yok: --sifre verin ya da DEMO_SIFRESI tanımlayın.")
        if options["interactive"]:
            cevap = input("Tüm CRM verisi ve Kullanıcılar silinip demo verisi kurulacak. Devam? [evet/hayır] ")
            if cevap.strip().lower() != "evet":
                raise CommandError("Vazgeçildi.")
        ozet = demo_verisini_kur(sifre, tohum=options["tohum"], gun=options["gun"])
        self.stdout.write(self.style.SUCCESS(
            f"Demo verisi kuruldu: {ozet.kisi} Kişi, {ozet.basvuru} Başvuru, {ozet.temas} Temas, "
            f"{ozet.randevu} Randevu."
        ))
