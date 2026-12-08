# Randevu programı: hazır ürün mü, CRM içinde modül mü?

Kaynak issue: #5. Araştırma tarihi: 2026-12-08.

## Kısa cevap

**İlk ay için CRM içinde basit bir Randevu modülü yazılsın** (Şube, doktor, tarih-saat, süre, durum). Hazır bir klinik yazılımına API ile bağlanmak bir ayda gerçekçi değil:
Türkiye'de taranan klinik yazılımlarının hiçbirinde herkese açık, kendin kaydol-kullan bir randevu API dokümantasyonu bulunamadı. Bulunan tek belgelenmiş API (Docplanner / DoktorTakvimi) yalnızca yazılım firmalarına açık ve onay süreci gerektiriyor.
Modül, ileride bir HBYS/klinik yazılımına geçişi kolaylaştıracak şekilde dar tutulmalı. Ayrıca SBYS mevzuatı açısından hukuki teyit alınmalı (aşağıda "Riskler").

## Bulgular

### 1. Docplanner / DoktorTakvimi API'si: var ama bize göre değil

- Docplanner Integrations API "yalnızca tıbbi yazılım sağlayıcılarına açık" ve her müşteri yalnızca tek tek yetkilendirilmiş kaynaklara erişebiliyor. Kaynak: <https://integrations.docplanner.com/guide/>
- API, doktor randevu slotlarını ve rezervasyonları eşitlemek için. Türkiye, `doktortakvimi.com` locale'i olarak destekleniyor. GET isteklerinde saatte 8000 istek sınırı var. Kaynak: <https://integrations.docplanner.com/guide/> (ve aynı sitedeki kaynak/takvim sayfaları)
- Entegrasyon süreci şöyle: sandbox talebi, Docplanner uzmanıyla kick-off, ortak kabul testi ("tüm zorunlu metotları uygulamamış entegrasyonlar onaylanmaz"), klinik onayı ve aktivasyon. Zorunlu akışlar: tüm kaynakların eşlenmesi, tüm rezervasyonların iki yönlü eşitlenmesi ve doktor takviminin gerçek zamanlı güncellenmesi. Docplanner PUSH uç noktasını 5 dakikada bir yokluyor. Kaynak: <https://integrations.docplanner.com/guide/integration-process.html>
- **Sonuç:** Bu API, klinik tarafındaki bir HBYS'nin DoktorTakvimi'ne bağlanması için tasarlanmış. Bir çağrı merkezi CRM'inin randevu motoru olarak kullanılmak için değil. Kabul süreci de tek kişilik bir ekip için bir ayı aşar.

### 2. Türk klinik yazılımları: API'ler belgelenmemiş, fiyatlar açık değil

| Ürün | Randevu / takvim | SMS hatırlatma | Çoklu şube | API | Fiyat | Kaynak |
|---|---|---|---|---|---|---|
| Bulut Klinik (BK Doktor) | Var ("çalışma programı ve muayene sürelerine göre") | Var (SMS/e-posta) | Sayfada yok | "Entegrasyonlar" bölümü var (e-fatura vb.), açık API yok | Sayfada yok; bir arama özetinde 12.600 ₺/yıl lisans geçiyor, doğrulanmadı | <https://bulutklinik.com/for-doctors/features> |
| Doktor365 ("Sağlık CRM Sistemi") | Randevu durumu listeleme/güncelleme | Doğrulanamadı | Doğrulanamadı | Make.com'da topluluk eklentisi var: Lead oluştur/getir/güncelle, randevu durumu listele/güncelle. **Randevu oluşturma modülü yok**, API dokümanı yayınlanmamış | Sitede yok | <https://apps.make.com/doktor365-mqhrm8>, <https://www.doktor365.com.tr/> |
| HelloClinic | Var | Plana dahil SMS kredisi (ikincil kaynak) | Var (ikincil kaynak) | Capterra'da "API" yazıyor, kapsamı belirsiz | "Satıcıyla görüşün" | <https://www.capterra.com/p/10033676/HelloClinic/> |

- Hiçbirinde herkese açık bir REST dokümantasyonu (randevu oluşturma/okuma uç noktaları, kimlik doğrulama) bulunamadı. API'ye erişmek için satış görüşmesi gerekiyor.
- Yabancı genel araçlar (Cal.com, Calendly, Carepatron vb.) Şube/doktor/çağrı merkezi akışına uymuyor. Ayrıca veriyi yurt dışında tutuyorlar, bu da KVKK açısından ek yük getiriyor. Cal.com'un ekip/round-robin özellikleri ticari lisans gerektiriyor. Kaynak: Cal.com GitHub README ve dokümanları, <https://cal.com/docs/llms.txt>

### 3. Mevzuat: SBYS Yönetmeliği

Sağlık Bilgi Yönetim Sistemleri Hakkında Yönetmelik (RG 25.08.2022/31934, son değişiklik RG 03.07.2026/33299). Kaynak: <https://www.lexpera.com.tr/mevzuat/yonetmelikler/saglik-bilgi-yonetim-sistemleri-hakkinda-yonetmelik-1>

- md. 4(1)(l): "Sağlık hizmeti sunucusu" tanımına özel hukuk tüzel kişileri de giriyor, yani poliklinik kapsamda.
- md. 4(1)(n): SBYS, sağlık hizmeti sunucularının "klinik, idari ya da yönetimsel amaçlarla" kullandığı yazılım olarak tanımlanıyor.
- md. 5(1)(b): SBYS sağlayıcısının sağlık hizmeti sunucularında faaliyet gösterebilmesi için KTS'de kayıtlı olması gerekiyor. md. 6(3) bunun için ISO/IEC 27001 ve SPICE/CMMI belgesi istiyor.
- md. 5(1)(c): Veriler "oluştuğu anda" doğru şekilde Bakanlığa gönderilmeli.
- md. 16(2): Sağlık verisi yalnızca kurumun kendi ortamında, Bakanlık merkezi sistemlerinde veya Genel Müdürlükçe onaylı ortamlarda tutulabiliyor.
- Yönetmelik, poliklinik için SBYS kullanımını açıkça zorunlu kılan bir hüküm içermiyor. Ancak muayene/e-Nabız gönderimi zaten KTS kayıtlı bir HBYS üzerinden yürüyor (Bakanlık e-Nabız kılavuzları).

**Yorum (hukuki teyit gerekir):** CRM'deki randevu modülü yalnızca çağrı merkezinin "ne zaman, hangi Şube, hangi doktor" kaydını tutarsa idari bir araç olur. Klinik veri (şikâyet, tanı, muayene notu) tutmamalı. Buna rağmen "idari amaçlı yazılım" tanımı geniş. Modülün SBYS sayılıp sayılmayacağı ve md. 16(2) kapsamında barındırma yeri KVKK/sağlık hukuku danışmanına sorulmalı.

### 4. Hatırlatma mesajları

- Ticari İletişim ve Ticari Elektronik İletiler Hakkında Yönetmelik md. 6(2): Devam eden ilişkiye dair "bilgi güncelleme … veya benzeri durumlara ilişkin bildirimler" için onay gerekmiyor. Randevu hatırlatması burada açıkça sayılmıyor, ama yaygın yorum bu kapsamda olduğu yönünde. Mesaja kampanya eklenirse ticari ileti sayılır ve İYS onayı gerekir. Kaynak: <https://www.lexpera.com.tr/mevzuat/yonetmelikler/ticari-iletisim-ve-ticari-elektronik-iletiler-hakkinda-yonetmelik>
- Hatırlatma için SMS sağlayıcıları (ör. Netgsm) API sunuyor: <https://www.netgsm.com.tr/dokuman/>. Alternatif olarak WhatsApp Business API'deki "utility" şablonları kullanılabilir (bkz. WhatsApp ticket'ı). Hatırlatma ilk ay için zorunlu değil, ikinci faza bırakılabilir.

## Öneri: CRM içi Randevu modülü (MVP)

Asgari model:

- `Sube` (ad, aktif). Şube sayısı artacağı için tablo olarak tutulmalı.
- `Doktor` (ad, Şube(ler), aktif)
- `Randevu` (Aday FK, Şube FK, Doktor FK, başlangıç, süre, durum: `verildi / geldi / gelmedi / iptal`, oluşturan temsilci, oluşturma zamanı)
- Aday aşamasıyla bağlantı: Randevu oluşturulunca Aday → "Randevu verildi". Durum `geldi` olunca Aday → "Geldi", yani Hasta.
- Çakışma kontrolü: aynı doktora aynı saatte ikinci randevu verilmesin (DB constraint + form doğrulaması).
- Şube ekranı: Şube resepsiyonu günün listesini görür ve "geldi / gelmedi" işaretler. "Geldi" verisinin kaynağı burasıdır.
- Django admin ve basit bir günlük/haftalık liste yeterli. Sürükle-bırak takvim (ör. FullCalendar) ikinci faza kalabilir.
- Klinik veri tutulmamalı.

Tahmini emek: Django'da birkaç günlük iş. Bu da bir aylık plana sığar.

## Riskler

1. **SBYS/KTS mevzuatı:** Randevu modülü SBYS tanımına girerse KTS kaydı gerekebilir. Bu, hukuki teyit gerektiren açık bir soru.
2. **Çift kayıt:** Poliklinik ileride bir HBYS alırsa randevular iki yerde tutulur. Modülün dar tutulması ve dışa aktarım (CSV/API) olması geçişi kolaylaştırır.
3. **"Geldi" verisinin güvenilirliği:** Şube resepsiyonu işaretlemezse dönüşüm ölçülemez. Şubelerde günlük işaretleme bir süreç kuralı olmalı.
4. **KVKK:** Aday + doktor/branş bilgisi dolaylı sağlık verisi sayılabilir. Erişim yetkilendirmesi, loglama ve barındırma yeri (yurt içi) gözetilmeli.
5. **Doğrulanmamış bilgiler:** Türk ürünlerinin fiyatları ve API kapsamı satış görüşmesiyle teyit edilmedi. Hazır ürün seçeneği yeniden değerlendirilecekse Bulut Klinik, Doktor365 ve HelloClinic'ten "randevu oluşturma/okuma API'si + çoklu Şube + fiyat" için yazılı teklif istenmeli.
