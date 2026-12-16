# Poliklinik Çağrı Merkezi CRM (demo)

Django 5.2 + PostgreSQL + HTMX. Yalnızca sahte veriyle çalışan demo.

## Docker Compose ile

```sh
cp .env.example .env        # değerleri doldurun
docker compose up --build
docker compose exec web python manage.py demo_hesaplari   # 1 Yönetici + 3 Temsilci, şifre DEMO_SIFRESI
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
