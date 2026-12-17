"""Mesai: Çağrı Merkezinin Temas karşıladığı saatler (settings.MESAI).

Dönüş hedeflerinin süresi yalnızca mesai içinde işler: mesai dışında gelen bir Temasın hedefi bir sonraki
mesai başlangıcından sayılır; mesai bitiminde dolmamış süre ertesi mesaiye devreder.
"""

from datetime import datetime, timedelta

from django.conf import settings
from django.utils import timezone


def mesaide(an):
    if settings.MESAI is None:
        return True
    bas, bit = settings.MESAI
    return bas <= timezone.localtime(an).time() < bit


def _sonraki_baslangic(an):
    """an mesaideyse an; değilse bir sonraki mesai başlangıcı."""
    if mesaide(an):
        return an
    bas, bit = settings.MESAI
    yerel = timezone.localtime(an)
    gun = yerel.date() + timedelta(days=1 if yerel.time() >= bit else 0)
    return datetime.combine(gun, bas, tzinfo=yerel.tzinfo)


def hedef(an, sure):
    """an'da başlayan ve yalnızca mesai içinde işleyen süre ne zaman dolar."""
    baslangic = _sonraki_baslangic(an)
    if settings.MESAI is None:
        return baslangic + sure
    yerel = timezone.localtime(baslangic)
    mesai_sonu = datetime.combine(yerel.date(), settings.MESAI[1], tzinfo=yerel.tzinfo)
    if baslangic + sure <= mesai_sonu:
        return baslangic + sure
    return hedef(mesai_sonu, sure - (mesai_sonu - baslangic))
