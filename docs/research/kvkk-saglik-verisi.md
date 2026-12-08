# KVKK ve sağlık verisi gereklilikleri (araştırma notu)

> **Hukuki görüş değildir.** Bu not birincil kaynaklardan (kanun metni, yönetmelikler, Kurul kararları ve rehberleri, sağlayıcı sözleşmeleri) derlenmiş bir mühendislik araştırmasıdır. "⚖️ Avukat teyidi" ile işaretli maddeler mutlaka bir KVKK avukatına onaylatılmalıdır. Tarih: 2026-12-08. Kaynak: issue #4.

## Kısa cevap

- **Veriyi Türkiye'de tutma zorunluluğu yok** (özel poliklinik için). Ne KVKK ne de Kişisel Sağlık Verileri Hakkında Yönetmelik veri yerelleştirmesi öngörüyor. Sağlık verisinin yurt dışına aktarımı için doğrudan KVKK m.9'a atıf yapılıyor [2, m.15].
- **Ama yurt dışında barındırma veya yurt dışından erişim "aktarım" sayılır.** Kurulun 2026 sonu itibarıyla **hiçbir ülke için yeterlilik kararı yok** (AB dahil) [5]. Bu nedenle her yabancı sağlayıcı (Meta/WhatsApp, yabancı bulut, yabancı SaaS alt işleyenleri) için **Türk standart sözleşmesi (SS) imzalanmalı ve 5 iş günü içinde Kuruma bildirilmeli** [1, m.9/5; 3, m.14].
- **Açık rıza, sürekli aktarım için dayanak olamaz.** Açık rıza yalnızca "arızi" (düzenli olmayan) aktarımlar için geçerli bir istisna [1, m.9/6; 3, m.16; 4]. CRM ve WhatsApp aktarımları düzenli olduğu için standart sözleşme gerekiyor.
- **Pratik sonuç:** En az sürtünmeli yol, CRM veritabanını ve santral kayıtlarını **Türkiye'de** barındırmak. Böylece yurt dışı aktarım tek bir sağlayıcıyla (Meta) sınırlı kalır ve onun için Meta'nın Türkiye SS eki zaten var [8].

## 1. Hangi veriler, hangi kategori

| Veri | Kategori | Not |
|---|---|---|
| Aday ad, telefon, kanal, kampanya | Genel kişisel veri | KVKK m.5 |
| Adayın şikâyeti, ilgilendiği tedavi/branş, randevu nedeni | **Özel nitelikli (sağlık)** | KVKK m.6/1 "sağlığı" [1] |
| Arama kayıtları, WhatsApp yazışmaları | Kişi sağlıktan bahsettiği anda özel nitelikli | Tüm kayıt havuzunu "sağlık verisi" kabul edip ona göre koruyun |
| Hasta tıbbi kayıtları | Özel nitelikli | HBYS'nin konusu, CRM'in değil. CRM'e taşımayın (veri minimizasyonu, KVKK m.4) |

Sonuç: CRM, sağlık verisi işleyen bir sistem olarak tasarlanmalı. Tüm Temas kayıtları (ses, mesaj, not) özel nitelikli veri seviyesinde korunmalı.

## 2. Sağlık verisini işleme şartları (2024 sonrası m.6)

7499 sayılı Kanun (RG 12.03.2024, m.6 ve m.9 için yürürlük 01.06.2024 [4]) m.6'yı yeniden yazdı [1]:

- Özel nitelikli veri işlemek yasak. Sayılan şartlardan biri varsa işlenebilir: (a) açık rıza, … (e) "Sır saklama yükümlülüğü altında bulunan kişiler veya yetkili kurum ve kuruluşlarca, kamu sağlığının korunması, koruyucu hekimlik, tıbbi teşhis, tedavi ve bakım hizmetlerinin yürütülmesi ile sağlık hizmetlerinin planlanması, yönetimi ve finansmanı amacıyla gerekli olması" [1, m.6/3].
- m.6/4: Ayrıca **Kurulun belirlediği yeterli önlemler** alınmalı (bkz. §6) [1].

CRM için yorum:
- **Randevu oluşturma ve tedavi planlaması** için m.6/3(e) dayanak olabilir. ⚖️ Avukat teyidi: Çağrı merkezi personelinin "sır saklama yükümlülüğü altında bulunan kişi" sayılıp sayılmadığı (gizlilik sözleşmesi yeterli mi?) ve henüz Hasta olmamış bir Aday'ın verisinin bu kapsama girip girmediği.
- **Pazarlama, yeniden arama kampanyaları ve reklam optimizasyonu** (ör. Meta'ya dönüşüm verisi geri göndermek) m.6/3(e) kapsamında değildir. Bunlar için **açık rıza** gerekir. Açık rıza aydınlatmadan ayrı alınmalı ve hizmet şartına bağlanmamalı [6].
- Güvenli tasarım: Aday kaydında sağlık verisini serbest metin yerine kontrollü alanlarda ve en az ayrıntıyla tutun. Rıza durumunu (pazarlama rızası, kayıt anonsu dinletildi mi vb.) her Aday için ayrı alanlarda, zaman damgasıyla saklayın.

## 3. Aydınlatma: arama kaydı anonsu, WhatsApp, form, Lead Ads

- KVKK m.10: Veri elde edilirken veri sorumlusunun kimliği, amaç, kimlere ve hangi amaçla aktarılacağı (yurt dışı dahil), toplama yöntemi ve hukuki sebep ile m.11 hakları bildirilmeli [1]. Usul: Aydınlatma Tebliği (RG 10.03.2018/30356) [2, m.5/8].
- **Gelen arama:** IVR'da kısa aydınlatma anonsu çalınmalı (kayıt yapıldığı, amaç, tam metnin web adresi). Sonra bağlanılmalı. Anonsun çalındığı santral log'unda kanıt olarak tutulmalı. Kayda açık rıza mı gerekir, yoksa meşru menfaat/m.6/3(e) mi yeter? ⚖️ Avukat teyidi. Kayıt içinde sağlık bilgisi geçmesi muhtemel olduğundan bu soru önemli.
- **Giden arama** (CRM'den Aday'ı arama): Kayıt yapılacaksa ajan veya otomatik anonsla aydınlatma yapılmalı.
- **WhatsApp:** İlk mesajda veya karşılama şablonunda aydınlatma metni linki verilmeli. Aydınlatma metni **Meta/WhatsApp'a yurt dışı aktarımı** açıkça belirtmeli.
- **Web formu / Meta Lead Ads:** Form üzerinde aydınlatma linki gösterilmeli, pazarlama rızası ayrı ve işaretlenmemiş kutu olarak alınmalı. Lead Ads verisinde Meta → poliklinik yönü için Meta'nın Supplementary Data Transfer Addendum'ı var [9]. Bu yön Türkiye'den yurt dışına aktarım değil, ama Lead formunda sağlık sorusu sormak verinin önce Meta'da işlenmesi demek. Sağlık sorularını formda en aza indirin.
- Ticari elektronik ileti (WhatsApp/SMS ile kampanya): 6563 sayılı Kanun ve İYS onayı ayrıca gerekir. Randevu hatırlatma gibi bilgilendirme mesajları ayrı değerlendirilir. Özel sağlık kuruluşlarının reklam/tanıtım kısıtları da var. ⚖️ Avukat teyidi (KVKK dışı mevzuat, bu notta derinlemesine incelenmedi).

## 4. Yurt dışına aktarım (2024 sonrası m.9 ve Yönetmelik)

Kaynaklar: KVKK m.9 (7499 s.K. m.34 ile değişik) [1]; Kişisel Verilerin Yurt Dışına Aktarılmasına İlişkin Usul ve Esaslar Hakkında Yönetmelik, RG 10.07.2024/32598 [3]; KVKK Yurt Dışına Aktarım Rehberi, Ocak 2025 [4].

**Sıralı kontrol:**
1. Önce m.5/m.6 işleme şartı olmalı. Yani aktarılan veri zaten hukuka uygun işleniyor olmalı [1, m.9/1].
2. **Yeterlilik kararı** varsa aktarım serbest. → **Şu an hiçbir ülke için yok** [5]. ⚖️ Teyit için kvkk.gov.tr ve Resmî Gazete'ye bakılmalı. İkincil kaynaklar Aralık 2026 itibarıyla yayımlanmış karar olmadığını söylüyor.
3. Yeterlilik kararı yoksa **uygun güvence** gerekir [1, m.9/4]: Kurulun ilan ettiği **standart sözleşme** (SS), bağlayıcı şirket kuralları, Kurul izinli taahhütname veya kamu anlaşması. Özel poliklinik için gerçekçi olan **SS**.
   - SS metni **değiştirilmeden** kullanılır, tarafların yetkili temsilcilerince **imzalanır** [3, m.14/3-4].
   - İmzaların tamamlanmasından itibaren **5 iş günü** içinde Kuruma bildirilir (fiziki, KEP veya Kurulun modülü üzerinden). Bildirime imzalı sözleşme, yetki belgeleri ve yabancı dil belgelerin noter onaylı çevirisi eklenir [1, m.9/5; 3, m.14/5; 4].
   - Bildirmemenin cezası: **50.000 – 1.000.000 TL** idari para cezası (2024 metnindeki taban tutarlar; yıllık yeniden değerleme uygulanır). Hem veri sorumlusu hem veri işleyen sorumlu tutulabilir [1, m.18/1-d, m.18/2].
   - 4 modül var: SS-1 (VS→VS), SS-2 (VS→Vİ), SS-3 (Vİ→Vİ), SS-4 (Vİ→VS) [4]. Poliklinik (VS) → yabancı sağlayıcı (Vİ) için **SS-2**.
   - Özel nitelikli veri aktarılıyorsa sözleşmede ek önlemler belirtilmeli [1, m.9/4-c; 3, m.10].
4. Güvence da yoksa sadece **arızi** istisnalar kalır (açık rıza, sözleşmenin ifası vb.) [1, m.9/6]. Arızi demek "düzenli olmayan, tek veya birkaç sefer gerçekleşen, süreklilik arz etmeyen" ve olağan faaliyet akışı dışında kalan aktarım [3, m.16/1]. Rehber açıkça söylüyor: olağan faaliyet akışındaki aktarımlar ve bir veritabanına doğrudan erişim izni verilmesi istisna sayılamaz [4]. → **CRM/WhatsApp/bulut için açık rıza ile yurt dışı aktarım yapılamaz.**
5. Sonraki aktarımlar (alt işleyenler) için de aynı güvenceler sağlanmalı [1, m.9/8]. Veri işleyen aktarsa bile veri sorumlusunun sorumluluğu sürer [3, m.7/2].

**"Aktarım" nedir?** Rehber, yurt dışındaki bir bulutta depolamayı ve **yurt dışından uzaktan erişimi** (destek veya sorun giderme için ekranda görüntüleme dahil) aktarım sayıyor [4, s.65 civarı]. Dolayısıyla şunlar aktarımdır: yabancı bölgede barındırılan veritabanı, yurt dışındaki destek ekibinin erişimi, yabancı log/hata izleme/e-posta/analitik/LLM API'lerine kişisel veri gönderimi.

### WhatsApp Business API (Meta)
- Meta'nın **WhatsApp Business Global Data Transfer Addendum**'ı (son güncelleme 22.08.2025), Kurulun 04.06.2024 tarih ve 2024/959 sayılı kararıyla onaylanan Türkiye SS'lerini "Türkiye SCCs" olarak içeriyor. **"Data Controller to Data Processor"** (SS-2) uygulanıyor. Alıcı/işleyen **WhatsApp, LLC**. Business Terms'i kabul etmek ek sözleşmeyi kabul etmek sayılıyor [8].
- Ek sözleşme, Türk mevzuatındaki onay/bildirim işini işletmeye ("Company") bırakıyor [8]. → **Kuruma 5 iş günü içinde bildirim yapmak poliklinik tarafının işi.** ⚖️ Avukat teyidi: (a) Tıkla-kabul et yöntemi Yönetmelik m.14/4'teki "yetkili kişilerce imza" şartını karşılıyor mu, ıslak/e-imzalı nüsha gerekiyor mu? (b) Bildirim Meta ile mi yapılacak yoksa sadece poliklinik mi yapacak? (c) BSP (çözüm ortağı) kullanılırsa onunla ayrıca SS gerekir mi?
- Cloud API'nin **yerel depolama** seçeneğinde Türkiye yok. Desteklenen bölgeler: AU, ID, IN, JP, SG, KR, DE, CH, GB, BR, BH, ZA, AE, CA [10]. Bu seçenek açılsa bile mesajlar işlenirken 60 dakikaya kadar uluslararası veri merkezlerinde tutulabiliyor [11]. Yani WhatsApp'ta yurt dışı aktarım **kaçınılmaz**, SS yolu zorunlu.
- Arka plan: Kurul 2021'de WhatsApp gizlilik politikası nedeniyle ceza vermişti. Meta/WhatsApp'a 2023'te ceza verildiği de bildiriliyor (ikincil kaynak). Bunlar 2024 öncesi rejime ait.

### CRM barındırma ve diğer sağlayıcılar
- CRM veritabanı ve dosyaları (ses kayıtları dahil) **Türkiye'deki bir veri merkezinde** tutulursa, CRM için yurt dışı aktarım yükümlülüğü doğmaz. SS, bildirim ve aydınlatmadaki yurt dışı ifadesi gerekmez.
- Yabancı bulut (AWS/Azure/GCP vb., AB bölgesi dahil) seçilirse: Sağlayıcıyla SS-2 imzalanmalı ve bildirilmeli. GDPR DPA veya AB SCC'si Türk SS'sinin yerine geçmez [4]. Sağlayıcının Türk SS'sini imzalamaya razı olup olmadığı **satın alma öncesi** sorulmalı.
- Bulut santral: Türkiye'de lisanslı, kayıtları Türkiye'de tutan bir sağlayıcı seçilirse ses kayıtları için aktarım sorunu yok. Sağlayıcının yurt dışı alt işleyeni (ör. konuşma-metin dönüşümü, yapay zeka) varsa her biri için SS gerekir.
- Yardımcı servisler (e-posta gönderimi, hata izleme, analitik, LLM): Kişisel veri gönderiliyorsa her biri ayrı bir yurt dışı aktarımdır. Ya Türkiye'de barındırılan alternatifler kullanılmalı, ya kişisel veri gönderilmemeli (maskeleme), ya da SS yapılmalı.

## 5. Kayıt ve sicil (VERBİS)

- Veri işlemeye başlamadan önce Veri Sorumluları Siciline (VERBİS) kayıt gerekir [1, m.16/2]. Kayıtta **yabancı ülkelere aktarılacak veriler** ve güvenlik tedbirleri de bildirilir. Değişiklikler derhal güncellenir [1, m.16/3-4].
- İstisna: Kurulun 04.09.2025 tarih ve 2025/1572 sayılı kararına göre, ana faaliyeti özel nitelikli veri işleme olan veri sorumluları yalnızca **yıllık çalışan sayısı 10'dan az ve mali bilanço toplamı 10 milyon TL'den az** ise muaf [7]. 3 şubeli ve 15 kişilik çağrı merkezi olan bir poliklinik bu sınırı aşar → **VERBİS kaydı zorunlu** (muhtemelen zaten var. Kayıt CRM, WhatsApp ve yurt dışı aktarım bilgisiyle güncellenmeli). ⚖️ Teyit: Karar metni kvkk.gov.tr'den kontrol edilmeli.
- Ceza: 20.000 – 1.000.000 TL (taban tutarlar) [1, m.18/1-ç].

## 6. Teknik ve idari tedbirler (CRM'e yansıyanlar)

KVKK m.12 genel yükümlülüğü [1] ve **Kurulun 31.01.2018 tarih ve 2018/10 sayılı kararı** (Özel nitelikli verilerde yeterli önlemler) [6] ile birlikte. Sağlık Verileri Yönetmeliği m.18 ayrıca Kurumun Kişisel Veri Güvenliği Rehberi'ni esas alıyor [2]:

- **Yetki matrisi**, periyodik yetki gözden geçirme, görev değişikliği veya ayrılmada yetkinin derhal kaldırılması → CRM'de rol tabanlı erişim (ajan sadece gerekli Aday'ları görür. Şube bazlı kısıtlama düşünülmeli). Sağlık Verileri Yönetmeliği m.6/1: erişim "verilecek olan sağlık hizmetinin gereği ile sınırlı" [2].
- **Tüm işlemlerin log kayıtları güvenli şekilde tutulmalı** → kim, hangi kaydı, ne zaman görüntüledi/değiştirdi/dışa aktardı. Değiştirilemez erişim/denetim log'u, ses kaydı dinleme ve indirme dahil.
- **Kriptografik saklama**, anahtarların ayrı ortamda tutulması → veritabanı ve ses dosyaları şifreli. Anahtar yönetimi ayrı.
- **Uzaktan erişimde iki aşamalı doğrulama** → CRM girişinde 2FA (en azından ofis dışı erişim için).
- Güvenlik güncellemeleri, düzenli güvenlik testleri ve kayıtları. Yazılım yetkilendirme ve güvenlik testleri.
- Sunucular arası aktarımda VPN/sFTP. E-posta ile aktarımda şifreli kurumsal e-posta veya KEP. Taşınabilir ortamda şifreleme.
- Çalışanlara **düzenli KVKK eğitimi** ve **gizlilik sözleşmesi**. Özel nitelikli veriler için ayrı politika/prosedür.
- Ekranlarda ve gişelerde yetkisiz kişilerin veriyi görmesini/duymasını engelleyen tedbirler [2, m.5/4]. Çağrı merkezi yerleşimi ve ekran kilidi için geçerli.
- **İhlal bildirimi:** Veri ihlali "en kısa sürede" ilgiliye ve Kurula bildirilir [1, m.12/5]. Kurulun 2019/10 sayılı kararı bu süreyi **72 saat** olarak yorumluyor. → CRM log'ları bir ihlalin kapsamını hızla tespit etmeye yetmeli.
- Ceza: Veri güvenliği yükümlülüğüne aykırılık 15.000 – 1.000.000 TL (taban tutarlar) [1, m.18/1-b]. Hukuka aykırı aktarım ve silmeme TCK 135–138 kapsamında suç da olabilir [1, m.17].

## 7. Saklama ve imha

- İşleme amacı ortadan kalkınca veri silinir, yok edilir veya anonimleştirilir [1, m.7]. Sağlık verileri için de aynı yönetmelik uygulanır [2, m.14]: Kişisel Verilerin Silinmesi, Yok Edilmesi veya Anonim Hale Getirilmesi Hakkında Yönetmelik (RG 28.10.2017/30224) [12].
- VERBİS'e kayıtlı veri sorumlusu **kişisel veri saklama ve imha politikası** hazırlamalı. **Periyodik imha aralığı en fazla 6 ay** olmalı. İmha işlemleri kayıt altına alınmalı ve bu kayıtlar **en az 3 yıl** saklanmalı [12].
- KVKK kategori bazında sabit süre vermiyor. Süreleri veri sorumlusu belirliyor. CRM için önerilen yapı (süreler ⚖️ avukatla belirlenmeli):
  - Hasta olmayan Aday: Son Temas'tan sonra X ay içinde silme veya anonimleştirme. Kampanya analitiği anonim/toplu tutulabilir.
  - Arama kayıtları ve WhatsApp yazışmaları: Kalite/ispat amacına göre sınırlı süre, sonra otomatik silme.
  - Hasta tıbbi kayıtları CRM'in değil HBYS'nin konusu. Saklama süreleri sağlık mevzuatına tabi.
  - WhatsApp tarafında Meta'nın kendi saklama süresi var. CRM'deki silme Meta'daki kopyayı silmez. Bu durum aydınlatmada belirtilmeli.
- CRM gereksinimi: Kayıt bazında "saklama sonu" alanı, zamanlanmış imha işi, imha log'u ve m.11 başvurularında (silme, düzeltme, bilgi talebi) 30 gün içinde yanıt [1, m.13/2] için arama/dışa aktarma aracı.

## 8. Ceza tutarları hakkında not

Kanun metnindeki tutarlar 7499 s.K. ile belirlenen taban tutarlardır [1, m.18]. Kabahatler Kanunu uyarınca her yıl yeniden değerleme oranında artırılır. Güncel tutarlar kvkk.gov.tr'den kontrol edilmeli.

## Kaynaklar

1. 6698 sayılı Kişisel Verilerin Korunması Kanunu, 7499 s.K. ile değişik konsolide metin — https://www.mevzuat.gov.tr/MevzuatMetin/1.5.6698.pdf (m.5, 6, 7, 8, 9, 10, 11, 12, 13, 16, 17, 18)
2. Kişisel Sağlık Verileri Hakkında Yönetmelik (Sağlık Bakanlığı, RG 21.06.2019/30808; son değişiklikler RG 03.12.2025/33096 ve 04.07.2026/33300). Konsolide metin üniversite kopyasından okundu: https://bezmialem.edu.tr/tr/Documents/kisisel-saglik-verileri-hakkinda-yonetmelik-01-06-2026.pdf. 04.07.2026 değişikliği: https://www.resmigazete.gov.tr/eskiler/2026/07/20260704-9.htm (m.13'ü değiştirdi, aktarım hükmüne dokunmadı). ⚖️ mevzuat.gov.tr metniyle teyit edilmeli.
3. Kişisel Verilerin Yurt Dışına Aktarılmasına İlişkin Usul ve Esaslar Hakkında Yönetmelik, RG 10.07.2024/32598 — https://www.lexpera.com.tr/resmi-gazete/metin/kisisel-verilerin-yurt-disina-aktarilmasina-iliskin-usul-ve-esaslar-hakkinda-yonetmelik-32598 (m.4, 5, 7, 10, 14, 16)
4. KVKK, Kişisel Verilerin Yurt Dışına Aktarılması Rehberi, KVKK Yayınları No: 48, Ocak 2025 — https://www.kvkk.gov.tr/SharedFolderServer/CMSFiles/13711235-abb6-4b17-9a6b-0a68c1ad86c5.pdf
5. Yeterlilik kararı durumu: kvkk.gov.tr "Yurt Dışına Aktarım" sayfası (https://www.kvkk.gov.tr/Icerik/2053/Yurtdisina-Aktarim). Aralık 2026 tarihli ikincil kaynaklar yayımlanmış bir yeterlilik kararı olmadığını söylüyor. ⚖️ Birincil teyit gerekli.
6. Kurulun 31.01.2018 tarih ve 2018/10 sayılı kararı (RG 07.03.2018/30353) — https://www.kvkk.gov.tr/Icerik/4110/2018-10 (metin Lexpera kopyasından okundu)
7. Kurulun 04.09.2025 tarih ve 2025/1572 sayılı kararı (VERBİS istisnası). Özet şu ikincil kaynaktan okundu: https://www.alomaliye.com/2025/10/01/ozel-nitelikli-kisisel-veri-isleme-veri-sorumlularinin-verbise-kayit-yukumlulugune-iliskin-istisna-kriteri/. Önceki kararlar 2018/87 ve 2023/1154. ⚖️ kvkk.gov.tr'deki karar metniyle teyit edilmeli.
8. WhatsApp Business Global Data Transfer Addendum, son güncelleme 22.08.2025 — https://www.whatsapp.com/legal/DTA?lang=en (Bölüm 11, Türkiye SCCs)
9. Meta Supplementary Data Transfer Addendum — https://www.facebook.com/legal/terms/Privacy/Transfers
10. WhatsApp Cloud API, Registration, `data_localization_region` — https://developers.facebook.com/docs/whatsapp/cloud-api/reference/registration
11. WhatsApp Cloud API, Local storage — https://developers.facebook.com/docs/whatsapp/cloud-api/overview/local-storage
12. Kişisel Verilerin Silinmesi, Yok Edilmesi veya Anonim Hale Getirilmesi Hakkında Yönetmelik, RG 28.10.2017/30224 — https://www.kvkk.gov.tr/Icerik/5441/KISISEL-VERILERIN-SILINMESI-YOK-EDILMESI-VEYA-ANONIM-HALE-GETIRILMESI-HAKKINDA-YONETMELIK (m.5, 7, 11)

**Doğrulanamayanlar ve sınırlar:** 72 saat ihlal bildirimi süresi (Kurul 2019/10) ve 2021 WhatsApp kararı bu araştırmada birincil kaynaktan yeniden okunmadı. İYS/6563 ve sağlık reklam mevzuatı kapsam dışı bırakıldı. Kurul kararlarının arama kaydı/çağrı merkezi özelindeki içtihadı taranmadı. Bu konu avukata sorulacaklar listesine eklenmeli.
