#!/bin/bash
echo "╔══════════════════════════════════════════════════════════╗"
echo "║  🚀 E-Commerce Microservices — Local Development         ║"
echo "║  Django + FastAPI + MySQL + PostgreSQL                   ║"
echo "╚══════════════════════════════════════════════════════════╝"

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$ROOT_DIR/logs"

# ─── Kill previous instances ───
echo ""
echo "🔄 Dừng các services cũ..."
fuser -k 8000/tcp 8001/tcp 8002/tcp 8003/tcp 8004/tcp 8005/tcp 8006/tcp 8007/tcp 8008/tcp 3000/tcp 3001/tcp 2>/dev/null
sleep 1

# ─── Activate venv ───
VENV="$ROOT_DIR/.venv/bin"
if [ -f "$VENV/python" ]; then
    export PATH="$VENV:$PATH"
    echo "✓ venv activated ($($VENV/python --version 2>&1))"
else
    echo "⚠ .venv not found, using system Python"
fi

# Load .env
if [ -f "$ROOT_DIR/.env" ]; then
    set -a; source "$ROOT_DIR/.env"; set +a
    echo "✓ .env loaded"
fi

# ─── Start Django Services ───
echo ""

echo "[1/10] 👤 User Service (Django + MySQL, Port 8000)..."
cd "$ROOT_DIR/services/user-service"
nohup python manage.py runserver 0.0.0.0:8000 > "$ROOT_DIR/logs/user_service.log" 2>&1 &
echo "   PID: $!"

echo "[2/10] 🛍️  Product Service (Django + PostgreSQL, Port 8001)..."
cd "$ROOT_DIR/services/product-service"
nohup python manage.py runserver 0.0.0.0:8001 > "$ROOT_DIR/logs/product_service.log" 2>&1 &
echo "   PID: $!"

echo "[3/10] 🛒 Cart Service (Django + MySQL, Port 8002)..."
cd "$ROOT_DIR/services/cart-service"
nohup python manage.py runserver 0.0.0.0:8002 > "$ROOT_DIR/logs/cart_service.log" 2>&1 &
echo "   PID: $!"

echo "[4/10] 📦 Order Service (Django + PostgreSQL, Port 8003)..."
cd "$ROOT_DIR/services/order-service"
nohup python manage.py runserver 0.0.0.0:8003 > "$ROOT_DIR/logs/order_service.log" 2>&1 &
echo "   PID: $!"

echo "[5/10] 💳 Payment Service (Django + MySQL, Port 8004)..."
cd "$ROOT_DIR/services/payment-service"
nohup python manage.py runserver 0.0.0.0:8004 > "$ROOT_DIR/logs/payment_service.log" 2>&1 &
echo "   PID: $!"

echo "[6/10] 🚚 Shipping Service (Django + MySQL, Port 8005)..."
cd "$ROOT_DIR/services/shipping-service"
nohup python manage.py runserver 0.0.0.0:8005 > "$ROOT_DIR/logs/shipping_service.log" 2>&1 &
echo "   PID: $!"

# ─── Start AI Services (FastAPI) ───
echo "[7/10] 🤖 AI Analytics Service (FastAPI, Port 8006)..."
cd "$ROOT_DIR/services/ai-service/analytics"
nohup python -m uvicorn main:app --host 0.0.0.0 --port 8006 --reload > "$ROOT_DIR/logs/analytics_service.log" 2>&1 &
echo "   PID: $!"

echo "[8/10] 💬 AI Chat Service (FastAPI, Port 8007)..."
cd "$ROOT_DIR/services/ai-service/chat"
nohup python -m uvicorn main:app --host 0.0.0.0 --port 8007 --reload > "$ROOT_DIR/logs/chat_service.log" 2>&1 &
echo "   PID: $!"

echo "[9/10] 🌐 User Frontend (Port 3000)..."
cd "$ROOT_DIR/frontend-user"
nohup python3 -m http.server 3000 > "$ROOT_DIR/logs/user_ui.log" 2>&1 &
echo "   PID: $!"

echo "[10/10] 📊 Admin Dashboard (Port 3001)..."
cd "$ROOT_DIR/frontend"
nohup python3 -m http.server 3001 > "$ROOT_DIR/logs/admin_ui.log" 2>&1 &
echo "   PID: $!"

# ─── Wait & Health Check ───
echo ""
echo "⏳ Đợi services khởi động (5s)..."
sleep 5

echo ""
echo "🔍 Kiểm tra services..."
check_service() {
    local name=$1
    local url=$2
    if curl -s --max-time 3 "$url" > /dev/null 2>&1; then
        echo "   ✅ $name"
    else
        echo "   ⏳ $name (đang khởi động...)"
    fi
}

check_service "User Service     :8000" "http://localhost:8000/health"
check_service "Product Service  :8001" "http://localhost:8001/health"
check_service "Cart Service     :8002" "http://localhost:8002/health"
check_service "Order Service    :8003" "http://localhost:8003/health"
check_service "Payment Service  :8004" "http://localhost:8004/health"
check_service "Shipping Service :8005" "http://localhost:8005/health"
check_service "Analytics AI     :8006" "http://localhost:8006/health"
check_service "Chat AI          :8007" "http://localhost:8007/health"
check_service "User Frontend    :3000" "http://localhost:3000"
check_service "Admin Dashboard  :3001" "http://localhost:3001"

echo ""
echo "╔══════════════════════════════════════════════════════════╗"
echo "║  ✅ HỆ THỐNG ĐÃ SẴN SÀNG!                              ║"
echo "╠══════════════════════════════════════════════════════════╣"
echo "║  Django Services (DRF):                                  ║"
echo "║  👤 User:     http://localhost:8000/auth/               ║"
echo "║  🛍️  Product:  http://localhost:8001/products/           ║"
echo "║  🛒 Cart:     http://localhost:8002/cart/                ║"
echo "║  📦 Order:    http://localhost:8003/orders/              ║"
echo "║  💳 Payment:  http://localhost:8004/payment/             ║"
echo "║  🚚 Shipping: http://localhost:8005/shipping/            ║"
echo "╠══════════════════════════════════════════════════════════╣"
echo "║  AI Services (FastAPI):                                  ║"
echo "║  🤖 Analytics: http://localhost:8006/docs               ║"
echo "║  💬 Chat:      http://localhost:8007/docs               ║"
echo "╠══════════════════════════════════════════════════════════╣"
echo "║  Frontends:                                              ║"
echo "║  🌐 Mua sắm:   http://localhost:3000                    ║"
echo "║  📊 Dashboard:  http://localhost:3001                    ║"
echo "╠══════════════════════════════════════════════════════════╣"
echo "║  📋 Logs: $ROOT_DIR/logs/"
echo "║  🛑 Tắt: fuser -k 8000/tcp 8001/tcp 8002/tcp \\         ║"
echo "║          8003/tcp 8004/tcp 8005/tcp 8006/tcp \\           ║"
echo "║          8007/tcp 3000/tcp 3001/tcp                      ║"
echo "╚══════════════════════════════════════════════════════════╝"
