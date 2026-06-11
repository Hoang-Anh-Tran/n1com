# 🏥 Báo cáo Hệ thống HealthMart AI (Healthcare E-commerce)

Hệ thống HealthMart AI là một nền tảng thương mại điện tử chuyên biệt về lĩnh vực y tế và chăm sóc sức khỏe, được chuyển đổi từ hệ thống legacy (TechStore) sang kiến trúc Microservices hiện đại, linh hoạt và có khả năng mở rộng cao.

---

## 1. Kiến trúc Hệ thống (Microservices Architecture)

Hệ thống được thiết kế theo mô hình Microservices, giúp tách biệt các luồng nghiệp vụ và dễ dàng bảo trì.

| Service | Port | Chức năng | Database |
|---------|------|-----------|----------|
| **API Gateway** | 3000 | Điểm truy cập duy nhất, định tuyến request đến các service tương ứng. | - |
| **Product Service** | 3003 | Quản lý kho hàng của 10 danh mục sản phẩm y tế. Hợp nhất từ Medicine & Equipment Service. | PostgreSQL (JSONB) |
| **Customer Service** | 3001 | Quản lý đăng ký, đăng nhập và giỏ hàng của khách hàng. | MySQL |
| **Staff Service** | 3002 | Quản lý dashboard cho nhân viên, quản trị kho và thống kê. | MySQL |
| **AI Analytics** | 8000 | Cung cấp các tính năng AI, chat widget tư vấn sản phẩm (Python/FastAPI). | - |
| **Frontend** | 8080 | Giao diện người dùng (Customer) và Quản trị (Staff). | - |

---

## 2. Quá trình Hợp nhất Product Service

Một bước ngoặt quan trọng trong quá trình refactor là việc hợp nhất các service chuyên biệt thành một **Unified Product Service**.

- **Trước đây**: Có 2 service riêng biệt là `medicine-service` và `equipment-service`.
- **Hiện tại**: Hợp nhất thành 1 `product-service`, hỗ trợ **10 danh mục** y tế nhờ sử dụng cột **JSONB `attributes`** trong PostgreSQL. Điều này cho phép lưu trữ các thuộc tính linh hoạt (VD: "Thành phần" cho thuốc, "Độ chính xác" cho thiết bị đo) mà không cần thay đổi cấu trúc bảng.

### 10 Danh mục sản phẩm hiện có:
1.  **Thuốc & TPCN** (medicine)
2.  **Thiết bị y tế** (equipment)
3.  **Thực phẩm bổ sung** (supplement)
4.  **Chăm sóc cá nhân** (personal_care)
5.  **Mẹ & Bé** (mother_baby)
6.  **Đông y** (herbal)
7.  **Răng miệng** (dental)
8.  **Mắt & Thị lực** (optical)
9.  **Chỉnh hình** (orthopedic)
10. **Xét nghiệm** (test_kit)

---

## 3. Tính năng Nổi bật

### 🛒 Cổng khách hàng (Customer Portal)
- Giao diện hiện đại, chuyên nghiệp với chủ đề y tế (Blue/Green).
- Sidebar 10 danh mục giúp người dùng lọc sản phẩm nhanh chóng.
- Hệ thống tìm kiếm theo tên, thương hiệu và mô tả.
- AI Chat Widget hỗ trợ tư vấn sức khỏe và sản phẩm ngay trên giao diện.

### 🩺 Cổng nhân viên (Staff Portal)
- Dashboard tổng thể về số lượng tồn kho và các sản phẩm mới nhập.
- Quản lý kho riêng biệt cho cả 10 danh mục.
- Form thêm sản phẩm thông minh: Tự động hiển thị các trường nhập dữ liệu dựa theo danh mục được chọn (Dynamic Fields).
- Đồng bộ hóa dữ liệu thời gian thực thông qua API Gateway.

---

## 4. Công nghệ Sử dụng (Tech Stack)

- **Backend**: Node.js, Express.
- **AI/FastAPI**: Python, PyTorch (fine-tune model tư vấn).
- **Frontend**: HTML5, Vanilla CSS, JavaScript (ES6+).
- **Database**:
  - **MySQL**: Phù hợp cho dữ liệu quan hệ chặt chẽ như Auth, Cart.
  - **PostgreSQL**: Phù hợp cho dữ liệu sản phẩm đa dạng nhờ tính năng JSONB.
- **DevOps**: Docker & Docker Compose để triển khai nhất quán trên mọi môi trường.

---

## 5. Hướng dẫn Triển khai (Report Overview)

Dự án đã được tối ưu hóa để chạy chỉ với 1 lệnh Docker:
```bash
docker-compose up --build
```
Hoặc chạy thủ công theo hướng dẫn chi tiết tại [HOW_TO_RUN_FULL.md](file:///home/hoanganh12/Downloads/Cinnamon/E-commerce/HOW_TO_RUN_FULL.md).

---

**Kết luận**: Hệ thống HealthMart AI đã hoàn thành giai đoạn tái cấu trúc cốt lõi, từ một TechStore cơ bản thành một hệ thống E-commerce Healthcare chuyên sâu với khả năng quản lý sản phẩm đa dạng và tích hợp trí tuệ nhân tạo.
