
#!/bin/bash
set -euo pipefail

# ==========================================
# aMule - Apple Container
# ==========================================

# 项目目录
BASE="$HOME/Development/containers-app/container-amule"

# 下载目录
DOWNLOADS="$HOME/Downloads/aMule"

# 容器名称
NAME="amule"

# Docker 镜像
IMAGE="ngosang/amule:latest"

# Web 管理密码
WEBUI_PASSWORD="AMule"

# 时区
TIMEZONE="Asia/Shanghai"

# ==========================================
# 1. 创建目录
# ==========================================

mkdir -p "$BASE/config"
mkdir -p "$DOWNLOADS/incoming"
mkdir -p "$DOWNLOADS/temp"

echo "Project: $BASE"
echo "Downloads: $DOWNLOADS"

# ==========================================
# 2. 删除旧容器
# ==========================================

if container list --format '{{.Names}}' 2>/dev/null | grep -qx "$NAME"; then
    echo "Stopping old container..."
    container stop "$NAME" || true
    container delete "$NAME"
fi

# ==========================================
# 3. 启动容器
# ==========================================

echo "Starting aMule..."

container run -d \
    --name "$NAME" \
    -e "PUID=$(id -u)" \
    -e "PGID=$(id -g)" \
    -e "TZ=$TIMEZONE" \
    -e "WEBUI_PWD=$WEBUI_PASSWORD" \
    -e "INCOMING_DIR=/downloads/incoming" \
    -e "TEMP_DIR=/downloads/temp" \
    -p 4711:4711 \
    -p 4712:4712 \
    -p 4662:4662 \
    -p 4665:4665/udp \
    -p 4672:4672/udp \
    --mount "type=bind,source=$BASE/config,target=/home/amule/.aMule" \
    --mount "type=bind,source=$DOWNLOADS,target=/downloads" \
    "$IMAGE"

echo "=========================================="
echo "aMule started!"
echo "Web UI: http://localhost:4711"
echo "Download: $DOWNLOADS/incoming"
echo "=========================================="
