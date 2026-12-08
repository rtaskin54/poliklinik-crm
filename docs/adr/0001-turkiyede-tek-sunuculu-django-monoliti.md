# Türkiye'de tek sunuculu Django monoliti, Redis yok, kişisel veri taşıyan yabancı SaaS yok

CRM sağlık verisi işliyor. KVKK'ya göre yurt dışında barındırma ya da yurt dışından erişim "aktarım" sayılıyor ve hiçbir ülke için yeterlilik kararı yok. Bu yüzden her yabancı tedarikçi için standart sözleşme imzalamak ve Kuruma bildirimde bulunmak gerekiyor. Geliştirici tek kişi ve süre bir ay. Buna göre sistemi Türkiye'deki tek bir VPS üzerinde, Docker Compose ile çalışan bir Django monoliti olarak kurduk: web, worker, PostgreSQL ve Caddy. Ekranlar sunucu tarafı şablonlar ve HTMX ile yapılıyor. Arka plan işleri django-q2 ile PostgreSQL üzerinden yürüyor. Ses kayıtları Türkiye'deki S3 uyumlu depolamada şifreli tutuluyor. Kişisel veri taşıyan hiçbir yabancı SaaS kullanılmıyor; buna Sentry SaaS, yabancı e-posta, analitik ve LLM servisleri dahil. Bu ölçekte (15 çalışan, günde 500-700 Başvuru) Redis'e, websocket'e ya da ayrı bir ön yüz uygulamasına ihtiyaç yok. Bunların her biri, izlenmesi gereken bir parça daha demek.

## Considered Options

- **Celery + Redis**: En yaygın çözüm. Ama ayrı bir servisi kurmak, yedeklemek ve izlemek gerekiyor. django-q2'nin ORM kuyruğu bu hacme yetiyor.
- **Django Channels ile anlık ekran açılması**: Gelen aramada Kişi kartı bunun yerine HTMX ile 2 saniyede bir yoklanıyor. Gecikme yetmezse sonradan Channels'a geçilebilir, çalışan ekranı değişmez.
- **Next.js + Supabase/Vercel, Laravel + Filament**: Hem öğrenme maliyeti var, hem de barındırma yurt dışında olduğu için aktarım yükü doğuyor.
- **Hazır açık kaynak CRM (EspoCRM, Frappe CRM)**: Entegrasyonlar (Verimor, WhatsApp BSP, Meta) ve Kişi/Başvuru modeli yine bize kalıyor. Üstüne yabancı bir kod tabanını öğrenmek gerekiyor.
- **Sentry SaaS ile hata izleme**: Yurt dışına aktarım sayılıyor. Hatalar bunun yerine sunucu loglarında tutuluyor ve uyarılar Türkiye'deki bir SMTP üzerinden e-postayla gidiyor.

## Consequences

- Kişisel veri işleyen yeni bir dış servis eklemek mimari bir karar sayılır. Bu durumda ya Türkiye'de bir alternatif bulunur ya da standart sözleşme imzalanıp Kuruma bildirim yapılır.
- Depo herkese açık ve GitHub Actions yalnızca kodu görür. Canlı ortamın sırları (`.env`) yalnızca sunucuda durur. GitHub Secrets'ta sadece deploy için SSH anahtarı ve sunucu adresi bulunur.
