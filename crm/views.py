from django.contrib import messages
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from hesaplar.models import Kullanici
from hesaplar.yetki import rol_gerekli

from . import gelen_kutusu as gk
from .models import Basvuru, Kanal
from .simulator import temas_uret
from .telefon import GecersizTelefon


def ana_sayfa(request):
    if request.user.yonetici_mi:
        return redirect("pano")
    return redirect("gelen_kutusu")


def _sekme(request):
    sekme = request.GET.get("sekme")
    return sekme if sekme in dict(gk.SEKMELER) else gk.BENIM


def _liste_baglami(request):
    sekme = _sekme(request)
    sayilar = gk.sekme_sayilari(request.user)
    return {
        "sekme": sekme,
        "sekmeler": [(kod, ad, sayilar[kod]) for kod, ad in gk.SEKMELER],
        "isler": [(b, gk.donus_hedefi(b)) for b in gk.isler(request.user, sekme)[:100]],
    }


@rol_gerekli(Kullanici.Rol.TEMSILCI)
def gelen_kutusu(request):
    baglam = _liste_baglami(request)
    secili = request.GET.get("basvuru")
    if secili and secili.isdigit():
        # Temsilci kendi Başvurularını ve ortak kuyruğu görür.
        baglam["secili"] = get_object_or_404(
            Basvuru.objects.select_related("kisi", "sorumlu").filter(
                Q(sorumlu=request.user) | Q(sorumlu__isnull=True)
            ),
            pk=secili,
        )
        baglam["secili_temaslar"] = baglam["secili"].temaslar.order_by("zaman")
    return render(request, "crm/gelen_kutusu.html", baglam)


@rol_gerekli(Kullanici.Rol.TEMSILCI)
def gelen_kutusu_listesi(request):
    baglam = _liste_baglami(request)
    baglam["secili_id"] = request.GET.get("basvuru", "")
    return render(request, "crm/_gelen_kutusu_listesi.html", baglam)


@require_POST
@rol_gerekli(Kullanici.Rol.TEMSILCI)
def durum_degistir(request):
    durum = request.POST.get("durum")
    if durum in Kullanici.Durum.values:
        request.user.durum = durum
        request.user.save(update_fields=["durum"])
    if request.headers.get("HX-Request"):
        return HttpResponse(status=204)
    return _geri_don(request)


@require_POST
def temas_uret_gorunumu(request):
    """Demo: her ekranın köşesindeki simülatör formu. Yönetici ve Temsilci kullanabilir."""
    kanal = request.POST.get("kanal")
    if kanal not in Kanal.values:
        sonuc = {"hata": "Kanal seçin."}
    else:
        try:
            temas = temas_uret(
                kanal,
                telefon=request.POST.get("telefon", ""),
                ad=request.POST.get("ad", ""),
                icerik=request.POST.get("icerik", ""),
                kaynak=request.POST.get("kaynak", ""),
                temsilci=request.user if request.user.temsilci_mi else None,
            )
        except GecersizTelefon:
            sonuc = {"hata": "Telefon numarası geçersiz."}
        else:
            sonuc = {"temas": temas, "yeni_basvuru": temas.basvuru.temaslar.count() == 1}

    if request.headers.get("HX-Request"):
        yanit = render(request, "crm/_simulator_sonuc.html", sonuc)
        if "temas" in sonuc:
            yanit["HX-Trigger"] = "temasUretildi"
        return yanit
    if "hata" in sonuc:
        messages.error(request, sonuc["hata"])
    else:
        messages.success(request, f"Temas üretildi: {sonuc['temas']}")
    return _geri_don(request)


def _geri_don(request):
    hedef = request.POST.get("sonra", "")
    if not url_has_allowed_host_and_scheme(hedef, {request.get_host()}, request.is_secure()):
        hedef = "/"
    return redirect(hedef)


@rol_gerekli(Kullanici.Rol.YONETICI)
def pano(request):
    # Yönetici panosu (demo) biletinde doldurulacak.
    return render(request, "crm/pano.html")
