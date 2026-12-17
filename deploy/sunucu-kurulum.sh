#!/usr/bin/env bash
# Temiz bir Ubuntu 24.04 VPS'i demo sunucusuna çevirir. root olarak, SSH anahtarıyla bağlanıp çalıştırın;
# tekrar çalıştırmak güvenlidir (var olan .env'e ve veritabanına dokunmaz).
#
#   ssh root@<sunucu> 'bash -s' -- <alan-adi> "<yayin-anahtari.pub içeriği>" < deploy/sunucu-kurulum.sh
#
# Sırlar (.env) yalnızca bu sunucuda üretilir ve durur; depoya ve GitHub'a gitmez.
set -euo pipefail

ALAN_ADI="${1:?alan adı gerekli}"
YAYIN_ANAHTARI="${2:?GitHub Actions'ın yayın anahtarının açık (public) hâli gerekli}"
DEPO=https://github.com/rtaskin54/poliklinik-crm.git
DIZIN=/srv/crm
KULLANICI=yayin

export DEBIAN_FRONTEND=noninteractive

echo "== Paketler"
apt-get update -q
apt-get upgrade -yq
apt-get install -yq ca-certificates curl git openssl ufw unattended-upgrades

echo "== Docker (resmi apt deposu)"
if ! command -v docker >/dev/null; then
  install -m 0755 -d /etc/apt/keyrings
  curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
  echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" \
    > /etc/apt/sources.list.d/docker.list
  apt-get update -q
  apt-get install -yq docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
fi

echo "== Güvenlik duvarı: yalnızca SSH, 80, 443"
ufw allow OpenSSH >/dev/null
ufw allow 80/tcp >/dev/null
ufw allow 443 >/dev/null
ufw --force enable

echo "== SSH: yalnızca anahtarla giriş"
cat > /etc/ssh/sshd_config.d/10-yalnizca-anahtar.conf <<'EOF'
PasswordAuthentication no
KbdInteractiveAuthentication no
PermitRootLogin prohibit-password
EOF
systemctl reload ssh

echo "== Yayın kullanıcısı ve depo"
id "$KULLANICI" >/dev/null 2>&1 || useradd --create-home --shell /bin/bash "$KULLANICI"
usermod -aG docker "$KULLANICI"
install -d -o "$KULLANICI" -g "$KULLANICI" "$DIZIN"
[ -d "$DIZIN/.git" ] || sudo -u "$KULLANICI" git clone --quiet "$DEPO" "$DIZIN"

if [ ! -f "$DIZIN/.env" ]; then
  echo "== .env üretiliyor"
  rastgele() { openssl rand -base64 48 | tr -dc 'A-Za-z0-9' | head -c "$1"; }
  cat > "$DIZIN/.env" <<EOF
DJANGO_SECRET_KEY=$(rastgele 50)
DJANGO_DEBUG=0
DJANGO_ALLOWED_HOSTS=$ALAN_ADI
DJANGO_CSRF_TRUSTED_ORIGINS=https://$ALAN_ADI
DJANGO_SECURE_COOKIES=1
POSTGRES_PASSWORD=$(rastgele 32)
DEMO_SIFRESI=$(rastgele 12)
MARKA_ADI=Örnek Poliklinik
DEMO_ALAN_ADI=$ALAN_ADI
COMPOSE_PROFILES=sunucu
EOF
  chown "$KULLANICI:$KULLANICI" "$DIZIN/.env"
  chmod 600 "$DIZIN/.env"
fi

echo "== Yayın anahtarı yalnızca deploy/yayinla.sh çalıştırabilir"
install -d -m 700 -o "$KULLANICI" -g "$KULLANICI" "/home/$KULLANICI/.ssh"
echo "command=\"$DIZIN/deploy/yayinla.sh\",restrict $YAYIN_ANAHTARI" > "/home/$KULLANICI/.ssh/authorized_keys"
chown "$KULLANICI:$KULLANICI" "/home/$KULLANICI/.ssh/authorized_keys"
chmod 600 "/home/$KULLANICI/.ssh/authorized_keys"

echo "== İlk yayın"
sudo -u "$KULLANICI" "$DIZIN/deploy/yayinla.sh"
sudo -u "$KULLANICI" sh -c "cd '$DIZIN' && docker compose exec -T web python manage.py demo_hesaplari"

echo
echo "Hazır: https://$ALAN_ADI"
echo "Sunucunun SSH host anahtarı (GitHub'da SUNUCU_HOST_ANAHTARI olarak girilecek):"
ssh-keyscan -t ed25519 "$ALAN_ADI" 2>/dev/null || true
