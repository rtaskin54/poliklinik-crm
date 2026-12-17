"""Yönetici panosu: ŞİMDİ bandı, 6 gösterge, huni, aşamada bekleyenler, Kampanya ve Temsilci tabloları.

Dönem Bugün / 7 gün / 30 gün'dür (bugün dahil, şimdiye kadar); kıyas bir önceki eşit uzunluktaki
dönemledir. Filtreler: Şube (Başvurunun tercih edilen Şubesi, Randevuda Randevunun Şubesi), Kanal
(Başvurunun ilk kanalı) ve Temsilci.

Göstergeler:
- İlk dönüş (medyan): Başvurunun ilk gelen Temasından ilk yanıta (giden Temas ya da görüşülen
  arama) geçen süre; görüşülen gelen aramayla açılan Başvuruda sıfırdır. Yanıtı veren Temsilciye
  yazılır: devredilen işi kim yaptıysa ölçüt onundur. Başvuru açılış zamanıyla döneme girer.
- 5 dk içinde dönüş: ilk dönüşü ILK_DONUS_HEDEFI içinde olan Başvuruların payı. Hâlâ yanıt
  bekleyen ve hedefi geçmiş Başvuru hedef dışı sayılır (sorumlusuna yazılır).
- Randevuya dönüşme: dönemde açılan Başvurulardan Randevu verilenlerin payı (sorumluya yazılır).
- Kaçan arama oranı: dönemdeki sonuçlanmış gelen aramalardan kaçanların payı. Arama verisinde
  Şube yoktur, Şube filtresi uygulanmaz; kaçan arama bir Temsilciye bağlanmaz.
- Kaçan aramaya 15 dk içinde dönüş: kaçan aramadan sonra aynı Başvurudaki ilk yanıtın
  KACAN_ARAMA_HEDEFI içinde geldiği kaçan aramaların payı (Başvurunun sorumlusuna yazılır).
- Randevuya gelme: dönemde saati gelen ve geldi / gelmedi işaretlenen Randevulardan gelenlerin
  payı; iptaller sayılmaz (Randevuyu veren Temsilciye yazılır).

5 dk ve 15 dk hedeflerinin süresi yalnızca mesai içinde işler (bkz. mesai): mesai dışında gelen Temasın
hedefi bir sonraki mesai başlangıcından sayılır. İlk dönüş medyanı duvar saatiyle ölçülür.

Renk kuralı: hedefi olan göstergeler (5 dk, 15 dk) sabit eşikle (≥%85 iyi, ≥%70 orta, altı kötü),
hedefi olmayanlar tablolarda ekip değerine göre renklenir.

Hesap Python'da yapılır: demo ölçeğinde (ayda birkaç yüz Başvuru) yeterlidir. Canlı sürümde
günlük özet tablosuna taşınmalıdır.
"""

import statistics
from dataclasses import dataclass, field
from datetime import datetime, time, timedelta

from django.db.models import Count, DateTimeField, ExpressionWrapper, F, Max, OuterRef, Prefetch, Q, Subquery
from django.db.models.functions import Coalesce
from django.utils import timezone

from hesaplar.models import Kullanici, Temsilci

from . import gelen_kutusu as gk
from . import mesai
from .models import Basvuru, Kanal, Olay, Randevu, Sube, Temas

Asama = Basvuru.Asama

DONEMLER = [(1, "Bugün"), (7, "7 gün"), (30, "30 gün")]
VARSAYILAN_DONEM = 7
SPARK_EN_AZ_GUN = 7

HEDEF_ESIKLERI = (85, 70)
ZAMAN_ASIMI = timedelta(days=30)
ZAMAN_ASIMI_UYARISI = timedelta(days=9)
YENI_BEKLEME = timedelta(days=1)

ORGANIK = "Organik / kaynaksız"

_YANIT = Q(yon=Temas.Yon.GIDEN) | Q(arama_sonucu=Temas.AramaSonucu.CEVAPLANDI)


def _yanit_mi(temas):
    return temas.yon == Temas.Yon.GIDEN or temas.arama_sonucu == Temas.AramaSonucu.CEVAPLANDI


# --- Filtre ve dönem ---


@dataclass(frozen=True)
class Filtre:
    gun: int = VARSAYILAN_DONEM
    sube: Sube | None = None
    kanal: str = ""
    temsilci: Kullanici | None = None

    @classmethod
    def istekten(cls, get):
        gun = int(get["gun"]) if get.get("gun", "").isdigit() and int(get["gun"]) in dict(DONEMLER) else VARSAYILAN_DONEM
        kanal = get.get("kanal", "")
        return cls(
            gun=gun,
            sube=_secili(Sube.objects.all(), get.get("sube")),
            kanal=kanal if kanal in Kanal.values else "",
            temsilci=_secili(Temsilci.objects.all(), get.get("temsilci")),
        )

    @property
    def aramalara_uygulanir(self):
        return self.kanal in ("", Kanal.ARAMA)


def _secili(qs, deger):
    deger = deger or ""
    return qs.filter(pk=deger).first() if deger.isdigit() else None


def _gun_basi(gun):
    return datetime.combine(gun, time.min, tzinfo=timezone.get_current_timezone())


@dataclass(frozen=True)
class Donem:
    bas: datetime
    bit: datetime

    def icinde(self, zaman):
        return self.bas <= zaman < self.bit


def donemler(gun, simdi):
    """(şimdiki dönem, önceki eşit uzunluktaki dönem)."""
    bas = _gun_basi(timezone.localtime(simdi).date() - timedelta(days=gun - 1))
    return Donem(bas, simdi), Donem(bas - timedelta(days=gun), bas)


# --- Ham kayıtlar ---


@dataclass
class _BasvuruKaydi:
    acilis: datetime
    kaynak: str
    sorumlu_id: int | None
    ilk_gelen: datetime | None
    ilk_donus: timedelta | None  # yanıt yoksa None
    donen_id: int | None
    ulasildi: bool
    randevu: bool
    geldi: bool


@dataclass
class _AramaKaydi:
    zaman: datetime
    kacti: bool
    geri_donus: timedelta | None
    kaynak: str
    sorumlu_id: int | None


@dataclass
class _RandevuKaydi:
    zaman: datetime
    geldi: bool
    kaynak: str
    veren_id: int | None


@dataclass
class Kayitlar:
    basvurular: list = field(default_factory=list)
    aramalar: list = field(default_factory=list)
    randevular: list = field(default_factory=list)
    aramalar_uygulanir: bool = True

    def donemde(self, donem):
        return Kayitlar(
            [b for b in self.basvurular if donem.icinde(b.acilis)],
            [a for a in self.aramalar if donem.icinde(a.zaman)],
            [r for r in self.randevular if donem.icinde(r.zaman)],
            self.aramalar_uygulanir,
        )


def _basvuru_kaydi(b):
    temaslar = list(b.temaslar.all())  # zaman sırasıyla prefetch edildi
    ilk_gelen = next((t for t in temaslar if t.yon == Temas.Yon.GELEN), None)
    yanit = None
    if ilk_gelen:
        yanit = next((t for t in temaslar if t.zaman >= ilk_gelen.zaman and _yanit_mi(t)), None)
    return _BasvuruKaydi(
        acilis=b.acilis,
        kaynak=b.kaynak,
        sorumlu_id=b.sorumlu_id,
        ilk_gelen=ilk_gelen.zaman if ilk_gelen else None,
        ilk_donus=(yanit.zaman - ilk_gelen.zaman) if yanit else None,
        donen_id=yanit.temsilci_id if yanit else None,
        ulasildi=b.asama not in (Asama.YENI, Asama.ULASILAMADI),
        randevu=bool(b.randevular.all()),
        geldi=b.asama == Asama.GELDI,
    )


def kayitlari_yukle(filtre: Filtre, bas: datetime, bit: datetime) -> Kayitlar:
    """[bas, bit) aralığının Başvuru, gelen arama ve Randevu kayıtları; Temsilci filtresi ölçütte uygulanır."""
    basvurular = Basvuru.objects.filter(acilis__gte=bas, acilis__lt=bit)
    if filtre.sube:
        basvurular = basvurular.filter(tercih_sube=filtre.sube)
    if filtre.kanal:
        basvurular = basvurular.filter(kanal=filtre.kanal)
    basvurular = basvurular.prefetch_related(
        Prefetch("temaslar", queryset=Temas.objects.order_by("zaman", "pk")), "randevular"
    )

    aramalar = []
    if filtre.aramalara_uygulanir:
        sonraki_yanit = (
            Temas.objects.filter(basvuru=OuterRef("basvuru"), zaman__gt=OuterRef("zaman"))
            .filter(_YANIT)
            .order_by("zaman")
            .values("zaman")[:1]
        )
        aramalar = (
            Temas.objects.filter(kanal=Kanal.ARAMA, yon=Temas.Yon.GELEN, zaman__gte=bas, zaman__lt=bit)
            .exclude(arama_sonucu="")
            .annotate(sonraki_yanit=Subquery(sonraki_yanit, output_field=DateTimeField()))
            .values("zaman", "arama_sonucu", "sonraki_yanit", "basvuru__kaynak", "basvuru__sorumlu_id")
        )

    randevular = Randevu.objects.filter(
        zaman__gte=bas, zaman__lt=bit, durum__in=(Randevu.Durum.GELDI, Randevu.Durum.GELMEDI)
    )
    if filtre.sube:
        randevular = randevular.filter(sube=filtre.sube)
    if filtre.kanal:
        randevular = randevular.filter(basvuru__kanal=filtre.kanal)

    return Kayitlar(
        [_basvuru_kaydi(b) for b in basvurular],
        [
            _AramaKaydi(
                zaman=a["zaman"],
                kacti=a["arama_sonucu"] == Temas.AramaSonucu.KACTI,
                geri_donus=(a["sonraki_yanit"] - a["zaman"]) if a["sonraki_yanit"] else None,
                kaynak=a["basvuru__kaynak"] or "",
                sorumlu_id=a["basvuru__sorumlu_id"],
            )
            for a in aramalar
        ],
        [
            _RandevuKaydi(zaman=r["zaman"], geldi=r["durum"] == Randevu.Durum.GELDI, kaynak=r["basvuru__kaynak"],
                          veren_id=r["veren_id"])
            for r in randevular.values("zaman", "durum", "basvuru__kaynak", "veren_id")
        ],
        filtre.aramalara_uygulanir,
    )


# --- Ölçütler ---


@dataclass(frozen=True)
class Gosterge:
    kod: str
    ad: str
    birim: str  # "dk" ya da "%"
    dusuk_iyi: bool = False
    hedefli: bool = False


GOSTERGELER = [
    Gosterge("ilk_donus", "İlk dönüş (medyan)", "dk", dusuk_iyi=True),
    Gosterge("bes_dk", "5 dk içinde dönüş", "%", hedefli=True),
    Gosterge("donusme", "Randevuya dönüşme", "%"),
    Gosterge("kacan_oran", "Kaçan arama oranı", "%", dusuk_iyi=True),
    Gosterge("on_bes_dk", "Kaçan aramaya 15 dk içinde dönüş", "%", hedefli=True),
    Gosterge("gelme", "Randevuya gelme", "%"),
]
GOSTERGE = {g.kod: g for g in GOSTERGELER}


def _oran(pay, payda):
    return 100 * pay / payda if payda else None


def _hedefte_mi(sure, baslangic, hedef, simdi):
    """True / False; yanıt yok ve hedef henüz geçmediyse None (sayılmaz). Süre yalnızca mesai içinde işler."""
    son = mesai.hedef(baslangic, hedef)
    if sure is not None:
        return baslangic + sure <= son
    return False if simdi > son else None


def olc(kayitlar: Kayitlar, simdi, temsilci_id=None, kaynak=None) -> dict:
    """Göstergeler ve Başvuru sayısı. temsilci_id / kaynak verilirse her ölçüt kendi sahibine göre süzülür."""
    bs, ars, rs = kayitlar.basvurular, kayitlar.aramalar, kayitlar.randevular
    if kaynak is not None:
        bs = [b for b in bs if b.kaynak == kaynak]
        ars = [a for a in ars if a.kaynak == kaynak]
        rs = [r for r in rs if r.kaynak == kaynak]

    sahipli = bs if temsilci_id is None else [b for b in bs if b.sorumlu_id == temsilci_id]
    gelenli = [b for b in bs if b.ilk_gelen]
    if temsilci_id is None:
        donenler, bekleyenler = gelenli, gelenli
    else:
        donenler = [b for b in gelenli if b.donen_id == temsilci_id]
        bekleyenler = donenler + [b for b in gelenli if b.ilk_donus is None and b.sorumlu_id == temsilci_id]
    sureler = [b.ilk_donus.total_seconds() / 60 for b in donenler if b.ilk_donus is not None]
    bes = [_hedefte_mi(b.ilk_donus, b.ilk_gelen, gk.ILK_DONUS_HEDEFI, simdi) for b in bekleyenler]
    bes = [x for x in bes if x is not None]

    kacanlar = [a for a in ars if a.kacti]
    if temsilci_id is not None:
        kacanlar = [a for a in kacanlar if a.sorumlu_id == temsilci_id]
        rs = [r for r in rs if r.veren_id == temsilci_id]
    on_bes = [_hedefte_mi(a.geri_donus, a.zaman, gk.KACAN_ARAMA_HEDEFI, simdi) for a in kacanlar]
    on_bes = [x for x in on_bes if x is not None]

    aramalar_var = kayitlar.aramalar_uygulanir
    return {
        "basvuru": len(sahipli),
        "ilk_donus": statistics.median(sureler) if sureler else None,
        "bes_dk": _oran(sum(bes), len(bes)),
        "donusme": _oran(sum(b.randevu for b in sahipli), len(sahipli)),
        "kacan_oran": _oran(sum(a.kacti for a in ars), len(ars)) if aramalar_var and temsilci_id is None else None,
        "on_bes_dk": _oran(sum(on_bes), len(on_bes)) if aramalar_var else None,
        "gelme": _oran(sum(r.geldi for r in rs), len(rs)),
    }


def bicimle(kod, deger):
    if deger is None:
        return "—"
    if GOSTERGE[kod].birim == "dk":
        return f"{deger:.1f} dk".replace(".", ",")
    return f"%{deger:.0f}"


def renk(kod, deger, ekip=None):
    """"iyi" / "orta" / "kotu" / "" — hedefliler sabit eşikle, diğerleri ekip değerine göre."""
    if deger is None:
        return ""
    g = GOSTERGE[kod]
    if g.hedefli:
        return "iyi" if deger >= HEDEF_ESIKLERI[0] else "orta" if deger >= HEDEF_ESIKLERI[1] else "kotu"
    if not ekip:
        return ""
    if g.dusuk_iyi:
        oran = ekip / deger if deger else 1
    else:
        oran = deger / ekip
    return "" if oran >= 0.9 else "orta" if oran >= 0.75 else "kotu"


def fark(kod, simdiki, onceki):
    """Önceki döneme göre fark: (metin, "iyi"/"kotu"/"") ya da None."""
    if simdiki is None or onceki is None:
        return None
    g = GOSTERGE[kod]
    d = simdiki - onceki
    esik = 0.1 if g.birim == "dk" else 0.5
    if abs(d) < esik:
        return ("≈ önceki dönem", "")
    miktar = f"{abs(d):.1f} dk".replace(".", ",") if g.birim == "dk" else f"{abs(d):.0f} puan"
    iyi = d < 0 if g.dusuk_iyi else d > 0
    return (f"{'▲' if d > 0 else '▼'} {miktar}", "iyi" if iyi else "kotu")


def cizgi(degerler, en=120, boy=28):
    """Günlük eğilim için SVG polyline noktaları; iki değerden azsa boş."""
    dolu = [v for v in degerler if v is not None]
    if len(dolu) < 2:
        return ""
    enb, enk = max(dolu), min(dolu)
    aralik = (enb - enk) or 1
    son = max(len(degerler) - 1, 1)
    return " ".join(
        f"{i / son * en:.1f},{boy - 2 - (v - enk) / aralik * (boy - 4):.1f}" for i, v in enumerate(degerler) if v is not None
    )


# --- Pano ---


@dataclass
class Kart:
    gosterge: Gosterge
    deger: str
    renk: str
    fark: tuple | None
    cizgi: str
    not_: str = ""


@dataclass
class Satir:
    ad: str
    olcu: dict
    hucreler: list  # (biçimli değer, renk)
    temsilci: Kullanici | None = None
    acik_is: int = 0


TABLO_SUTUNLARI = ["ilk_donus", "bes_dk", "donusme", "gelme"]
TEMSILCI_SUTUNLARI = TABLO_SUTUNLARI + ["on_bes_dk"]


def _satir(ad, olcu, ekip, sutunlar, **kw):
    return Satir(ad, olcu, [(bicimle(k, olcu[k]), renk(k, olcu[k], ekip[k])) for k in sutunlar], **kw)


def _kartlar(filtre, kayitlar, donem, onceki, simdi):
    tid = filtre.temsilci.pk if filtre.temsilci else None
    bu = olc(kayitlar.donemde(donem), simdi, tid)
    once = olc(kayitlar.donemde(onceki), simdi, tid)
    gun_sayisi = max(filtre.gun, SPARK_EN_AZ_GUN)
    bugun = timezone.localtime(simdi).date()
    gunluk = []
    for i in range(gun_sayisi - 1, -1, -1):
        bas = _gun_basi(bugun - timedelta(days=i))
        gunluk.append(olc(kayitlar.donemde(Donem(bas, min(bas + timedelta(days=1), simdi))), simdi, tid))

    kartlar = []
    for g in GOSTERGELER:
        not_ = ""
        if g.kod in ("kacan_oran", "on_bes_dk"):
            if not filtre.aramalara_uygulanir:
                not_ = "Seçili kanalda arama yok."
            elif filtre.sube:
                not_ = "Arama verisinde Şube yok: Şube filtresi uygulanmadı."
            if g.kod == "kacan_oran" and filtre.temsilci:
                not_ = "Kaçan arama bir Temsilciye bağlanmaz."
        kartlar.append(
            Kart(g, bicimle(g.kod, bu[g.kod]), renk(g.kod, bu[g.kod]), fark(g.kod, bu[g.kod], once[g.kod]),
                 cizgi([o[g.kod] for o in gunluk]), not_)
        )
    return bu, kartlar


def _huni(kayitlar, filtre):
    bs = kayitlar.basvurular
    if filtre.temsilci:
        bs = [b for b in bs if b.sorumlu_id == filtre.temsilci.pk]
    adimlar = [
        ("Başvuru", len(bs)),
        ("Ulaşıldı", sum(b.ulasildi for b in bs)),
        ("Randevu verildi", sum(b.randevu for b in bs)),
        ("Geldi", sum(b.geldi for b in bs)),
    ]
    ilk = adimlar[0][1] or 1
    return [
        {
            "ad": ad,
            "sayi": sayi,
            "genislik": f"{max(sayi / ilk * 100, 2):.0f}",
            "gecis": _oran(sayi, adimlar[i - 1][1]) if i else None,
        }
        for i, (ad, sayi) in enumerate(adimlar)
    ]


def _kampanya_tablosu(kayitlar, ekip, filtre, simdi):
    tid = filtre.temsilci.pk if filtre.temsilci else None
    kaynaklar = sorted({b.kaynak for b in kayitlar.basvurular}, key=lambda k: (k == "", k))
    satirlar = []
    for k in kaynaklar:
        olcu = olc(kayitlar, simdi, temsilci_id=tid, kaynak=k)
        satirlar.append(_satir(k or ORGANIK, olcu, ekip, TABLO_SUTUNLARI))
    return sorted(satirlar, key=lambda s: -s.olcu["basvuru"])


def _temsilci_tablosu(kayitlar, ekip, filtre, simdi):
    temsilciler = Temsilci.objects.filter(is_active=True).annotate(
        acik_is=Count("basvurular", filter=~Q(basvurular__asama__in=Basvuru.KAPALI_ASAMALAR))
    ).order_by("first_name", "username")
    if filtre.temsilci:
        temsilciler = temsilciler.filter(pk=filtre.temsilci.pk)
    return [
        _satir(str(t), olc(kayitlar, simdi, temsilci_id=t.pk), ekip, TEMSILCI_SUTUNLARI, temsilci=t, acik_is=t.acik_is)
        for t in temsilciler
    ]


def _bekleyen_kapsami(filtre):
    acik = Basvuru.objects.acik().select_related("kisi", "sorumlu")
    if filtre.sube:
        acik = acik.filter(tercih_sube=filtre.sube)
    if filtre.kanal:
        acik = acik.filter(kanal=filtre.kanal)
    if filtre.temsilci:
        acik = acik.filter(sorumlu=filtre.temsilci)
    return acik


def bekleyenler(filtre, simdi, en_fazla=20):
    """Aşamada bekleyenler: dönemden bağımsız, anlık. (başlık, ciddiyet, sayı, ilk en_fazla kayıt) listesi."""
    acik = _bekleyen_kapsami(filtre)
    takip = acik.filter(asama=Asama.ULASILDI, takip_tarihi__lt=simdi).order_by("takip_tarihi")
    isaretsiz_randevu = (
        Randevu.objects.filter(durum=Randevu.Durum.VERILDI, basvuru__in=acik)
        .annotate(bitis_zamani=ExpressionWrapper(F("zaman") + F("sure"), output_field=DateTimeField()))
        .filter(bitis_zamani__lt=simdi)
        .select_related("basvuru__kisi", "basvuru__sorumlu", "sube")
        .order_by("zaman")
    )
    yeni = acik.filter(asama=Asama.YENI, acilis__lt=simdi - YENI_BEKLEME).order_by("acilis")
    son_ilerleme = Coalesce(Max("olaylar__zaman", filter=Q(olaylar__tur=Olay.Tur.ASAMA)), F("acilis"))
    zaman_asimi = (
        acik.annotate(son_ilerleme=son_ilerleme)
        .filter(son_ilerleme__lt=simdi - (ZAMAN_ASIMI - ZAMAN_ASIMI_UYARISI))
        .order_by("son_ilerleme")
    )

    def kalan_gun(b):
        return max((b.son_ilerleme + ZAMAN_ASIMI - simdi).days, 0)

    gruplar = [
        ("Takip tarihi geçmiş (Ulaşıldı)", "kotu", takip,
         lambda b: (b.kisi, b.sorumlu, f"takip {timezone.localtime(b.takip_tarihi):%d.%m %H:%M}")),
        ("Randevusu geçmiş, geldi / gelmedi işaretlenmemiş", "kotu", isaretsiz_randevu,
         lambda r: (r.basvuru.kisi, r.basvuru.sorumlu, f"{timezone.localtime(r.zaman):%d.%m %H:%M} · {r.sube}")),
        ('1 günden uzun süredir "Yeni"', "orta", yeni,
         lambda b: (b.kisi, b.sorumlu, f"açılış {timezone.localtime(b.acilis):%d.%m %H:%M}")),
        ("30 günlük zaman aşımına 9 günden az kalan", "orta", zaman_asimi,
         lambda b: (b.kisi, b.sorumlu, f"{kalan_gun(b)} gün kaldı")),
    ]
    return [
        {"baslik": baslik, "ciddiyet": ciddiyet, "sayi": qs.count(), "kayitlar": [satir(x) for x in qs[:en_fazla]]}
        for baslik, ciddiyet, qs, satir in gruplar
    ]


def sure_metni(sure):
    """timedelta → "12 dk", "2 sa 5 dk", "3 gün"."""
    dakika = int(sure.total_seconds() // 60)
    if dakika < 60:
        return f"{dakika} dk"
    if dakika < 24 * 60:
        return f"{dakika // 60} sa {dakika % 60} dk"
    return f"{dakika // (24 * 60)} gün"


def simdi_bandi(simdi):
    """Filtreden bağımsız anlık durum: Temsilci durumları, ortak kuyruk, geciken işler, giriş yapmayanlar."""
    temsilciler = list(
        Temsilci.objects.filter(is_active=True)
        .annotate(acik_is=Count("basvurular", filter=~Q(basvurular__asama__in=Basvuru.KAPALI_ASAMALAR)))
        .order_by("first_name", "username")
    )
    durumlar = {kod: sum(t.durum == kod for t in temsilciler) for kod in Kullanici.Durum.values}
    gecikenler = list(gk.geciken_isler(simdi)[:50])
    return {
        "musait": durumlar[Kullanici.Durum.MUSAIT],
        "molada": durumlar[Kullanici.Durum.MOLADA],
        "cevrimdisi": durumlar[Kullanici.Durum.CEVRIMDISI],
        "ortak_kuyruk": Basvuru.objects.acik().filter(sorumlu__isnull=True).count(),
        "gecikenler": [(b, sure_metni(simdi - b.hedef)) for b in gecikenler],
        "musait_temsilciler": [t for t in temsilciler if t.durum == Kullanici.Durum.MUSAIT],
        "giris_yapmayanlar": [t for t in temsilciler if t.durum == Kullanici.Durum.CEVRIMDISI and t.acik_is],
    }


def devir_isleri(temsilci, simdi):
    """Devir panelinde listelenen açık işler; bugünün işleri (yanıt bekleyen ya da takibi bugün) önceden seçili."""
    gun_sonu = _gun_basi(timezone.localtime(simdi).date() + timedelta(days=1))
    isler = sorted(
        gk.isaretli(Basvuru.objects.acik().filter(sorumlu=temsilci).order_by(F("takip_tarihi").asc(nulls_last=True))),
        key=lambda b: (b.hedef is None, b.hedef or simdi),
    )
    return [(b, b.hedef is not None or (b.takip_tarihi is not None and b.takip_tarihi < gun_sonu)) for b in isler]


def pano(filtre: Filtre, simdi=None) -> dict:
    simdi = simdi or timezone.now()
    donem, onceki = donemler(filtre.gun, simdi)
    spark_bas = _gun_basi(timezone.localtime(simdi).date() - timedelta(days=SPARK_EN_AZ_GUN - 1))
    kayitlar = kayitlari_yukle(filtre, min(onceki.bas, spark_bas), simdi)
    bu_donem = kayitlar.donemde(donem)
    ekip, kartlar = _kartlar(filtre, kayitlar, donem, onceki, simdi)
    return {
        "donem": donem,
        "kartlar": kartlar,
        "huni": _huni(bu_donem, filtre),
        "bekleyenler": bekleyenler(filtre, simdi),
        "kampanyalar": _kampanya_tablosu(bu_donem, ekip, filtre, simdi),
        "temsilciler": _temsilci_tablosu(bu_donem, ekip, filtre, simdi),
        "ekip": _satir("Ekip", ekip, {k: None for k in ekip}, TEMSILCI_SUTUNLARI),
    }
