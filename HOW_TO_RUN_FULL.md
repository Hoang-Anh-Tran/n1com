# 🏥 HealthMart AI — Hướng dẫn chạy dự án (Local Development)

Tài liệu này tổng hợp lại toàn bộ các lệnh cần thiết để khởi chạy dự án HealthMart AI trên môi trường Local thông qua Terminal.

Dự án là sự kết hợp của một hệ thống **Microservices (Node.js)** và hệ thống **Trí tuệ Nhân tạo phân tích dữ liệu (Python)**.

---

## Cách 1: Chạy một chạm bằng Docker

```bash
cd /home/hoanganh12/Downloads/Cinnamon/E-commerce/kiemtra01
docker-compose up --build -d
```
*(Để tắt: `docker-compose down`)*

---

## Cách 2: Chạy thủ công từng Service (6 Terminal)

### 1. Khởi động Database (Bắt buộc)
```bash
cd /home/hoanganh12/Downloads/Cinnamon/E-commerce/kiemtra01
docker-compose up -d mysql postgres
```

### 2. Khởi chạy Product Service (thay thế medicine + equipment)
```bash
# Terminal 1:
cd kiemtra01/product-service
npm install && npm start
# 👉 Cổng: 3003
# 📦 10 danh mục: medicine, equipment, supplement, personal_care,
#    mother_baby, herbal, dental, optical, orthopedic, test_kit
```

Seed dữ liệu mẫu (40 sản phẩm, chạy 1 lần):
```bash
cd kiemtra01/product-service && npm run seed
```

### 3. Khởi chạy Customer Service
```bash
# Terminal 2:
cd kiemtra01/customer-service
npm install && npm start
# 👉 Cổng: 3001
```

### 4. Khởi chạy Staff Service
```bash
# Terminal 3:
cd kiemtra01/staff-service
npm install && npm start
# 👉 Cổng: 3002
```

### 5. Khởi chạy API Gateway
```bash
# Terminal 4:
cd kiemtra01/api-gateway
npm install && npm start
# 👉 Cổng: 3000
```

### 6. Khởi chạy Frontend
```bash
# Terminal 5:
cd kiemtra01/frontend
npx serve -l 8080 .
# 👉 Cổng: 8080
```

### 7. Khởi chạy AI Analytics (Python)
```bash
# Terminal 6:
cd /home/hoanganh12/Downloads/Cinnamon/E-commerce
pip install -r requirements.txt
python main.py
# 👉 Cổng: 8000
```

---

## 🌐 Danh sách Cổng truy cập

| Địa chỉ | Chức năng |
|---------|-----------|
| `http://localhost:8080` | **Trang Web HealthMart** (Client) |
| `http://localhost:8080/staff.html` | Trang quản lý Dược sĩ / Bác sĩ |
| `http://localhost:3000/api-docs` | Tài liệu API Gateway (Swagger) |
| `http://localhost:3003/api-docs` | Tài liệu API Product Service |
| `http://localhost:8000/docs` | Tài liệu API AI Python (FastAPI) |

## 📦 10 Danh mục sản phẩm Healthcare

| Danh mục | Emoji | Ví dụ |
|---------|-------|-------|
| medicine | 💊 | Paracetamol, Vitamin C |
| equipment | 🩺 | Máy đo huyết áp, nhiệt kế |
| supplement | 🧬 | Omega-3, Collagen |
| personal_care | 🧴 | Kem chống nắng, sữa rửa mặt |
| mother_baby | 👶 | Sữa công thức, tã Merries |
| herbal | 🌿 | An cung, trà Atiso |
| dental | 🦷 | Bàn chải điện, nước súc miệng |
| optical | 👁️ | Kính áp tròng, nước mắt nhân tạo |
| orthopedic | 🦴 | Đai lưng, nẹp khớp |
| test_kit | 🧪 | Test COVID, que thử thai |

> ⚠️ **Lưu ý:** `medicine-service` (3003) và `equipment-service` (3004) cũ đã được gộp thành `product-service` (3003). Không cần chạy 2 service riêng nữa.
