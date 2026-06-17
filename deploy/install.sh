#!/usr/bin/env bash
# Установка бота на Linux-сервер (Ubuntu/Debian).
# Запуск: sudo bash deploy/install.sh
set -euo pipefail

APP_DIR="/opt/tgBOT-valyrianst"
APP_USER="tgbot"
SERVICE_NAME="tgbot-valyrianst.service"
REPO_URL="https://github.com/SiteCraftorCPP/tgBOT-valyrianst.git"

if [[ "${EUID}" -ne 0 ]]; then
  echo "Запустите скрипт от root: sudo bash deploy/install.sh"
  exit 1
fi

apt-get update
apt-get install -y python3 python3-venv python3-pip git

if ! id "${APP_USER}" &>/dev/null; then
  useradd --system --home "${APP_DIR}" --shell /usr/sbin/nologin "${APP_USER}"
fi

if [[ ! -d "${APP_DIR}/.git" ]]; then
  git clone "${REPO_URL}" "${APP_DIR}"
else
  git -C "${APP_DIR}" pull --ff-only
fi

cd "${APP_DIR}"

if [[ ! -f .env ]]; then
  cp .env.example .env
  echo ""
  echo ">>> Создан ${APP_DIR}/.env — заполните TELEGRAM_BOT_TOKEN, ADMIN_IDS, REPORT_CHANNEL_ID"
  echo ">>> На проде TELEGRAM_PROXY должен быть пустым."
fi

python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.txt

mkdir -p voices audio
chown -R "${APP_USER}:${APP_USER}" "${APP_DIR}"

install -m 644 deploy/tgbot-valyrianst.service "/etc/systemd/system/${SERVICE_NAME}"
systemctl daemon-reload
systemctl enable "${SERVICE_NAME}"

echo ""
echo "Готово. Отредактируйте ${APP_DIR}/.env и выполните:"
echo "  sudo systemctl start ${SERVICE_NAME}"
echo "  sudo systemctl status ${SERVICE_NAME}"
echo "  sudo journalctl -u ${SERVICE_NAME} -f"
