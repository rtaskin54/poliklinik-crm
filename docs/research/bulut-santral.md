# Bulut santral seçimi (Issue #2)

Araştırma tarihi: 2026-12-08. Kaynaklar satıcıların kendi sayfaları ve API belgeleridir; fiyatlar sık değişir, sipariş öncesi teyit edilmelidir.

## Soru

Türkiye'de 15 temsilcili tek merkezli **Çağrı Merkezi** için (günde ~500-700 **Aday**) hangi bulut santral seçilmeli? Kendi CRM'imiz santralin üstünde çalışacak; bir ayda devreye alınmalı; KVKK (sağlık verisi) zorunlu.

## Kısa cevap

**Verimor Bulut Santral + Müşteri Temsilcisi (MT) modülü + Görüşme Kaydı modülü.**

Gerekçe: Değerlendirilen satıcılar içinde CRM'e bağlanmak için gereken her şeyi (anlık çağrı olayı webhook'u, CDR API, kayda API ile erişim, CRM içine gömülebilen tarayıcı telefonu, kuyruk API'si) **herkese açık ve ayrıntılı** belgeleyen tek satıcı Verimor. Django ile bir ayda entegre etmek için en düşük belirsizlik bu. Fiyatı listede açık ve düşük; altyapısı Türkiye'de (İstanbul + Ankara).

Yedek seçenek: **Netgsm (Netsipp)**. API kapsamı benzer, kayıtları 12 aya kadar yurt içi Netgsm veri merkezinde saklama ürünü var (KVKK açısından artı), ama API belgesi daha dağınık (bir PHP paketi README'si üzerinden).

## Karşılaştırma

| Kriter | Verimor | Netgsm (Netsipp) | AloTech |
|---|---|---|---|
| Çağrı olayı webhook'u | Var: `ringing`, `answer`, `hangup`, `user_hangup` POST ile CRM URL'ine [V1] | Var: `Inbound_call`, `Outbound_call`, `Queue`, `Cdr` vb. senaryolar URL'e POST [N1] | "Açık API" deniyor, herkese açık belge bulunamadı [A1] |
| Webhook'ta cevaplandı/kaçtı/süre/kuyruk | `answered`, `duration`, `queue`, `queue_wait_duration`, `connected_user`, `recording_present` [V1] | Alan listesi README'de yok [N1] | Bilinmiyor |
| CDR API | `GET /cdrs` (filtre: `missed`, `queue`, `direction`, tarih ≤31 gün; alanlar `talk_duration`, `queue_wait_seconds`, `result`, `return_uuid`) [V2] | `gorusmeDetay` (tarih/numara/uniqueid ile, yanıtta `recording` URL) [N1] | Bilinmiyor |
| Kayda API ile erişim | `POST /recording_url/` → 1 saat geçerli URL, **dakikada 5 istek sınırı** [V3] | CDR yanıtındaki `recording` URL [N1] | Pakette "ses kaydı" var, API belgesi yok [A2] |
| Tarayıcı softphone | Web telefonu iframe olarak CRM'e gömülür (`oim.verimor.com.tr/webphone?token=...`, token 1 gün) [V4]; MT ekranı WebRTC [V5] | Webphone (çağrı merkezi yazılımında) [N3]; masaüstü/mobil softphone [N2] | Fiyat sayfasında belirtilmemiş [A2] |
| Kuyruk ve dağıtım | Kuyruk, dağıtım stratejileri, anlık kuyruk paneli, SLA, kuyruk istatistikleri [V6]; kuyruk/üye API'si [V7] | `kuyrukSorgula`, `kuyrukEkle`, `mola` API'leri [N1] | ACD [A1] |
| Numara taşıma | Sabit hat, 444, 0850 taşınabilir; süre taşıma işlemine bağlı [V6] | Taşınabilir, süre verilmemiş [N2] | Belirtilmemiş |
| Kayıtların yeri (KVKK) | Altyapı İstanbul + Ankara TIER III, aktif-aktif [V8]; kayıt platformda **3 ay**, sonrası için Google Drive veya FTP [V5] | "Türkiye'de Netgsm'e ait yedekli veri merkezi"; kayıt 3 ay, 12/24/36 ay yurt içi saklama ek hizmeti (810/ay) [N2] | KVKK sayfası verinin "Türkiye dışına aktarılabileceğini" söylüyor; yer belirtilmemiş [A3] |
| 15 temsilci aylık fiyat | Bkz. aşağıdaki hesap: ~2.000-6.200 ₺ + KDV + dakika ücretleri | Pro paket 998 (25 dahili, kayıt dahil) [N2]; çağrı merkezi yazılımı 1.040/kullanıcı/ay [N3] | 3.990 ₺/kullanıcı/ay (sesli + yazılı) → ~59.850 ₺/ay [A2] |
| Kurulum süresi | "Aynı gün içinde hazırlanır" (evrak onayı sonrası) [V6] | "Hemen kullanmaya başlarsınız" [N2] | "Proje kapsamına göre günler/haftalar" [A2] |

Santral.io için satıcıya ait fiyat ya da API belgesi bulunamadı; değerlendirme dışı bırakıldı.

## Verimor maliyet tahmini (15 temsilci, KDV hariç, aylık)

| Kalem | Tutar | Kaynak |
|---|---|---|
| MEDIUM paket (25 kullanıcı + 15 dış hat) | 819 ₺ | [V6] |
| Görüşme Kaydı modülü | 249 ₺ | [V5] |
| CRM Entegrasyonu modülü (webhook "Bildirilecek URL" bu bölümde ayarlanıyor) | 599 ₺ | [V5], [V1] |
| Müşteri Temsilcisi lisansı (min. 4) | 299 ₺ **veya** 15 × 299 = 4.485 ₺ | [V5] |
| **Toplam** | **~1.966 ₺ - ~6.152 ₺** | |

Notlar:
- MT lisansının 299 ₺'sinin lisans başına mı yoksa paket mi olduğu sayfada açık değil; Verimor'un başka bir sayfasında MT modülü 779 ₺/ay ve "4 adet MT lisansı içerir" olarak geçiyor. Satıştan yazılı teyit alınmalı.
- Konuşma dakika ücretleri (özellikle cep telefonuna giden geri aramalar) bu tabloya dahil değil.
- Mobil/masaüstü softphone gerekirse lisans başına yıllık 199 ₺ [V5]; tarayıcı telefonu yeterliyse gerekmez.

## Entegrasyon için önemli ayrıntılar (Verimor)

- **Olay akışı:** Santral her çağrı olayında CRM'in URL'ine form-POST atar. `hangup` olayı CDR yerine geçer; `answered=false` kaçan çağrıdır. `call_uuid` ile **Temas** kaydı eşleştirilir; `caller_id_number` ile **Aday** bulunur/oluşturulur. [V1]
- **Uzlaştırma:** Webhook kaçarsa `GET /cdrs` ile periyodik (ör. 15 dakikada bir) eşitleme yapılmalı; `missed=true` filtresi ve `return_uuid` (geri arandı mı) kaçan çağrı takibine doğrudan uyar. [V2]
- **Kayıt arşivi:** `recording_url` dakikada 5 istekle sınırlı. Günde ~700 gelen + geri aramalar için ~1.000 kayıt/gün bile bu sınırın (~7.200/gün) altında; ama kayıtlar bir kuyrukla yavaşça çekilmeli. [V3]
- **Ekran:** Web telefonu iframe'i CRM sayfasına gömülür; her dahiliye bir "personel hesabı" tanımlanmalı, token her gün yenilenmeli. [V4]
- **Kimlik doğrulama:** Tüm API'ler tek bir `key` parametresiyle çalışıyor (santral ayarlarından). Bu anahtar ortam değişkeninde tutulmalı, depoya girmemeli. [V2]

## Açık riskler

1. **KVKK - kayıt saklama:** Platform kayıtları yalnızca 3 ay tutuyor. Uzun saklama için önerilen Google Drive yurt dışında barındırılır → sağlık verisinin yurt dışına aktarımı sorunu. Bunun yerine kayıtlar API ile çekilip **Türkiye'deki kendi sunucumuzda/yurt içi depolamada** şifreli saklanmalı (veya FTP hedefi yurt içinde olmalı). Saklama süresi hukukçuyla belirlenmeli.
2. **Veri işleyen sözleşmesi:** Verimor'un KVKK veri işleyen taahhüdü/DPA'sı ve veri merkezlerinin tam konumu satıcıdan yazılı alınmalı; herkese açık sayfalarda yalnızca "İstanbul ve Ankara TIER III" ifadesi var. [V8]
3. **Fiyat belirsizliği:** MT lisans birimi ve CRM Entegrasyonu modülünün webhook için zorunlu olup olmadığı teyit edilmeli.
4. **Numara taşıma süresi:** Hiçbir satıcı süre vermiyor; taşıma bir ayı aşarsa geçiş döneminde yeni numara + eski numaradan yönlendirme planlanmalı.
5. **Belge güncelliği:** Verimor API belgeleri GitHub'da; örnek yanıtlarda biçim hataları var (ör. `duration` "00:0:35"). Canlı yanıtla doğrulanmalı. [V2]
6. **Ölçek:** Şube sayısı arttıkça 25 kullanıcılık MEDIUM yetmezse LARGE (50 kullanıcı, 1.298 ₺) paketine geçilebilir. [V6]

## Kaynaklar

- [V1] Verimor API - Olay bildirimi: https://github.com/verimor/Bulutsantralim-API/blob/master/report_event.md
- [V2] Verimor API - CDR: https://github.com/verimor/Bulutsantralim-API/blob/master/cdrs.md
- [V3] Verimor API - Kayıt URL'i: https://github.com/verimor/Bulutsantralim-API/blob/master/recording.md
- [V4] Verimor API - Web telefonu iframe: https://github.com/verimor/Bulutsantralim-API/blob/master/webphone_iframe.md
- [V5] Verimor Ek Modüller (fiyatlar): https://www.verimor.com.tr/ek-moduller/
- [V6] Verimor Bulut Santral (paket fiyatları, kurulum, numara taşıma): https://www.verimor.com.tr/bulut-santral
- [V7] Verimor API dizini (kuyruk, temsilci durumu, çağrı başlatma): https://github.com/verimor/Bulutsantralim-API
- [V8] Verimor Coğrafi Yedeklilik: https://www.verimor.com.tr/makaleler/cografi-yedeklilik-high-availabilty-calismasi/
- [N1] Netgsm Netsantral PHP paketi (API yöntemleri, webhook senaryoları): https://packagist.org/packages/netgsm/netsantral
- [N2] Netgsm Netsipp fiyat ve özellikler: https://www.netgsm.com.tr/sanal-santral/netsipp
- [N3] Netgsm çağrı merkezi yazılımı fiyatı: https://www.netgsm.com.tr/fiyatlar/cagri-merkezi-yazilimi
- [A1] AloTech ana sayfa: https://alotech.com.tr/
- [A2] AloTech fiyatlandırma: https://alotech.com.tr/fiyatlandirma/
- [A3] AloTech GDPR/KVKK: https://alotech.com.tr/gdpr-kvkk/
