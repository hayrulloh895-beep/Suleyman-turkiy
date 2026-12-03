#!/usr/bin/env bash
# Botni Ubuntu/Debian serverda (VPS) 24/7 ishlatish.
# Bot systemd xizmati sifatida o'rnatiladi: server qayta yoqilsa ham, bot xato bilan
# to'xtasa ham 10 soniyada o'zi qayta ishga tushadi.
#
# Ishlatish (bot papkasi ichida):   sudo bash deploy/install.sh
set -euo pipefail

cd "$(dirname "$0")/.."
APP_DIR="$(pwd)"
SERVICE=navbat-bot
RUN_USER="${SUDO_USER:-root}"

if [ "$(id -u)" -ne 0 ]; then
    echo "Root huquqi kerak. Shunday ishga tushiring:  sudo bash deploy/install.sh"
    exit 1
fi
if [ ! -f .env ]; then
    echo "[XATO] .env fayli topilmadi ($APP_DIR/.env)"
    exit 1
fi
if grep -q "BU_YERGA" .env; then
    echo "[XATO] .env to'ldirilmagan: BU_YERGA... degan joylarni tuzating (nano .env)"
    exit 1
fi
sed -i 's/\r$//' .env   # Windows'da yozilgan .env bo'lsa — qator oxirlarini tuzatish

echo "=== 1/4 Python o'rnatilmoqda ==="
apt-get update -y
apt-get install -y python3 python3-venv python3-pip

echo "=== 2/4 Kutubxonalar o'rnatilmoqda ==="
rm -rf .venv                      # Windows'dan ko'chirilgan .venv Linux'da ishlamaydi
python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.txt
if grep -qE '^AUTO_BOOK=1' .env; then
    .venv/bin/python -m playwright install --with-deps chromium
fi
mkdir -p data
chown -R "$RUN_USER":"$RUN_USER" "$APP_DIR"

echo "=== 3/4 Xizmat yaratilmoqda ($SERVICE) ==="
cat > /etc/systemd/system/$SERVICE.service <<EOF
[Unit]
Description=Telegram bot: Очередь на границе
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=$RUN_USER
WorkingDirectory=$APP_DIR
Environment=PYTHONUNBUFFERED=1
ExecStart=$APP_DIR/.venv/bin/python -m bot.main
Restart=always
RestartSec=10
# 2 = .env da xato (token noto'g'ri) — bunda qayta urinmaydi
RestartPreventExitStatus=2

[Install]
WantedBy=multi-user.target
EOF

echo "=== 4/4 Ishga tushirilmoqda ==="
systemctl daemon-reload
systemctl enable "$SERVICE" >/dev/null
systemctl restart "$SERVICE"
sleep 8
systemctl --no-pager --lines=0 status "$SERVICE" || true
echo
journalctl -u "$SERVICE" -n 15 --no-pager || true
echo
echo "Tayyor! Bot 24/7 ishlaydi. Foydali buyruqlar:"
echo "  sudo systemctl status $SERVICE     — holati"
echo "  sudo journalctl -u $SERVICE -f     — jonli loglar (chiqish: Ctrl+C)"
echo "  sudo systemctl restart $SERVICE    — .env o'zgarganda qayta ishga tushirish"
echo "  sudo systemctl stop $SERVICE       — to'xtatish"
