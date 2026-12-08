# Türkiye VPS ve nesne depolama sağlayıcısı seçimi

Araştırma notu: [#15](https://github.com/rtaskin54/poliklinik-crm/issues/15). Bağlam: [#7 Teknoloji yığını ve barındırma](https://github.com/rtaskin54/poliklinik-crm/issues/7).
Tarih: 2026-12-08. Fiyatlar sağlayıcı sitelerinden o gün okunmuştur, **KDV hariçtir** (%20 KDV eklenir). TL fiyatlar kura göre sık değişir.

## İhtiyaç (özet)

- Tek VPS, ~4 vCPU / 8 GB RAM, Türkiye'de (tercihen İstanbul) veri merkezi.
- Türkiye'de **S3 uyumlu nesne depolama**: çağrı kayıtları ~1,5 GB/gün, ~500 GB/yıl büyüme (django-storages + boto3).
- Günlük şifreli DB yedeği **farklı bir Türkiye konumuna**.
- Anlık görüntü (snapshot) / imaj yedeği.
- KVKK: sağlık verisi (özel nitelikli). Veri Türkiye'de kalmalı, yurt dışı alt işleyen olmamalı, veri işleyen sözleşmesi (DPA) imzalanabilmeli.

## Karşılaştırma

| | sunucu.com.tr | CloudRUX | Narbulut (NOSS) | Turkcell (Bulut / nDepo) | Türk Telekom Bulut |
|---|---|---|---|---|---|
| TR veri merkezi | İstanbul, Star of Bosphorus DC, Tier III [1] | "Türkiye'de Tier III+", "coğrafi yedekli"; şehir/tesis adı yok [5][7] | Birincil İstanbul + adı verilmeyen ikinci konum [9] | İki veri merkezi (adı yok) [10] | Var; güncel resmi ayrıntıya ulaşılamadı |
| 4 vCPU / 8 GB VPS | **₺1.531/ay** (120 GB NVMe, 1 IPv4, adil kullanım trafik) [2] | **₺4.730/ay** "Professional" (100 GB SSD + Veeam yedek, 50 Mbps) [6] | VPS yok (yalnız depolama/yedek) | Teklif usulü | Teklif usulü |
| TR'de S3 uyumlu nesne depolama | Var, İstanbul `tr-ist-1`, Ceph, SigV4 [3][4] | Var, "tam S3 uyumlu" iddiası [5] | Var, "S3 uyumlu" [9] | nDepo nesne depolama; S3 uyumluluğu belirtilmemiş [10] | Resmi bilgi bulunamadı |
| Depolama fiyatı | 500 GB **₺816/ay** (1 TB indirme dahil), 1 TB **₺1.428/ay** (2 TB indirme dahil); aşım indirme $0,01/GB; yükleme/istek ücretsiz [3] | Standart **$0,015/GB/ay** (250 GB $3,90; 1 TB $14,90); Enterprise 1 TB $49 (Object Lock + 2 DC çoğaltma); depolanan kadar indirme dahil [5] | Fiyat yayımlanmıyor (iletişim formu) [9] | Teklif usulü [10] | — |
| Sürümleme / kilit | Sürümleme var; Object Lock yalnız GOVERNANCE (1–3.650 gün), COMPLIANCE yok [4] | Sürümleme var; Object Lock yalnız Enterprise [5] | Object Lock tüm paketlerde [9] | — | — |
| Snapshot / imaj yedeği | Snapshot TR'de kalır (ücret belirtilmemiş); günlük imaj yedeği ₺204/ay, 7 gün geriye [1][2] | Temel yedek dahil, Veeam lisansı pakette; BaaS ayrıca [6][7] | — | — | — |
| İkinci TR konumu | **Yok** (ikinci konum Strasbourg = yurt dışı) [3] | "Coğrafi yedekli" DC'ler; Enterprise S3'te 2 DC çoğaltma [5][7] | Eşzamanlı ikinci konum [9] | 2 DC [10] | — |
| KVKK / DPA | Veri TR'de kalır; "KVKK lokalizasyon uygunluk yazısı verilebilir"; DPA sayfada yok [2] | "KVKK ve GDPR uyumlu", ISO 27001/27701; DPA sayfada yok [7] | 6698 sayılı Kanun'a atıf, veri %100 TR'de; DPA yok [9] | Yazılı bilgi yok | — |
| API / self-servis | Self-servis sipariş; S3 belgeleri ayrıntılı ve dürüst (desteklenmeyenler listeli) [4]; VPS sağlama API'si belirtilmemiş | Fiyat hesaplayıcı var; S3 için boto3/rclone örnekleri [5]; VPS API'si belirtilmemiş | Satış üzerinden | Kurumsal temsilci üzerinden [10] | Satış üzerinden |
| Destek | Belirtilmemiş; yönetimli sunucu ek $29/ay [1] | 7/24 izleme ve destek, %99,9 SLA [7] | — | Kurumsal | Kurumsal |

Elenenler: Hetzner, DigitalOcean vb. (TR'de veri merkezi yok). Turkcell ve Türk Telekom kurumsal teklif usulüyle çalışıyor, fiyat yayımlamıyor ve S3 uyumluluğu resmi sayfalarda doğrulanamadı; küçük bir poliklinik için satış süreci ve maliyet belirsiz. Natro, Turhost, Radore, İsimtescil, Güzel Hosting, Netinternet için bu araştırmada TR'de S3 uyumlu nesne depolama sunduğunu gösteren birincil kaynak bulunamadı.

## Öneri

**Birincil: sunucu.com.tr (VPS + nesne depolama, İstanbul) + CloudRUX S3 (ikinci TR konumu, yedek hedefi).**

- VPS: Bulut Sunucu #2, 4 vCPU / 8 GB / 120 GB NVMe, ₺1.531/ay [2].
- Kayıt arşivi: sunucu.com.tr Object Storage, İstanbul `tr-ist-1`. 1. yıl 500 GB paket (₺816/ay), 2. yılda 1 TB (₺1.428/ay) [3]. Sürümleme açık, GOVERNANCE kilidi ile yanlışlıkla silmeye karşı koruma. Şifreleme istemci tarafında (uygulama) yapılır; sağlayıcının SSE ayarı API'den yönetilemediği için buna güvenilmez [4].
- İmaj yedeği: günlük imaj yedeği ₺204/ay [1].
- Günlük şifreli DB yedeği: **farklı şirket ve farklı veri merkezi** olan CloudRUX S3 Standart'a ($0,015/GB; 250 GB $3,90/ay) [5]. Böylece tek sağlayıcı/tek DC arızasına karşı ayrı bir TR kopyası olur.
- Tahmini aylık (KDV hariç, 1. yıl): ₺1.531 + ₺816 + ₺204 + ~$3,90 (≈ ₺195) ≈ **₺2.750/ay**; 2. yıl 1 TB'a geçince ≈ **₺3.360/ay**.

Neden: TR'de tesis adıyla açıklanmış veri merkezi, yayımlanmış ve şeffaf fiyat, self-servis, desteklenen/desteklenmeyen S3 işlemlerini açıkça listeleyen belgeler (django-storages için gereken multipart ve presigned URL var) [4], en düşük VPS fiyatı.

**Yedek (fallback): CloudRUX tek sağlayıcı olarak.** 4 vCPU / 8 GB "Professional" ₺4.730/ay (Veeam yedek dahil) [6] + S3 Standart ($0,015/GB) ya da 2 DC çoğaltmalı Enterprise ($49/ay, 1 TB) [5]. Daha pahalı ama ikinci TR DC'si, %99,9 SLA ve ISO 27001/27701 tek sözleşmede [7].

## Açık riskler / doğrulanacaklar

1. **DPA hiçbir sağlayıcının sitesinde yayımlanmıyor.** Sipariş öncesi her iki sağlayıcıdan KVKK veri işleyen sözleşmesi ve alt işleyen listesi (yurt dışı alt işleyen olmadığının yazılı teyidi) istenmeli. sunucu.com.tr "uygunluk yazısı" verebildiğini söylüyor [2]. Verilmezse sağlayıcı değişir.
2. **sunucu.com.tr'nin tek TR konumu var** (İstanbul). İkinci TR konumu şartı ancak ikinci bir sağlayıcıyla (CloudRUX) karşılanıyor; iki fatura, iki sözleşme.
3. **CloudRUX veri merkezi şehir/tesis adlarını vermiyor** [5][7]. "Coğrafi yedekli" iddiası ve sunucu.com.tr ile aynı binada olmadığı yazılı teyit edilmeli.
4. Snapshot ücreti/adedi ve VPS sağlama API'si sunucu.com.tr sitesinde yok [2]; destek kanalı ve yanıt süresi sorulmalı.
5. Fiyatlar TL ve kura bağlı, saatlik güncelleniyor [1]; bütçe ±%20 oynayabilir. Yıllık ödemede sunucu.com.tr 2 ay indirim veriyor [3].
6. Object Lock yalnız GOVERNANCE kipinde; yetkili anahtar silebilir [4]. Fidye yazılımına karşı asıl koruma ikinci sağlayıcıdaki ayrı yedek ve ayrı anahtarlardır.

## Kaynaklar

1. sunucu.com.tr ana sayfa (şirket, DC, ürün fiyatları, yedekleme): https://sunucu.com.tr/ — fiyat kaynağı https://sunucu.com.tr/fiyatlar.json
2. sunucu.com.tr Bulut Sunucu: https://sunucu.com.tr/bulut-sunucu
3. sunucu.com.tr Object Storage: https://sunucu.com.tr/nesne-depolama
4. sunucu.com.tr Object Storage belgeleri ve S3 uyumluluğu: https://sunucu.com.tr/nesne-depolama/belgeler , https://sunucu.com.tr/nesne-depolama/belgeler/s3-uyumlulugu
5. CloudRUX S3: https://www.cloudrux.com/tr/bulut/s3
6. CloudRUX fiyatlandırma: https://www.cloudrux.com/tr/fiyatlandirma
7. CloudRUX ana sayfa ve VPS: https://www.cloudrux.com/tr , https://www.cloudrux.com/tr/bulut/vps
8. sunucu.com.tr Yedekleme: https://sunucu.com.tr/yedekleme
9. Narbulut NOSS: https://narbulut.com/en/narbulut-object-storage-service-noss-s3/
10. Turkcell nDepo: https://www.turkcell.com.tr/kurumsal/dijital-is-servisleri/bulut-servisleri/turkcell-ndepo
