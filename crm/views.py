from datetime import date, timedelta

from django import forms
from django.contrib import messages
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from hesaplar.models import Kullanici, Temsilci
from hesaplar.yetki import rol_gerekli

from . import aday_karti as ak
from . import devir
from . import gelen_kutusu as gk
from . import pano as pn
from . import randevu as rd
from .models import Basvuru, Doktor, Kanal, Randevu, Sube, Temas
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


def _gorulebilir(kullanici):
    """Temsilci kendi Başvurularını ve ortak kuyruğu görür."""
    return Basvuru.objects.select_related("kisi", "sorumlu", "tercih_sube").filter(
        Q(sorumlu=kullanici) | Q(sorumlu__isnull=True)
    )


RANDEVU_EYLEMLERI = [("randevu-geldi", "Geldi"), ("randevu-gelmedi", "Gelmedi"), ("randevu-iptal", "İptal")]


def _kart_baglami(request, basvuru, hata="", acik_form=""):
    kullanici = request.user
    return {
        "b": basvuru,
        "hata": hata,
        "acik_form": acik_form,
        "randevu_eylemleri": RANDEVU_EYLEMLERI,
        "eylem_yapabilir": ak.eylem_yapabilir_mi(basvuru, kullanici),
        "maskeli_telefon": ak.maskeli_telefon(basvuru.kisi.telefon),
        "cizelge": ak.zaman_cizelgesi(basvuru),
        "deneme": ak.basarisiz_deneme_sayisi(basvuru),
        "deneme_siniri": ak.DENEME_SINIRI,
        "asama_cubugu": [
            (kod, ad) for kod, ad in Basvuru.Asama.choices if kod not in Basvuru.KAPALI_ASAMALAR or kod == "geldi"
        ],
        "kisinin_basvurulari": basvuru.kisi.basvurular.select_related("sorumlu").order_by("-acilis"),
        "gorulebilir_idler": set(
            _gorulebilir(kullanici).filter(kisi=basvuru.kisi).values_list("pk", flat=True)
        ),
        "randevu": rd.bekleyen_randevu(basvuru),
        "randevu_gecmisi": basvuru.randevular.select_related("sube", "doktor").exclude(durum=Randevu.Durum.VERILDI),
        "subeler": Sube.objects.filter(aktif=True),
        "doktorlar": rd.subenin_doktorlari(basvuru.tercih_sube),
        "sureler": [int(s.total_seconds() // 60) for s in rd.SURELER],
        "varsayilan_sure": int(rd.VARSAYILAN_SURE.total_seconds() // 60),
        "aktif_arama": ak.aktif_arama(kullanici),
    }


@rol_gerekli(Kullanici.Rol.TEMSILCI)
def gelen_kutusu(request):
    baglam = _liste_baglami(request)
    secili = request.GET.get("basvuru")
    if secili and secili.isdigit():
        baglam["secili"] = get_object_or_404(_gorulebilir(request.user), pk=secili)
        baglam.update(_kart_baglami(request, baglam["secili"]))
    baglam["arama"] = ak.aktif_arama(request.user)
    return render(request, "crm/gelen_kutusu.html", baglam)


@rol_gerekli(Kullanici.Rol.TEMSILCI)
def aday_karti(request, pk):
    basvuru = get_object_or_404(_gorulebilir(request.user), pk=pk)
    return render(request, "crm/_aday_karti.html", _kart_baglami(request, basvuru))


@rol_gerekli(Kullanici.Rol.TEMSILCI)
def telefon_goster(request, pk):
    basvuru = get_object_or_404(_gorulebilir(request.user), pk=pk)
    return HttpResponse(basvuru.kisi.telefon or "numara yok", content_type="text/plain; charset=utf-8")


def _takip_tarihi(request):
    try:
        return forms.DateTimeField().clean(request.POST.get("takip_tarihi") or None)
    except forms.ValidationError:
        return None


def _secili(model, deger):
    deger = deger or ""
    return model.objects.filter(pk=deger).first() if deger.isdigit() else None


def _sube(request, alan="tercih_sube"):
    return _secili(Sube, request.POST.get(alan))


def _randevu_zamani(request):
    try:
        return forms.DateTimeField().clean(request.POST.get("zaman") or None)
    except forms.ValidationError:
        return None


def _sure(request):
    dakika = request.POST.get("sure", "")
    return timedelta(minutes=int(dakika)) if dakika.isdigit() else None


def _randevu_ver(request, basvuru):
    return rd.randevu_ver(
        basvuru,
        request.user,
        _sube(request, "sube"),
        _secili(Doktor, request.POST.get("doktor")),
        _randevu_zamani(request),
        _sure(request),
    )


def _bekleyen_randevuyu_sonuclandir(durum):
    def eylem(request, basvuru):
        ak.eylem_kontrolu(basvuru, request.user)
        randevu = rd.bekleyen_randevu(basvuru)
        if randevu is None:
            raise ak.GecersizIslem("Bekleyen Randevu yok.")
        rd.randevu_sonuclandir(randevu, request.user, durum)

    return eylem


KART_EYLEMLERI = {
    "ustume-al": lambda r, b: ak.ustume_al(b, r.user),
    "mesaj": lambda r, b: ak.mesaj_gonder(b, r.user, r.POST.get("metin", "")),
    "not": lambda r, b: ak.not_ekle(b, r.user, r.POST.get("metin", "")),
    "ara": lambda r, b: ak.arama_baslat(b, r.user),
    "ulasildi": lambda r, b: ak.ulasildi(b, r.user, _takip_tarihi(r)),
    "ilgilenmiyor": lambda r, b: ak.ilgilenmiyor(b, r.user, r.POST.get("neden", "")),
    "bilgiler": lambda r, b: ak.bilgileri_guncelle(
        b, r.user, r.POST.get("ad", ""), r.POST.get("hasta_adi", ""), _sube(r)
    ),
    "aile-basvurusu": lambda r, b: ak.aile_basvurusu_ac(b, r.user, r.POST.get("hasta_adi", "")),
    "randevu": _randevu_ver,
    "randevu-geldi": _bekleyen_randevuyu_sonuclandir(Randevu.Durum.GELDI),
    "randevu-gelmedi": _bekleyen_randevuyu_sonuclandir(Randevu.Durum.GELMEDI),
    "randevu-iptal": _bekleyen_randevuyu_sonuclandir(Randevu.Durum.IPTAL),
}


def _kart_adresi(basvuru):
    return f"{reverse('gelen_kutusu')}?basvuru={basvuru.pk}"


@require_POST
@rol_gerekli(Kullanici.Rol.TEMSILCI)
def kart_eylemi(request, pk, eylem):
    if eylem not in KART_EYLEMLERI:
        return HttpResponse(status=404)
    basvuru = get_object_or_404(_gorulebilir(request.user), pk=pk)
    hata = ""
    try:
        sonuc = KART_EYLEMLERI[eylem](request, basvuru)
    except ak.GecersizIslem as e:
        hata, sonuc = str(e), None
    yeni_basvuru = sonuc if isinstance(sonuc, Basvuru) else None

    if not request.headers.get("HX-Request"):
        if hata:
            messages.error(request, hata)
        return redirect(_kart_adresi(yeni_basvuru or basvuru))
    if yeni_basvuru:
        return HttpResponse(headers={"HX-Redirect": _kart_adresi(yeni_basvuru)})
    basvuru.refresh_from_db()
    yanit = render(request, "crm/_aday_karti.html", _kart_baglami(request, basvuru, hata, eylem))
    if not hata:
        yanit["HX-Trigger"] = "aramaBasladi" if eylem == "ara" else "kartGuncellendi"
    return yanit


@rol_gerekli(Kullanici.Rol.TEMSILCI)
def arama_cubugu(request):
    return render(request, "crm/_arama_cubugu.html", {"arama": ak.aktif_arama(request.user)})


@require_POST
@rol_gerekli(Kullanici.Rol.TEMSILCI)
def arama_sonucu(request, pk):
    temas = get_object_or_404(Temas.objects.select_related("basvuru"), pk=pk, temsilci=request.user)
    hata = ""
    try:
        ak.arama_sonuclandir(temas, request.user, request.POST.get("sonuc", ""), request.POST.get("notu", ""))
    except ak.GecersizIslem as e:
        hata = str(e)
    if not request.headers.get("HX-Request"):
        if hata:
            messages.error(request, hata)
        return _geri_don(request)
    arama = ak.aktif_arama(request.user)
    yanit = render(request, "crm/_arama_cubugu.html", {"arama": arama, "hata": hata})
    if not hata:
        yanit["HX-Trigger"] = "aramaSonuclandi"
    return yanit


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


@rol_gerekli(Kullanici.Rol.TEMSILCI, Kullanici.Rol.YONETICI)
def subenin_doktorlari(request):
    """Randevu formunda Şube seçilince doktor listesini yeniler."""
    sube = _secili(Sube, request.GET.get("sube"))
    return render(request, "crm/_doktor_secenekleri.html", {"doktorlar": rd.subenin_doktorlari(sube)})


def _gun(request):
    try:
        return date.fromisoformat(request.GET.get("gun", ""))
    except ValueError:
        return timezone.localdate()


@rol_gerekli(Kullanici.Rol.TEMSILCI, Kullanici.Rol.YONETICI)
def randevular(request):
    """Günün Randevuları. Demoda Resepsiyon rolü yok: geldi / gelmedi buradan işaretlenir."""
    gun = _gun(request)
    sube = _secili(Sube, request.GET.get("sube"))
    return render(
        request,
        "crm/randevular.html",
        {
            "gun": gun,
            "onceki_gun": gun - timedelta(days=1),
            "sonraki_gun": gun + timedelta(days=1),
            "sube": sube,
            "subeler": Sube.objects.filter(aktif=True),
            "randevular": rd.gunun_randevulari(gun, sube),
        },
    )


@require_POST
@rol_gerekli(Kullanici.Rol.TEMSILCI, Kullanici.Rol.YONETICI)
def randevu_sonucu(request, pk):
    randevu = get_object_or_404(Randevu.objects.select_related("sube", "doktor", "basvuru__kisi"), pk=pk)
    try:
        rd.randevu_sonuclandir(randevu, request.user, request.POST.get("durum", ""))
    except ak.GecersizIslem as e:
        messages.error(request, str(e))
    else:
        messages.success(request, f"{randevu.basvuru.kisi}: Randevu {randevu.get_durum_display().lower()}.")
    return _geri_don(request)


@rol_gerekli(Kullanici.Rol.YONETICI)
def pano(request):
    filtre = pn.Filtre.istekten(request.GET)
    simdi = timezone.now()
    baglam = pn.pano(filtre, simdi)
    sorgu = request.GET.copy()
    sorgu.pop("devret", None)
    baglam.update(
        {
            "filtre": filtre,
            "filtre_sorgusu": sorgu.urlencode(),
            "donemler": pn.DONEMLER,
            "subeler": Sube.objects.filter(aktif=True),
            "kanallar": Kanal.choices,
            "tum_temsilciler": Temsilci.objects.filter(is_active=True).order_by("first_name", "username"),
            "gostergeler": [pn.GOSTERGE[k] for k in pn.TEMSILCI_SUTUNLARI],
            "kampanya_gostergeleri": [pn.GOSTERGE[k] for k in pn.TABLO_SUTUNLARI],
            "simdi": pn.simdi_bandi(simdi),
            "devir_hedefleri": devir.HEDEFLER,
        }
    )
    devredilen = _secili(Temsilci, request.GET.get("devret"))
    if devredilen:
        baglam["devredilen"] = devredilen
        baglam["devir_isleri"] = pn.devir_isleri(devredilen, simdi)
    return render(request, "crm/pano.html", baglam)


@require_POST
@rol_gerekli(Kullanici.Rol.YONETICI)
def pano_ata(request, pk):
    """ŞİMDİ bandı: geciken bir işi elle bir Temsilciye verir."""
    basvuru = get_object_or_404(Basvuru.objects.select_related("sorumlu", "kisi"), pk=pk)
    temsilci = _secili(Temsilci, request.POST.get("temsilci"))
    try:
        devir.ata(basvuru, temsilci, request.user)
    except ak.GecersizIslem as e:
        messages.error(request, str(e))
    else:
        messages.success(request, f"{basvuru.kisi}: iş {temsilci} adlı Temsilciye verildi.")
    return _geri_don(request)


@require_POST
@rol_gerekli(Kullanici.Rol.YONETICI)
def pano_devret(request, pk):
    """Bir Temsilcinin seçilen açık işlerini devreder."""
    kaynak = get_object_or_404(Temsilci.objects.all(), pk=pk)
    idler = [int(i) for i in request.POST.getlist("basvuru") if i.isdigit()]
    try:
        sayi = devir.devret(
            kaynak,
            idler,
            request.POST.get("hedef", ""),
            request.user,
            _secili(Temsilci, request.POST.get("temsilci")),
        )
    except ak.GecersizIslem as e:
        messages.error(request, str(e))
        return _geri_don(request)
    messages.success(request, f"{kaynak}: {sayi} iş devredildi.")
    return _geri_don(request)
