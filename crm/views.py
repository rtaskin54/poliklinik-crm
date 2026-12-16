from django.shortcuts import redirect, render

from hesaplar.models import Kullanici
from hesaplar.yetki import rol_gerekli


def ana_sayfa(request):
    if request.user.yonetici_mi:
        return redirect("pano")
    return redirect("gelen_kutusu")


@rol_gerekli(Kullanici.Rol.TEMSILCI)
def gelen_kutusu(request):
    # Temas simülatörü ve Temsilci gelen kutusu biletinde doldurulacak.
    return render(request, "crm/gelen_kutusu.html")


@rol_gerekli(Kullanici.Rol.YONETICI)
def pano(request):
    # Yönetici panosu (demo) biletinde doldurulacak.
    return render(request, "crm/pano.html")
