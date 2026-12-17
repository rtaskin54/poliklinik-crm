"""Temas simülatörü: gerçek kanal bağlantısı olmadan demo Teması üretir.

Üretilen Temas gerçek entegrasyonun kullanacağı giriş noktasından, temas_al()'dan geçer; böylece
Kişi birleştirme, Başvuru açma ve atama kuralları simülasyonda da gerçek akıştaki gibi çalışır.
Boş bırakılan alanlar rastgele doldurulur. Tüm adlar, mesajlar ve numaralar uydurmadır.
"""

import random
import uuid

from .models import Kanal, Temas
from .temas_girisi import GelenTemas, temas_al

ADLAR = ["Ayşe", "Fatma", "Emine", "Hatice", "Zehra", "Mehmet", "Mustafa", "Ahmet", "Ali", "Hüseyin",
         "Selin", "Burak", "Ece", "Can", "Derya", "Oğuz", "Gül", "Kemal", "Sevgi", "Tolga"]
SOYADLAR = ["Yılmaz", "Demir", "Şahin", "Öztürk", "Arslan", "Doğan", "Kılıç", "Aslan", "Koç", "Kurt"]
KAMPANYALAR = ["Meta · Diz ağrısı", "Meta · Check-up", "Google · Ortopedi", "Meta · Çocuk sağlığı",
               "Google · Göz muayenesi"]
MESAJLAR = {
    Kanal.WHATSAPP: [
        "Merhaba, randevu almak istiyorum.",
        "İyi günler, fiyat bilgisi alabilir miyim?",
        "Dizimde ağrı var, hangi doktora gelmeliyim?",
        "Cumartesi açık mısınız?",
        "Çocuğum için randevu almak istiyorum, en yakın ne zaman?",
        "Reklamınızı gördüm, detaylı bilgi rica ediyorum.",
    ],
    Kanal.ARAMA: ["Gelen arama"],
    Kanal.META_FORMU: [
        "Formu doldurdum, aranmak istiyorum.",
        "Check-up paketi hakkında bilgi istiyorum.",
        "Uygun bir saatte dönüş yapar mısınız?",
    ],
    Kanal.WEB_FORMU: [
        "İletişim formu: randevu talebi.",
        "İletişim formu: hafta sonu muayene soruyorum.",
        "İletişim formu: sigorta anlaşmanız var mı?",
    ],
}
# Formlar her zaman bir kampanyadan gelir; WhatsApp ve arama çoğunlukla kaynaksızdır (organik ya da
# açık Başvurunun devamı).
_KAYNAK_OLASILIGI = {Kanal.WHATSAPP: 0.3, Kanal.ARAMA: 0.0, Kanal.META_FORMU: 1.0, Kanal.WEB_FORMU: 0.5}


def rastgele_telefon():
    # 0500: demo için seçilmiş aralık; gerçek bir abone numarası üretmeyi hedeflemez.
    return f"0500 {random.randint(0, 999):03d} {random.randint(0, 99):02d} {random.randint(0, 99):02d}"


def temas_uret(kanal, telefon="", ad="", icerik="", kaynak="", temsilci=None) -> Temas:
    """Simüle edilmiş gelen Teması kanal giriş noktasına verir.

    `temsilci`: gelen aramada aramayı açan Temsilci (simülatörü kullanan Temsilci).
    Telefon geçersizse crm.telefon.GecersizTelefon yükselir.
    """
    kanal = Kanal(kanal)
    # Numara elle verildiyse amaç çoğunlukla birleştirmeyi göstermek: rastgele kaynak yeni Başvuru açtırmasın.
    if not kaynak and not telefon.strip() and random.random() < _KAYNAK_OLASILIGI[kanal]:
        kaynak = random.choice(KAMPANYALAR)
    return temas_al(
        GelenTemas(
            kanal=kanal,
            telefon=telefon.strip() or rastgele_telefon(),
            ad=ad.strip() or f"{random.choice(ADLAR)} {random.choice(SOYADLAR)}",
            icerik=icerik.strip() or random.choice(MESAJLAR[kanal]),
            kaynak=kaynak.strip(),
            temsilci=temsilci if kanal == Kanal.ARAMA else None,
            dis_kimlik=f"sim-{uuid.uuid4()}",
        )
    )
