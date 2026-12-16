import phonenumbers
from django.conf import settings


class GecersizTelefon(ValueError):
    pass


def normalize_et(ham: str) -> str:
    """Telefonu E.164'e çevirir ("0532 000 00 00" → "+905320000000"); çevrilemezse GecersizTelefon."""
    try:
        numara = phonenumbers.parse(ham, settings.TELEFON_BOLGESI)
    except phonenumbers.NumberParseException as hata:
        raise GecersizTelefon(ham) from hata
    # is_valid yerine is_possible: demo verisi bilerek sahte aralıktan numara kullanır.
    if not phonenumbers.is_possible_number(numara):
        raise GecersizTelefon(ham)
    return phonenumbers.format_number(numara, phonenumbers.PhoneNumberFormat.E164)
