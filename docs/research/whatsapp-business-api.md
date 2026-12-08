# Araştırma: WhatsApp Business API sağlayıcısı ve numara geçişi

> Issue: #3 · Tarih: 2026-12-08 · Durum: araştırma notu (karar değil)
>
> Kaynak önceliği: Meta geliştirici dokümanları > BSP'nin kendi dokümanları > üçüncü taraf. Üçüncü taraf kaynağa dayanan her bilgi **[ikincil]** olarak işaretlendi.

## Kısa cevap

**Önerilen yol:** Coexistence (uygulama + API birlikte) destekleyen bir **BSP** üzerinden (ör. 360dialog), Embedded Signup ile **mevcut numarayı koruyarak** Cloud API'ye bağlanmak. CRM, BSP'nin webhook'larını alıp **Temas** olarak kaydeder; 15 kişilik **Çağrı Merkezi** CRM arayüzünden yazar. Meta işletme doğrulamasını **bugün** başlatmak gerekir (en fazla ~14 iş günü sürebilir ve günlük şablon limitini 250'den 2.000'e çıkarmanın en kolay yolu budur).

Meta Cloud API'yi doğrudan kullanmak teknik olarak mümkün. Ancak mevcut numarayı uygulamadan **silmeden** API'ye bağlamak (coexistence) için Solution Partner ya da Tech Provider olmak gerekiyor. Tek geliştiricinin bir ayda bunu yapması gerçekçi değil.

## 1. Doğrudan Meta Cloud API mı, BSP mi?

| Konu | Doğrudan Cloud API | BSP (ör. 360dialog) |
|---|---|---|
| Mevcut numarayı uygulamadan silmeden bağlama (coexistence) | Coexistence onboarding için "You must already be a Solution Partner or Tech Provider" şartı var [1] | BSP, Embedded Signup ile coexistence onboarding sunuyor [7] |
| Mevcut numarayı silip API'ye taşıma | "Numbers already in use with WhatsApp cannot be registered unless they are deleted first." [3] Bu durumda uygulamadaki sohbet geçmişi taşınmaz | Aynı kısıt geçerli |
| Platform ücreti | Yok; yalnızca Meta mesaj ücretleri | 360dialog: Regular 49 EUR / 59 USD aylık (numara başına), Premium 99 EUR, Scale 500 EUR. Meta ücretleri aynen yansıtılıyor; tek ek ücret, standart endpoint'ten gönderilen marketing şablonlarına %7 [8] |
| Twilio karşılaştırması | — | Twilio, Meta ücretine ek olarak **gelen ve giden her mesaj için 0,005 USD** alıyor [9]. Günde ~6.000 mesajda bu yaklaşık 900 USD/ay eder; sabit ücretli BSP daha ucuz |

Not: Türk BSP'leri için birincil kaynakla doğrulanmış bir karşılaştırma yapılmadı. Seçim kriterleri: coexistence desteği, Meta ücretine ek mesaj başı ücret olmaması, ham webhook erişimi (kendi CRM'imiz için) ve KVKK açısından sözleşme/veri işleme şartları.

## 2. Mevcut numara: coexistence (uygulama + API birlikte)

Kaynaklar: Meta [1], 360dialog [7].

- **Şartlar:** WhatsApp Business uygulaması 2.24.17 veya üstü olmalı [1]. Hesap en az 7 gün aktif olmalı (30 gün önerilir). Numara Meta Business Suite gelen kutusuna veya Business AI'ya bağlı olmamalı. Bağlı bir Instagram hesabı veya Facebook sayfası bazı durumlarda onboarding'i engelleyebilir [7].
- **Taşınanlar:** WhatsApp numarası olan tüm kişiler ve son 6 ay içindeki 1:1 sohbetler taşınabilir (gruplar hariç). Geçmiş senkronizasyonu için onboarding'den sonra **24 saat** süre var ve senkronizasyon yalnızca bir kez yapılabilir [1].
- **Webhook'lar:** Uygulamadan gönderilen mesajlar `smb_message_echoes`, sohbet geçmişi `history`, kişiler `smb_app_state_sync` ile gelir. Uygulamadan gönderilen mesajlar da CRM'e düşer, yani Temas kaybı olmaz [1].
- **Kısıtlar:**
  - 20 mesaj/saniye sabit hız (bizim hacmimiz için yeterli) [1].
  - Uygulamada kaybolan mesajlar, tek seferlik görüntüleme ve canlı konum kapanır. Yayın listeleri salt okunur olur [1].
  - Onboarding sonrası tüm bağlı cihazların bağlantısı kesilir. En fazla 4 bağlı cihaz yeniden eklenebilir; **WhatsApp for Windows desteklenmiyor** [1].
  - Uygulama en az **13 günde bir** açılmalı. Meta'ya göre ana cihaz ~14 gün etkin olmazsa bağlantı kopar [1][7].
  - Coexistence numarasında **Calling API desteklenmiyor** [1][7]. Resmi işletme rozeti de (OBA) desteklenmiyor [7].
- **Ücret:** Uygulamadan gönderilen mesajlar ücretsiz kalır. API'den gönderilenler Cloud API fiyatlarına tabidir [1].
- **Çıkış:** Bağlantı uygulamadaki Ayarlar > Hesap > Business Platform > Disconnect üzerinden kesilir. Coexistence numarası Deregister API ile kaldırılamaz [1].

## 3. Meta işletme doğrulaması

- **Adımlar:** Meta Business Suite'te Güvenlik Merkezi'nden doğrulama başlatılır, işletme bilgileri seçilir ve SMS, arama ya da e-postayla gelen kod girilir. E-posta adresi web sitesi alan adından olmalı veya alan adı önceden doğrulanmış olmalı. Ardından yasal unvan belgesi (ticaret sicil, vergi levhası vb.) ve adres veya telefon belgesi (fatura, banka ekstresi) yüklenir. Belgeleri yalnızca işletmenin yetkilisi yükleyebilir; BSP yükleyemez [10].
- **Süre:** "up to 14 business days" [10]. Meta topluluk forumunda haftalarca takılan başvurular bildiriliyor **[ikincil]** [11].
- **Neden önemli?** Yeni bir işletme portföyünün günlük limiti, müşteri hizmetleri penceresi dışında 24 saatte **250 benzersiz kişi**. Doğrulama, 2.000'e çıkmanın yollarından biri. Onaylanırsa limit hemen yükselir. Sonrasında 10K, 100K ve sınırsız seviyelere otomatik geçilir (kalite yüksek olmalı ve son 7 günde limitin en az yarısı kullanılmış olmalı; artış 6 saat içinde gelir) [4]. Doğrulama ayrıca kayıtlı numara sınırını 2'den 20'ye çıkarır [3].
- **Bizim için etkisi:** Günde 500-700 Aday var. Form veya reklamdan gelip WhatsApp'tan **ilk mesajı bizim attığımız** Adaylar şablon mesaj gerektirir ve 250 limitine takılır. Bu yüzden doğrulama kritik yolda.

## 4. 15 çalışanın aynı numaradan yazışması

- Cloud API tek numara için tek bir API uç noktasıdır. Meta'nın temsilci kavramı yok. Çok temsilcili gelen kutusunu, atamayı ve devri bizim CRM'imiz yapar. Webhook'a düşen her mesaj CRM'de bir Temas'a bağlanır ve bir temsilciye atanır [2][6].
- Coexistence'ta telefon/uygulama tarafı en fazla 4 bağlı cihazla sınırlı [1]. Bu yüzden 15 kişi uygulamadan değil **CRM'den** yazmalı. Uygulama yalnızca yedek ve "13 günde bir aç" ihtiyacı için kalmalı.
- **Hız:** Coexistence'ta 20 mps; normalde 80 mps. Aynı kullanıcıya 6 saniyede 1 mesaj gönderilebilir, kısa süreli 45 mesajlık patlamaya izin var [1][2].

## 5. Webhook'lar ve medya

- Gelen her mesaj ve giden mesaj durumları (gönderildi, iletildi, okundu, başarısız) JSON webhook ile gelir [2].
- **Medya limitleri:** görsel 5 MB (JPEG/PNG), video 16 MB (MP4/3GP, H.264), ses 16 MB, doküman 100 MB, sticker 100/500 KB [5].
- **Gelen medya:** Webhook'ta medya ID gelir. İndirme URL'si **5 dakika** geçerlidir. Webhook'tan gelen medya ID'leri **7 gün** sonra geçersiz olur [5]. Bu yüzden CRM medyayı hemen indirip kendi (KVKK uyumlu) depolamasına koymalı.

## 6. 24 saat penceresi ve şablonlar

- Kullanıcı yazdığında veya aradığında 24 saatlik müşteri hizmetleri penceresi açılır. Şablon dışı (serbest) mesajlar yalnızca pencere açıkken gönderilebilir. Pencere dışında yalnızca onaylı şablonlar gönderilebilir (marketing, utility, authentication) [6].
- Click-to-WhatsApp reklamı veya Facebook sayfası CTA'sından gelen konuşmalarda "free entry point" penceresi açılır. Meta'nın güncel sayfasına göre bu pencere "may remain open for up to 7 days". Bu sürede marketing, utility, authentication ve service mesajları ücretsizdir [6]. Adaylar reklamdan geliyorsa bu ciddi tasarruf sağlar.

## 7. Türkiye fiyatlandırması

- Ücretlendirme **mesaj başına** yapılır ve yalnızca iletilen işletme mesajları faturalanır. Kullanıcının bize yazdığı mesajlar ücretsizdir. Fiyat, alıcının ülkesine ve kategoriye göre değişir. Türkiye (+90) rate card'da ayrı bir pazar; Türkiye utility ve authentication fiyatları 1 Nisan 2026'da düşürüldü. Rate card'da TRY yok; USD veya EUR fatura edilir [6].
- **1 Ekim 2026 değişikliği:** Service mesajları (pencere içi serbest yanıtlar) ve pencere içi utility mesajları artık ücretli. Her numaraya ayda **1.000 ücretsiz service mesajı** veriliyor; kullanılmayan hak devretmiyor. Ödeme yöntemi tanımlı değilse service mesajlarının iletimi durdurulabilir [6].
- **Rakamlar [ikincil]:** Meta'nın rate card dosyalarına doğrudan erişilemedi. Üçüncü taraf tablolarında Türkiye için marketing ~0,011-0,0125 USD, utility/service ~0,0009-0,001 USD/mesaj görünüyor [12]. Sözleşmeden önce Meta rate card'ındaki Türkiye satırıyla doğrulanmalı.
- **Kaba tahmin [varsayım]:** Günde 600 Aday ve Aday başına ~10 giden mesaj, ayda ~180.000 service mesajı eder. ~0,001 USD'den bu ≈ 180 USD/ay olur. Marketing şablonları ayrıca ücretlenir.

## 8. WhatsApp aramaları (Calling API) — ikinci aşama için

- **Durum:** Cloud API'nin bir özelliği. Kullanıcının başlattığı aramalar, Cloud API'nin olduğu her yerde kullanılabilir. İşletmenin başlattığı aramalar ABD, Kanada, Mısır, Vietnam ve Nijerya hariç kullanılabilir. Türkiye dışlananlar arasında değil, ama sayfada açıkça adı da geçmiyor [13].
- **Şartlar:** Numara Cloud API'de olmalı, uygulamada değil. Günlük mesaj limiti en az 2.000 olmalı. `calls` webhook'una abone olunmalı [13]. **Coexistence numarasında çalışmıyor** [1][7]. Yani aramalar için ya ikinci bir saf API numarası gerekir ya da ileride coexistence'tan çıkılır.
- **SIP:** Desteklenir. "Any compatible SIP server" ile, yani satın alınacak bulut santrale SIP üzerinden bağlanabilir. Temsilci yönlendirme ve transfer bizim veya santralin işidir; Meta'nın bu konuda yerleşik desteği yok [14].
- **Ücret:** Kullanıcının başlattığı aramalar ücretsiz. İşletmenin başlattığı aramalar 6 saniyelik dilimlerle, aranan ülkeye göre ücretlenir [15].
- **Kayıt:** **Mümkün.** Arama bazında `recording` nesnesiyle etkinleştirilir. Kayıt başlamadan iki tarafa amacı belirten bir sesli anons çalar. Kayıt `call_recording_available` webhook'u ile OGG/Opus olarak gelir, URL 5 dakika geçerlidir ve dosya **7 gün** sonra silinir, yani kendi depomuza almalıyız. Transkript de ayrıca mevcut. Kayıt ve transkript şu an ücretsiz; ileride ücretlenecek [16][15]. (Meta'nın Calling FAQ sayfası hâlâ "kayıt sunmuyoruz" diyor; yeni kayıt sayfası daha güncel görünüyor [14][16].) SIP ile santral üzerinden geçen aramalar santralin kendi kaydıyla da kaydedilebilir.

## Açık riskler

1. **Sağlık verisi politikası:** WhatsApp Business Messaging Policy, "Don't use WhatsApp for telemedicine or to send or request any health related information" diyor. Politika bunu, ilgili mevzuatın sağlık verisinin ek güvencesi olmayan sistemlere gönderilmesini yasakladığı durumlarla sınırlıyor. Ayrıca "Medical and healthcare products" kısıtlı kategoride [17]. Pratikte WhatsApp'tan tanı, tahlil veya şikâyet detayı **istenmemeli**; yalnızca randevu ve iletişim akışı yürütülmeli. Hukukçuya teyit ettirilmeli.
2. **KVKK yurt dışı aktarım:** Mesajlar Meta'nın (ve BSP'nin) sunucularından geçer. Açık rıza, aydınlatma metni ve yurt dışı aktarım dayanağı KVKK ticket'ında ele alınmalı. BSP ile veri işleme sözleşmesi gerekir.
3. **Doğrulama gecikmesi:** 14 iş gününü aşabilir. Bir aylık takvimde en kritik dış bağımlılık bu.
4. **Coexistence kırılganlığı:** Telefon 13-14 gün açılmazsa bağlantı kopar. Calling API kullanılamaz. Windows bağlı cihazı yok. Ayrıca coexistence ülke kısıtları dokümanda net değil; BSP'ye Türkiye numarasıyla onboarding'in desteklendiği yazılı teyit ettirilmeli.
5. **Fiyat belirsizliği:** Türkiye rakamları ikincil kaynaktan geliyor; Meta rate card'ı ile doğrulanmalı.

## Kaynaklar

1. Meta — Onboarding WhatsApp Business app users (coexistence): https://developers.facebook.com/docs/whatsapp/embedded-signup/custom-flows/onboarding-business-app-users
2. Meta — Cloud API overview: https://developers.facebook.com/docs/whatsapp/cloud-api/overview
3. Meta — Phone numbers: https://developers.facebook.com/docs/whatsapp/cloud-api/phone-numbers
4. Meta — Messaging limits: https://developers.facebook.com/docs/whatsapp/messaging-limits
5. Meta — Media reference: https://developers.facebook.com/docs/whatsapp/cloud-api/reference/media
6. Meta — Pricing: https://developers.facebook.com/docs/whatsapp/pricing
7. 360dialog — Coexistence: https://docs.360dialog.com/docs/resources/phone-numbers/coexistence.md
8. 360dialog — Pricing: https://docs.360dialog.com/docs/get-started/pricing.md
9. Twilio — WhatsApp pricing: https://www.twilio.com/en-us/whatsapp/pricing
10. 360dialog — Standard business verification (Meta sürecini anlatıyor; Meta Help Center sayfası otomatik okunamadı): https://docs.360dialog.com/docs/resources/meta-business-verification/standard-business-verification
11. [ikincil] Meta Community Forums — doğrulama gecikme şikâyetleri: https://communityforums.atmeta.com/questions-and-discussions-26/business-verification-stuck-in-review-for-8-weeks-blocking-whatsapp-cloud-api-onboarding-181150
12. [ikincil] Gallabox rate card: https://docs.gallabox.com/pricing-and-billing/whatsapp-pricing/rate-card.md · Invent Türkiye: https://www.useinvent.com/whatsapp-pricing/turkey
13. Meta — Cloud API Calling: https://developers.facebook.com/documentation/business-messaging/whatsapp/calling/
14. Meta — Calling FAQ: https://developers.facebook.com/documentation/business-messaging/whatsapp/calling/faq/
15. Meta — Calling API pricing: https://developers.facebook.com/docs/whatsapp/cloud-api/calling/pricing
16. Meta — Call recording: https://developers.facebook.com/documentation/business-messaging/whatsapp/calling/call-recording/
17. WhatsApp Business Messaging Policy: https://whatsappbusiness.com/policy/
