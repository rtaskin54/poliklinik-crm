# Poliklinik Çağrı Merkezi CRM (demo)

Django 5.2 + PostgreSQL + HTMX. Yalnızca sahte veriyle çalışan demo.

## Docker Compose ile

```sh
cp .env.example .env        # değerleri doldurun
docker compose up --build
docker compose exec web python manage.py demo_hesaplari   # 1 Yönetici + 3 Temsilci, şifre DEMO_SIFRESI
docker compose exec web python manage.py demo_verisi      # TÜM veriyi silip 30 günlük sahte geçmiş kurar
docker compose exec web python manage.py test
```

Uygulama: http://127.0.0.1:8000 — Şube ve doktor listesi `/yonetim/` altında.

## Docker'sız (yerel geliştirme)

`DATABASE_URL` tanımlı değilse SQLite kullanılır.

```sh
uv sync
DJANGO_DEBUG=1 uv run python manage.py migrate
DJANGO_DEBUG=1 uv run python manage.py demo_hesaplari --sifre <şifre>
DJANGO_DEBUG=1 uv run python manage.py test
```

## Kanal girişleri

Her gelen Temas `crm.temas_girisi.temas_al()` üzerinden geçer: Kişiyi telefonla bulur ya da oluşturur, Başvuru kurallarını uygular ve sorumlu Temsilciyi atar. Gerçek WhatsApp, santral ve form entegrasyonları kendi olaylarını `GelenTemas`'a çeviren ince bağdaştırıcılar olarak buraya takılır.

Demoda kanalların yerini **Temas simülatörü** tutar (`crm/simulator.py`): her ekranın sağ alt köşesindeki "Demo: Temas üret" formu kanal seçtirir, boş alanları uydurma veriyle doldurur ve Teması aynı `temas_al()` girişinden geçirir.

## Demo verisi

`demo_verisi` komutu Kişileri, Başvuruları, Temasları, Randevuları, Şubeleri, doktorları ve **tüm Kullanıcıları** siler; demo hesaplarını (şifre `DEMO_SIFRESI` ya da `--sifre`), 3 Şubeyi, doktorları ve son 30 günün sahte geçmişini kurar: farklı kanal ve kampanyalardan Temaslar, aşama geçişleri, verilen / gelen / gelmeyen Randevular ve son dakikalarda yanıt bekleyen birkaç iş. Geri bildirimlere dokunmaz. Telefonlar `0500 000 xx xx` aralığındandır; adlar uydurmadır.

Sunucuda, toplantıdan hemen önce (geçmiş "şimdi"ye göre üretilir):

```sh
cd /srv/crm && docker compose exec web python manage.py demo_verisi --noinput
```

`--tohum N` aynı veriyi yeniden üretir, `--gun N` geçmişin uzunluğunu değiştirir.

## Demo sunucusu ve yayın

Demo, Türkiye'deki tek bir VPS'te aynı Compose yığınıyla, önünde Caddy (otomatik SSL) ile çalışır.

- **Kurulum (bir kez):** `deploy/sunucu-kurulum.sh` temiz bir Ubuntu 24.04'ü hazırlar: Docker, güvenlik duvarı, yalnızca anahtarla SSH, `yayin` kullanıcısı, `/srv/crm` altında depo ve sırları sunucuda üretilen `.env`.
- **Yayın:** `main`'e her push'ta GitHub Actions testleri Compose içinde çalıştırır, geçerse sunucuya SSH ile bağlanır. Bu anahtar sunucuda yalnızca `deploy/yayinla.sh`'i çalıştırabilir.
- **GitHub'da yalnızca:** `SUNUCU_ADRESI` ve `SSH_ANAHTARI` (Secrets), `SUNUCU_HOST_ANAHTARI` (Variables; sunucunun açık host anahtarı, sır değil). Canlı ortamın sırları yalnızca sunucudaki `.env`'dedir.
