# Araştırma: Reklam formlarından Aday alımı ve kaynak takibi

Issue: #6 · Tarih: 2026-12-08 · Durum: tamamlandı

## Soru

Meta Lead Ads, Google Ads potansiyel müşteri formu, web sitesi formu ve WhatsApp'a tıkla reklamlarından (CTWA) gelen başvurular CRM'e otomatik nasıl alınır? Her **Aday**ın hangi kampanya/reklamdan geldiği nasıl kaydedilir?

## Kısa cevap

Dört kanalın dördü de **webhook (sunucuya HTTP POST) ile anlık** alınabilir. Kaynak kimliği her kanalda farklı alandan gelir:

- Meta formlarında `ad_id`,
- Google formlarında `campaign_id` ve `gcl_id`,
- CTWA'da `referral.source_id` (reklam kimliği) ve `ctwa_clid`,
- web formunda URL'deki UTM, `gclid` ve `fbclid` parametreleri.

CRM her **Temas**ta en az şunları saklamalı: `kanal`, `reklam_platformu`, `kampanya_id`, `reklam_seti_id`, `reklam_id`, `tıklama_id`, ham payload. Kampanya ve reklam seti adları sonradan Meta Marketing API / Google Ads API ile kimlikten zenginleştirilir. Adlar değişebileceği için birincil kayıt kimliktir.

Takvim açısından en riskli kalem Meta'nın **App Review + Business Verification** süreci. Bu yüzden 1. hafta başlatılmalı.

## Kanal bazında "kaynak nasıl kaydedilir" tablosu

| Kanal | Alım yöntemi | Webhook'ta gelen kaynak alanları | Kampanya/reklam seti nasıl bulunur | Gecikme / teslim |
|---|---|---|---|---|
| **Meta Lead Ads** (FB/IG anlık form) | Page webhook, `leadgen` alanı → `leadgen_id` ile Graph API `GET /{leadgen_id}` | `leadgen_id`, `page_id`, `form_id`, `adgroup_id`, `ad_id`, `created_time` | `GET /{ad_id}?fields=name,adset_id,campaign_id` (Ad nesnesi). Organik formda `ad_id` boş gelir (`is_organic=1`) | "birkaç dakikaya kadar" gecikme. Başarısız teslim 36 saat boyunca yeniden denenir |
| **Google Ads lead form** (potansiyel müşteri formu öğesi) | Google'ın POST ettiği webhook URL'si + form başına `google_key` | `lead_id`, `form_id`, `campaign_id`, `gcl_id`, `adgroup_id` ve `creative_id` (yalnızca video/discovery), `asset_group_id` (yalnızca PMax), `lead_submit_time`, `is_test`, `user_column_data` | `campaign_id` doğrudan gelir. Search kampanyalarında reklam grubu gelmez; gerekirse `gcl_id` ile Google Ads API'den bulunur | Anlık POST. 5XX dönülürse yeniden dener, 4XX dönülürse denemez. Aynı lead mükerrer gelebilir, `lead_id` ile tekilleştirilmeli |
| **WhatsApp'a tıkla reklamı (CTWA)** | WhatsApp Cloud API `messages` webhook'u (zaten kurulacak) | Mesajdaki `referral` nesnesi: `source_type` ("ad"), `source_id` (= reklam kimliği), `source_url`, `headline`, `body`, `media_type`, `ctwa_clid` | `GET /{source_id}?fields=name,adset_id,campaign_id` (aynı Meta Marketing API çağrısı) | Anlık. `referral` yalnızca reklamdan gönderilen mesajda bulunur, sonraki mesajlarda bulunmaz; ilk mesajda yakalanıp **Aday**a yazılmalı. WhatsApp Status reklamlarında `ctwa_clid` hiç gelmez |
| **Web sitesi formu** | Kendi formumuz → CRM endpoint'i (Django view) | Açılış URL'sindeki `utm_source`, `utm_medium`, `utm_campaign`, `utm_content`, `utm_term` + `gclid` / `gbraid` / `wbraid` (Google) + `fbclid` (Meta) | Reklam URL'lerine UTM şablonu konur, örn. `utm_campaign={{campaign.id}}` (Meta dinamik parametresi) ya da Google `{campaignid}` ValueTrack. Google'da otomatik etiketleme açık olmalı (`gclid`) | Anlık. Parametreler ilk sayfada cookie/sessionStorage'a yazılıp form gizli alanlarıyla gönderilmeli; kullanıcı başka sayfaya geçince URL'den kaybolur |

Notlar:

- Dinamik URL parametreleri (`{{campaign.id}}`, `{campaignid}`) yaygın bilinen özelliklerdir, ancak bu araştırmada birincil kaynaktan teyit edilmedi. Kurulumda Ads Manager / Google Ads arayüzünde doğrulayın.
- Telefonla doğrudan arama (reklamdaki numarayı arayan) bu ticketın kapsamı dışında. Kaynağı ancak kampanya başına ayrı numara (bulut santral call-tracking) ile ayrıştırılabilir; santral araştırmasında ele alınmalı.

## Kurulum ön koşulları

### Meta (Lead Ads + CTWA kampanya çözümleme)

1. Business Manager'da bir **Meta uygulaması** oluşturun. Aynı uygulama WhatsApp Cloud API için de kullanılabilir.
2. İzinler:
   - Lead webhook'u için: `leads_retrieval`, `pages_manage_metadata`, `pages_show_list`, `pages_read_engagement`, `ads_management`, `pages_manage_ads`.
   - `ad_id` → kampanya çözümlemek için reklam hesabına okuma erişimi (`ads_management` / `ads_read`).
3. **App Review**: başvuruda `leads_retrieval` ve `pages_manage_ads` bulunmalı. Onaydan sonra **Business Verification** (işletme doğrulaması) istenir.
4. Uygulama **Live** modda olmalı. Development modda lead okunamaz; Lead Ads Testing Tool da dev modda çalışmaz.
5. Sayfaya abone olun: `POST /{page_id}/subscribed_apps?subscribed_fields=leadgen` (Page token ile). Sayfada uygulama platformu kapalıysa bildirim gelmez.
6. **Page access token** kullanın. User token, uygulamanın aktif kullanıcı sayısına göre limitlenir (entegrasyonda bu sayı genelde 1'dir). Token, ADVERTISE görevi olan bir kişiden alınmalı.
7. **Leads Access Manager**: işletme yöneticisi lead erişimini özelleştirdiyse, CRM uygulamasına/kullanıcısına ayrıca erişim verilmeli. Aksi halde webhook gelir ama lead okunamaz.
8. Endpoint gereksinimleri:
   - `hub.verify_token` / `hub.challenge` doğrulamasını yanıtlamalı.
   - `X-Hub-Signature-256` (SHA256, app secret) imzasını doğrulamalı.
   - Her bildirime `200 OK` dönmeli. Olaylar en fazla 1000'lik paketlerle gelebilir.
9. Rate limit: günde `200 × 24 × (son 90 günde sayfada oluşan lead sayısı)`. Günde 500-700 Aday için sorun değil.

### Google Ads lead form

1. Google Ads'te form öğesinde "Webhook entegrasyonu"na HTTPS URL ve bir **anahtar (key)** girin. App review yok.
2. Her istekte `google_key` alanını kayıtlı anahtarla karşılaştırın. Anahtarı gizli tutun, sızarsa değiştirin.
3. Başarıda `200 {}`, geçici hatada 5XX dönün.
4. `is_test=true` olanları test olarak işaretleyin. Formdaki "Test verisi gönder" butonuyla deneme yapılabilir.
5. Yedek yol: Google Ads arayüzünden lead CSV indirme yalnızca **son 30 gün** için mümkün, Google lead'leri **60 gün** saklıyor. Webhook kesintisinde bu pencere içinde manuel içe aktarma yapılabilir.

### WhatsApp CTWA

1. Ek izin yok. Cloud API `messages` webhook'u zaten kurulacak. Gelen ilk mesajda `messages[].referral` var mı diye bakılır.
2. `source_id` → kampanya adı/kimliği için Meta Marketing API okuma erişimi gerekir (yukarıdaki Meta uygulaması).

### Web formu

1. Google Ads'te **otomatik etiketleme** açık olmalı, yoksa `gclid` gelmez.
2. Meta ve Google reklam URL'lerine UTM şablonu eklenmeli. Kampanya kimliğini taşıyan dinamik parametre tercih edilmeli.
3. Sitede küçük bir JS: ilk girişte `utm_*`, `gclid`, `gbraid`, `wbraid` ve `fbclid` değerlerini saklayıp form gizli alanlarına koyar.
4. Meta `fbclid` değerinin büyük/küçük harfine dokunulmamasını, sunucu tarafında okunup saklanmasını önerir (`_fbc` formatı: `fb.1.<ms zaman>.<fbclid>`). Bu değerler ileride Conversions API / offline dönüşüm yüklemesi için de kullanılır.

## Riskler

1. **Meta App Review / Business Verification süresi belirsiz.** 1 aylık takvimi tehdit eder. İlk hafta başvurulmalı. Onay gelene kadar geçici çözüm: Meta lead'lerini Leads Center / CSV ile manuel içe aktarma.
2. **Lead verisi kalıcı değil.** Google lead'leri 60 gün saklıyor (UI'dan 30 gün indirilebilir). Meta için resmi saklama süresi bu araştırmada teyit edilemedi. Webhook kayıpsız çalışmalı ve ham payload hemen veritabanına yazılmalı.
3. **Mükerrer teslim.** Google açıkça "tam bir kez garanti edilmez" diyor; Meta ise 36 saat boyunca yeniden deniyor. `leadgen_id`, `lead_id` ve WhatsApp `message.id` üzerinde unique kısıt şart.
4. **Eksik kaynak.**
   - Meta formunda `ad_id` boş olabilir: organik, reklam önizlemesinden gönderim ya da reklam hesabı yetkisi yok.
   - Google Search kampanyalarında reklam grubu gelmez.
   - CTWA Status yerleşiminde `ctwa_clid` yok.
   - Web formunda kullanıcı UTM'siz gelebilir.
   CRM'de "kaynak bilinmiyor" değeri ve çağrı merkezinin elle seçebileceği bir alan olmalı.
5. **CTWA referral yalnızca ilk mesajda gelir.** İlk mesaj işlenmeden kaybolursa (webhook hatası), kaynak geri alınamaz.
6. **Token / yetki kırılması.** Sayfa yöneticisi değişirse ya da Leads Access Manager ayarı değişirse webhook gelir ama lead okunamaz. İzleme/alarm kurulmalı (örn. "son X saatte Meta lead'i gelmedi").
7. **KVKK.** Form alanları sağlık verisi içerebilir. Ham payload saklama süresi ve erişim yetkileri ayrıca belirlenmeli (bu ticketın kapsamı dışında).
8. **Teyit edilemeyenler.** Lead nesnesinde `campaign_id` / `adset_id` / `platform` alanlarının doğrudan istenebildiği bu araştırmada birincil kaynaktan teyit edilemedi. Güvenli yol `ad_id` → Ad nesnesi sorgusudur.

## Kaynaklar

- Meta – Retrieving Leads (webhook payload, izinler, gecikme, rate limit, organik/eksik ad_id): https://developers.facebook.com/documentation/ads-commerce/marketing-api/guides/lead-ads/retrieving
- Meta – Lead Ads genel bakış (App Review, Business Verification, Live mod, Page token): https://developers.facebook.com/docs/marketing-api/guides/lead-ads/
- Meta – Lead Ads webhooks entegrasyonu (`subscribed_apps`, ADVERTISE görevi): https://developers.facebook.com/documentation/ads-commerce/marketing-api/guides/lead-ads/quickstart/webhooks-integration
- Meta – Lead Ads test ve sorun giderme (Testing Tool dev modda çalışmaz): https://developers.facebook.com/documentation/ads-commerce/marketing-api/guides/lead-ads/testing-troubleshooting
- Meta – Graph API Webhooks (verify token, X-Hub-Signature-256, 200 OK, 36 saat yeniden deneme, 1000'lik paket): https://developers.facebook.com/docs/graph-api/webhooks/getting-started
- Meta – Ad nesnesi referansı (`adset_id`, `campaign_id`): https://developers.facebook.com/docs/graph-api/reference/adgroup/
- Meta – fbp ve fbc parametreleri (`fbclid` yakalama): https://developers.facebook.com/docs/marketing-api/conversions-api/parameters/fbp-and-fbc/
- WhatsApp Cloud API – messages webhook referansı, `referral` nesnesi: https://developers.facebook.com/documentation/business-messaging/whatsapp/webhooks/reference/messages/text
- Google Ads – Lead form webhook genel bakış: https://developers.google.com/google-ads/webhook/docs/overview
- Google Ads – Lead form webhook uygulama (payload alanları, `google_key`, yanıt kodları, mükerrer): https://developers.google.com/google-ads/webhook/docs/implementation
- Google Ads Yardım – Potansiyel müşteri formları (30 gün indirme, 60 gün saklama): https://support.google.com/google-ads/answer/9423234
- Google Ads Yardım – GCLID: https://support.google.com/google-ads/answer/9744275
- Google Ads API – Click conversion yükleme (`gclid` / `gbraid` / `wbraid`): https://developers.google.com/google-ads/api/docs/conversions/upload-clicks
