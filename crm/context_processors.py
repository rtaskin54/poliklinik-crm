from django.conf import settings

from .models import Kanal, Kisi


def marka(request):
    return {"MARKA_ADI": settings.MARKA_ADI}


def simulator(request):
    """Her ekranın köşesindeki Temas simülatörü için seçenekler."""
    if not getattr(request, "user", None) or not request.user.is_authenticated:
        return {}
    return {
        "SIMULATOR_KANALLARI": Kanal.choices,
        # Birleştirmeyi denemek için son Kişilerin numaraları (uydurma demo verisi).
        "SIMULATOR_NUMARALARI": lambda: Kisi.objects.exclude(telefon=None)
        .order_by("-olusturma")
        .values_list("telefon", "ad")[:10],
    }
