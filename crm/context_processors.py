from django.conf import settings


def marka(request):
    return {"MARKA_ADI": settings.MARKA_ADI}
