import csv

from django.contrib import messages
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.urls import Resolver404, resolve
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from hesaplar.models import Kullanici
from hesaplar.yetki import rol_gerekli

from .models import METIN_SINIRI, GeriBildirim

# Liste ve dışa aktarımda adres yerine okunur ekran adı.
EKRAN_ADLARI = {
    "gelen_kutusu": "Gelen kutusu",
    "aday_karti": "Aday kartı",
    "randevular": "Randevular",
    "pano": "Pano",
    "geri_bildirimler": "Geri bildirimler",
}


def _ekran(request):
    """Geri bildirimin yazıldığı ekranın adresi ve adı (adres yalnızca bu sitenin bir yoluysa)."""
    adres = request.POST.get("ekran", "")[:500]
    if not url_has_allowed_host_and_scheme(adres, {request.get_host()}, request.is_secure()):
        return "", ""
    try:
        gorunum = resolve(adres.split("?")[0]).url_name or ""
    except Resolver404:
        gorunum = ""
    return adres, EKRAN_ADLARI.get(gorunum, gorunum)


@require_POST
def gonder(request):
    """Her ekranın köşesindeki "Geri bildirim" formu. Giriş yapmış herkes yazabilir."""
    metin = request.POST.get("metin", "").strip()
    adres, ekran_adi = _ekran(request)
    if not metin:
        sonuc = {"hata": "Boş geri bildirim gönderilemez."}
    elif len(metin) > METIN_SINIRI:
        sonuc = {"hata": f"En fazla {METIN_SINIRI} karakter yazılabilir."}
    else:
        GeriBildirim.objects.create(
            metin=metin,
            ekran=adres or "?",
            ekran_adi=ekran_adi,
            yazan=request.user,
            yazan_adi=request.user.get_username(),
            yazan_rol=request.user.rol,
        )
        sonuc = {"tamam": True}

    if request.headers.get("HX-Request"):
        return render(request, "geri_bildirim/_sonuc.html", sonuc)
    if "hata" in sonuc:
        messages.error(request, sonuc["hata"])
    else:
        messages.success(request, "Geri bildiriminiz kaydedildi, teşekkürler.")
    return redirect(adres or "/")


@rol_gerekli(Kullanici.Rol.YONETICI)
def liste(request):
    return render(request, "geri_bildirim/liste.html", {"geri_bildirimler": GeriBildirim.objects.all()})


def _hucre(deger):
    # Elektronik tabloda formül olarak çalışmasın (CSV enjeksiyonu): metin müşteriden geliyor.
    deger = str(deger)
    return "'" + deger if deger[:1] in ("=", "+", "-", "@", "\t", "\r") else deger


@rol_gerekli(Kullanici.Rol.YONETICI)
def disa_aktar(request):
    """Tüm geri bildirimleri Türkçe Excel'in doğrudan açabileceği CSV olarak indirir."""
    yanit = HttpResponse(content_type="text/csv; charset=utf-8")
    yanit["Content-Disposition"] = (
        f'attachment; filename="geri-bildirimler-{timezone.localdate():%Y-%m-%d}.csv"'
    )
    yanit.write("\ufeff")  # BOM: Excel UTF-8 olduğunu anlasın
    yazici = csv.writer(yanit, delimiter=";")
    yazici.writerow(["Zaman", "Yazan hesap", "Rol", "Ekran", "Ekran adresi", "Geri bildirim"])
    for g in GeriBildirim.objects.all():
        yazici.writerow(
            _hucre(d)
            for d in (
                f"{timezone.localtime(g.olusturma):%Y-%m-%d %H:%M}",
                g.yazan_adi,
                dict(Kullanici.Rol.choices).get(g.yazan_rol, g.yazan_rol),
                g.ekran_adi,
                g.ekran,
                g.metin,
            )
        )
    return yanit
