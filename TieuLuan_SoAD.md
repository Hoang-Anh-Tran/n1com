# TIỂU LUẬN SoAD
## Kiến trúc và Thiết kế Phần mềm
*Tài liệu này dành cho sinh viên học môn SoAD tham khảo*

**Xây dựng Hệ thống E-Commerce theo Microservices và AI**
**GVHD**: Trần Đình Quế  
**Ngày**: 15 tháng 4 năm 2026


# Chương 1: Từ Monolithic đến Microservices và DDD

## 1.1 Giới thiệu Monolithic Architecture
### 1.1.1 Khái niệm
Monolithic Architecture (Kiến trúc nguyên khối) là mô hình thiết kế phần mềm truyền thống trong đó toàn bộ hệ thống (bao gồm giao diện người dùng - UI, logic nghiệp vụ - business logic, và truy cập cơ sở dữ liệu - database access) được xây dựng, đóng gói và triển khai như một khối thống nhất duy nhất. Mọi thành phần đều liên kết chặt chẽ và chia sẻ chung một bộ nhớ, không gian thực thi và cơ sở dữ liệu.

### 1.1.2 Cấu trúc điển hình
Một ứng dụng monolithic điển hình thường được chia thành các lớp (layers) nhưng vẫn hoạt động trong cùng một tiến trình (process):
- **Presentation Layer (UI)**: Lớp giao diện, xử lý các tương tác HTTP và hiển thị HTML/JSON.
- **Business Logic Layer**: Lớp chứa các quy tắc nghiệp vụ cốt lõi của ứng dụng.
- **Data Access Layer**: Lớp giao tiếp trực tiếp với cơ sở dữ liệu để lưu trữ và truy xuất dữ liệu.

### 1.1.3 Ví dụ thực tế
Trong một hệ thống e-commerce được xây dựng theo kiểu monolithic, tất cả các module sẽ nằm chung trong cùng một codebase:
- Module quản lý sản phẩm
- Module quản lý giỏ hàng
- Module thanh toán
- Module quản lý người dùng

Tất cả các module này sẽ được biên dịch và triển khai cùng nhau (thành một project duy nhất) và kết nối chung vào một Database.

### 1.1.4 Nhược điểm chi tiết
- **Khó mở rộng (Scalability)**: Nếu module xử lý Thanh toán cần nhiều tài nguyên CPU, ta không thể scale riêng nó mà phải nhân bản toàn bộ ứng dụng trên nhiều server, gây lãng phí.
- **Coupling cao**: Các module chia sẻ code và dữ liệu. Việc thay đổi một logic nhỏ ở module này có thể vô tình gây lỗi cho module khác.
- **Deploy rủi ro**: Một bản cập nhật nhỏ yêu cầu phải khởi động lại toàn bộ hệ thống.
- **Khó phát triển nhóm**: Rất nhiều người cùng làm việc trên một codebase gây ra xung đột mã nguồn (merge conflicts) liên tục.

### 1.1.5 Khi nào nên dùng Monolithic
- Tốt cho **hệ thống nhỏ**, ít tính năng.
- Tốt để xây dựng **MVP (Minimum Viable Product)** nhằm chứng minh mô hình kinh doanh nhanh chóng.
- Phù hợp với **Team ít người**.

## 1.2 Microservices Architecture
### 1.2.1 Khái niệm
Kiến trúc Microservices là một phương pháp tiếp cận trong đó ứng dụng lớn được chia nhỏ thành nhiều dịch vụ (services) nhỏ, hoạt động độc lập với nhau. Mỗi dịch vụ thực hiện một chức năng riêng biệt.

### 1.2.2 Đặc điểm
- **Mỗi service có database riêng**: Đảm bảo tính đóng gói và an toàn dữ liệu.
- **Giao tiếp qua API**: Giao tiếp thông qua các giao thức như RESTful HTTP hoặc gRPC.
- **Deploy độc lập**: Có thể cập nhật, triển khai một service mà không cần chạm đến hệ thống còn lại.

### 1.2.3 So sánh Monolithic vs Microservices
| Tiêu chí | Monolithic | Microservices |
|---|---|---|
| Deploy | Một lần cho toàn bộ | Nhiều lần, từng service một |
| Scale | Scale toàn hệ thống | Độc lập từng service |
| Coupling | Cao | Thấp |

### 1.2.4 Ưu điểm
- Scale độc lập từng service, tối ưu tài nguyên.
- Tăng tốc quá trình phát triển nhờ các team làm việc song song.
- Cực kỳ phù hợp cho hệ thống lớn và phức tạp.

### 1.2.5 Nhược điểm
- Làm phức tạp hệ thống ở góc độ mạng lưới và cơ sở hạ tầng.
- Phải quản lý Distributed System (hệ thống phân tán) phức tạp.
- Debug và tracking lỗi khó khăn hơn.

### 1.2.6 Nguyên tắc thiết kế
- **Single Responsibility**: Mỗi service chỉ làm một nhiệm vụ duy nhất.
- **Loose Coupling**: Giảm sự phụ thuộc giữa các thành phần.
- **High Cohesion**: Gom các thành phần liên quan chặt chẽ với nhau vào chung một vị trí.

## 1.3 Domain Driven Design (DDD)
### 1.3.1 Mục tiêu
DDD giúp lập trình viên và chuyên gia nghiệp vụ mô hình hóa hệ thống theo nghiệp vụ (business domain), hoàn toàn không phụ thuộc vào công nghệ được sử dụng bên dưới.

### 1.3.2 Các khái niệm cốt lõi
- **Entity**: Đối tượng có định danh (ID) duy nhất. Ví dụ: User, Product.
- **Value Object**: Không có ID, so sánh bằng giá trị, tính bất biến cao. Ví dụ: Address, Money.
- **Aggregate**: Một nhóm các entity và value object liên quan thao tác với nhau như một khối. Ví dụ: Order + OrderItem.
- **Bounded Context**: Ranh giới ngữ cảnh rõ ràng của domain. Ví dụ: User Context, Order Context.

### 1.3.3 Context Map
Sơ đồ thể hiện mối quan hệ giữa các bounded context:
- **Shared Kernel**: Phần lõi dùng chung giữa nhiều context.
- **Customer-Supplier**: Mối quan hệ cung - cầu giữa hệ thống hạ nguồn và hệ thống thượng nguồn.

### 1.3.4 DDD trong Microservices
- Mỗi bounded context sẽ tương đương với 1 microservice.
- Đặc biệt tránh việc chia service theo technical layer (ví dụ: cấm xây dựng "Database Service").

## 1.4 Case Study: Healthcare (Luyện Decomposition)
### 1.4.1 Mô tả bài toán
Hệ thống quản lý bệnh viện bao gồm các tính năng chính:
- Quản lý bệnh nhân
- Quản lý bác sĩ
- Đặt lịch khám

### 1.4.2 Bước 1: Xác định Domain
- Patient Management (Quản lý bệnh nhân)
- Doctor Management (Quản lý bác sĩ)
- Appointment Scheduling (Sắp xếp lịch khám)

### 1.4.3 Bước 2: Xác định Bounded Context
Tương ứng ta có các ranh giới:
- Patient Context
- Doctor Context
- Appointment Context

### 1.4.4 Bước 3: Phân rã thành Microservices
Từ Bounded Context, ta chốt được 3 service:
- Patient Service
- Doctor Service
- Appointment Service

### 1.4.5 Bước 4: Xác định quan hệ
- Service **Appointment** sẽ phụ thuộc vào **Patient** và **Doctor**.
- Chúng sẽ giao tiếp với nhau qua giao thức API.

### 1.4.6 Ví dụ API
- `GET /patients`
- `GET /doctors`
- `POST /appointments`

## 1.5 Kết luận
- Monolithic phù hợp hệ nhỏ.
- Microservices phù hợp hệ lớn.
- DDD là nền tảng tối quan trọng để phân rã hệ thống cho đúng chuẩn ngay từ đầu.

---

# Chương 2: Phát triển Hệ E-Commerce Microservices

## 2.1 Xác định yêu cầu
### 2.1.1 Functional Requirements
- Quản lý sản phẩm (hỗ trợ đa domain: book, electronics, fashion)
- Quản lý người dùng (các role: admin, staff, customer)
- Quản lý giỏ hàng (cart)
- Quản lý đặt hàng (order)
- Quản lý thanh toán (payment)
- Quản lý giao hàng (shipping)
- Tìm kiếm và gợi ý sản phẩm thông minh bằng AI

### 2.1.2 Non-functional Requirements
- **Scalability**: Scale từng service độc lập để đáp ứng tải linh hoạt.
- **High Availability**: Hệ thống luôn sẵn sàng, không chết vì một điểm yếu duy nhất.
- **Security**: Xác thực an toàn bằng JWT.
- **Maintainability**: Cấu trúc dễ bảo trì, dễ nâng cấp.

## 2.2 Phân rã hệ thống theo DDD
### 2.2.1 Bounded Context
Hệ thống được chia thành 6 context chính chạy bằng Django và 1 cụm AI chạy bằng FastAPI:
- User Context $\rightarrow$ `user-service` (Port 8000)
- Product Context $\rightarrow$ `product-service` (Port 8001)
- Cart Context $\rightarrow$ `cart-service` (Port 8002)
- Order Context $\rightarrow$ `order-service` (Port 8003)
- Payment Context $\rightarrow$ `payment-service` (Port 8004)
- Shipping Context $\rightarrow$ `shipping-service` (Port 8005)

### 2.2.2 Nguyên tắc
- Mỗi context sở hữu 1 database riêng biệt (Sử dụng kết hợp MySQL và PostgreSQL).
- Giao tiếp dữ liệu chéo giữa các database thực hiện qua REST API.

## 2.3 Thiết kế Product Service (Django)
Sử dụng **PostgreSQL** để hỗ trợ lưu trữ JSON linh hoạt cho thuộc tính sản phẩm.
### 2.3.1 Phân loại sản phẩm
- **Book**: sách giáo trình, sách tiểu thuyết.
- **Electronics**: mobile, laptop, tủ lạnh, máy điều hòa.
- **Fashion**: quần, áo, giày.

### 2.3.2 Model tổng quát
```python
class Category(models.Model):
    name = models.CharField(max_length=100)
    icon = models.CharField(max_length=255, null=True, blank=True)
    color = models.CharField(max_length=50, null=True, blank=True)

class Product(models.Model):
    name = models.CharField(max_length=255)
    price = models.FloatField()
    stock = models.IntegerField()
    category = models.ForeignKey(Category, on_delete=models.CASCADE)
    rating = models.FloatField(default=0)
    tags = models.JSONField(null=True, blank=True)
```

### 2.3.3 Chi tiết theo domain
**Book**
```python
class Book(models.Model):
    product = models.OneToOneField(Product, on_delete=models.CASCADE)
    author = models.CharField(max_length=255)
    isbn = models.CharField(max_length=20)
    pages = models.IntegerField(null=True, blank=True)
```

**Electronics**
```python
class Electronics(models.Model):
    product = models.OneToOneField(Product, on_delete=models.CASCADE)
    brand = models.CharField(max_length=100)
    warranty = models.IntegerField()
    specifications = models.JSONField(null=True, blank=True)
```

**Fashion**
```python
class Fashion(models.Model):
    product = models.OneToOneField(Product, on_delete=models.CASCADE)
    size = models.CharField(max_length=10)
    color = models.CharField(max_length=50)
    material = models.CharField(max_length=100, null=True, blank=True)
```

### 2.3.4 API
- `GET/POST /products/`: Lấy danh sách sản phẩm / Tạo mới.
- `GET/PUT/DELETE /products/<id>/`: Thao tác với sản phẩm cụ thể.
- `GET/POST /products/categories/`: Quản lý Category.

## 2.4 Thiết kế User Service (Django)
Sử dụng **MySQL** (database: `ecom_user`) để quản lý định danh.
### 2.4.1 Phân loại người dùng
- **Admin**: Toàn quyền thay đổi hệ thống.
- **Staff**: Nhân viên vận hành.
- **Customer**: Khách hàng trực tiếp mua hàng.

### 2.4.2 Model
Mở rộng từ `AbstractUser` của Django:
```python
from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    ROLE_CHOICES = (
        ('admin', 'Admin'),
        ('staff', 'Staff'),
        ('customer', 'Customer'),
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    phone = models.CharField(max_length=20, null=True, blank=True)
    address = models.TextField(null=True, blank=True)
    segment = models.CharField(max_length=50, null=True, blank=True)
    total_spent = models.FloatField(default=0)
    order_count = models.IntegerField(default=0)
```

### 2.4.3 Phân quyền (RBAC)
Được cấu hình thông qua `api/permissions.py`:
- `IsAdmin`, `IsStaff`, `IsCustomer`, `IsOwnerOrAdmin`.

### 2.4.4 API
- `POST /auth/register`: Đăng ký tài khoản (không cần Auth).
- `POST /auth/login`: Xác thực và cấp JWT token.
- `GET /users/`: Truy xuất danh sách người dùng (Admin only).
- `GET /users/me/`: Lấy profile hiện tại dựa vào JWT.

## 2.5 Thiết kế Cart Service
Sử dụng **MySQL** (database: `ecom_cart`).
### 2.5.1 Model
```python
class Cart(models.Model):
    user_id = models.IntegerField() # Lưu ID của User (cross-service ref)

class CartItem(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE)
    product_id = models.IntegerField() # ID từ product-service
    product_name = models.CharField(max_length=255)
    product_price = models.FloatField()
    quantity = models.IntegerField()
```

### 2.5.2 Logic
- Xử lý Add product vào cart.
- Update số lượng sản phẩm.
- Remove item khỏi giỏ hàng.

### 2.5.3 API
- `POST /cart/add`: Thêm sản phẩm.
- `GET /cart/?user_id=X`: Xem giỏ hàng.
- `DELETE /cart/remove`: Bỏ sản phẩm.

## 2.6 Thiết kế Order Service
Sử dụng **PostgreSQL** (database: `ecom_order`).
### 2.6.1 Model
```python
class Order(models.Model):
    user_id = models.IntegerField()
    total_price = models.FloatField()
    status = models.CharField(max_length=50) # pending->confirmed->paid->shipping->delivered
    shipping_address = models.TextField(null=True, blank=True)

class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE)
    product_id = models.IntegerField()
    product_name = models.CharField(max_length=255)
    price = models.FloatField()
    quantity = models.IntegerField()
```

### 2.6.2 Workflow
- Gọi API `POST /orders/create` để tạo order $\rightarrow$ backend sẽ gọi tiếp sang `payment-service`.
- Khi status cập nhật thành "paid" $\rightarrow$ backend gọi API sang `shipping-service` để khởi tạo mã vận đơn.

## 2.7 Thiết kế Payment Service
Sử dụng **MySQL** (database: `ecom_payment`).
### 2.7.1 Model
```python
class Payment(models.Model):
    order_id = models.IntegerField()
    amount = models.FloatField()
    status = models.CharField(max_length=50) # pending/success/failed
    method = models.CharField(max_length=50) # cod/bank/card/momo
    transaction_id = models.CharField(max_length=100, null=True, blank=True)
```

### 2.7.2 Trạng thái
- `Pending` (Chờ xử lý)
- `Success` (Thành công)
- `Failed` (Thất bại)

### 2.7.3 API
- `POST /payment/pay`: Khởi tạo phiên thanh toán.
- `GET /payment/status?order_id=X`: Kiểm tra trạng thái thanh toán.

## 2.8 Thiết kế Shipping Service
Sử dụng **MySQL** (database: `ecom_shipping`).
### 2.8.1 Model
```python
class Shipment(models.Model):
    order_id = models.IntegerField()
    address = models.TextField()
    status = models.CharField(max_length=50) # processing/shipping/delivered
    tracking_number = models.CharField(max_length=100) # Auto-generated
    carrier = models.CharField(max_length=100, null=True, blank=True)
```

### 2.8.2 Trạng thái
- `Processing` (Đang xử lý xuất kho)
- `Shipping` (Đang trên đường giao)
- `Delivered` (Giao thành công)

### 2.8.3 API
- `POST /shipping/create`: Lên vận đơn mới.
- `GET /shipping/status?order_id=X`: Check tracking vận đơn.
- `PUT /shipping/<id>/update`: Cập nhật trạng thái lộ trình.

## 2.9 Luồng hệ thống tổng thể
1. User đăng nhập (thông qua `user-service`).
2. Xem sản phẩm (thông qua `product-service`).
3. Thêm sản phẩm vào giỏ hàng (`cart-service`).
4. Bắt đầu tạo đơn hàng (`order-service`).
5. Tiến hành thanh toán tiền (`payment-service`).
6. Hệ thống thực hiện giao hàng (`shipping-service`).

## 2.10 Hướng dẫn thực hành
### 2.10.1 Mục tiêu
Sinh viên phải làm được:
- Thiết kế Class Diagram với phần mềm Visual Paradigm (VP).
- Mapping Class Diagram chuyển thành mô hình Database vật lý (MySQL và PostgreSQL).
- Tự thiết kế cấu trúc Database cho từng microservice tuân thủ luật Database-per-service.

### 2.10.2 Hướng dẫn vẽ Class Diagram bằng Visual Paradigm
**Bước 1: Xác định lớp (Classes)**
- *Product Service*: Lớp Product, Category, Book, Electronics, Fashion.
- *User Service*: Lớp User (kế thừa AbstractUser).
- *Order Service*: Lớp Order, OrderItem.

**Bước 2: Xác định thuộc tính**
- Tuân theo cấu trúc Models ở phần 2.3 đến 2.8.

**Bước 3: Xác định quan hệ (Relationships)**
- Association: Từ Product chỉ tới Category.
- Inheritance: Từ Book, Electronics, Fashion kế thừa thuộc tính của Product.
- Composition: Lớp Order chứa các OrderItem.

*Yêu cầu bài nộp*: Xuất sơ đồ từ VP ra dạng PNG hoặc PDF.

### 2.10.3 Mapping Class Diagram sang Database
**Nguyên tắc**: Các Class biểu diễn Table, Attribute biểu diễn Column, Relationship biểu diễn thành Foreign Key (Khóa ngoại).

### 2.10.4 Thiết kế Database cho từng Service
Hệ thống sử dụng linh hoạt:
- **MySQL** cho: `user`, `cart`, `payment`, `shipping` (nhẹ, nhanh, phù hợp giao dịch cơ bản).
- **PostgreSQL** cho: `product`, `order` (hỗ trợ kiểu dữ liệu JSON, JSONB cực tốt cho các thuộc tính linh hoạt của Product: `tags`, `specifications`).

### 2.10.5 So sánh MySQL vs PostgreSQL
| Tiêu chí | MySQL | PostgreSQL |
|---|---|---|
| Hiệu năng chung | Tốt | Tốt |
| Hỗ trợ JSON | Cơ bản | Rất Mạnh (JSONB) |
| Ứng dụng trong project | Auth, Cart, Transaction | Product Catalog, Order Details |

### 2.10.6 Bài tập
- Tự vẽ Class Diagram cho toàn bộ hệ thống bằng VP.
- Mapping hoàn chỉnh sang cấu trúc database schema.
- Dựng server Database và khởi tạo các bảng (Sử dụng script `.sql` hoặc lệnh `python manage.py migrate`).

### 2.10.7 Checklist đánh giá
- Có sơ đồ UML chuẩn chỉ.
- Có bản map rõ ràng cấu trúc dữ liệu.
- Cơ sở dữ liệu được tách riêng cho 6 block service.
- Có khả năng triển khai linh hoạt cả MySQL và PostgreSQL.

## 2.11 Kết luận
- Việc ứng dụng kiến trúc microservices mang lại sự linh hoạt đáng nể.
- Framework Django chứng tỏ sức mạnh trong việc phát triển API nhanh.
- Tuân thủ theo DDD ngay từ bước khởi đầu sẽ giúp việc xây dựng hệ thống sau này đi đúng quỹ đạo.

---

# Chương 3: AI Service cho tư vấn sản phẩm

## 3.1 Mục tiêu
Phát triển các cụm AI độc lập (được viết bằng **FastAPI** thay vì Django để tối ưu hiệu năng tính toán) nhằm cung cấp gợi ý và tư vấn khách hàng:
- Dự đoán hành vi người dùng bằng mô hình Chuỗi thời gian.
- Giao tiếp chatbot sử dụng mô phỏng NLP kết hợp RAG (Retrieval-Augmented Generation).
- Đóng gói Custom BiTransformer Encoder.

## 3.2 Kiến trúc AI Service
Hệ thống AI Service được chia thành 2 module chính, chạy ở 2 port khác nhau:
1. **Analytics Service (Port 8006)**: Chứa các PyTorch models (RNN, LSTM, BiLSTM) dự báo hành vi, tương tác với dữ liệu từ **MongoDB Atlas**.
2. **Chat Service (Port 8007)**: Chứa luồng RAG kết nối **ChromaDB** (Vector search), **Neo4j** (Knowledge Graph)

## 3.3 Thu thập dữ liệu
### 3.3.1 User Behavior Data
Toàn bộ hành vi của User (view, click, add_to_cart, purchase, search, review, wishlist, share) được ghi nhận và lưu thẳng vào database NoSQL **MongoDB Atlas** (`healthmart_ai`).

### 3.3.2 Ví dụ dataset
Hành vi được lưu dưới dạng chuỗi các `action_ids` và `product_ids` (sequence dài tối đa 10 steps).

## 3.4 Mô hình LSTM (Sequence Modeling)
### 3.4.1 Ý tưởng
Sử dụng các mạng PyTorch (RNN, LSTM, BiLSTM) để phân tích Sequence behavior, từ đó dự đoán Next Action (Hành động tiếp theo khách sẽ thực hiện). 

### 3.4.2 Model chi tiết
Hệ thống thực thi file `train_compare.py` để training đồng loạt RNN, LSTM, BiLSTM, sau đó tự động pick `model_best` cho môi trường Inference.
```python
import torch.nn as nn
class BehaviorLSTM(nn.Module):
    def __init__(self, input_dim, hidden_dim, output_dim):
        super().__init__()
        self.lstm = nn.LSTM(input_dim, hidden_dim, batch_first=True)
        self.fc = nn.Linear(hidden_dim, output_dim)
        
    def forward(self, x):
        out, _ = self.lstm(x)
        out = out[:, -1, :]
        return self.fc(out)
```

### 3.4.3 Training
Sử dụng `CrossEntropyLoss` và thuật toán tối ưu `Adam` để huấn luyện.

## 3.5 Knowledge Graph với Neo4j
### 3.5.1 Mô hình đồ thị
Ứng dụng trong module Chat RAG:
- Neo4j được host tại local `bolt://localhost:7687`.
- **Node**: `User`, `Product`, `Category`.
- Giúp LLM tra cứu các liên kết phức tạp mà Vector Database không làm được.

### 3.5.2 Ví dụ Cypher
```cypher
CREATE (u:User {id: 1})
CREATE (p:Product {id: 101})
CREATE (u)-[:BUY]->(p)
```

### 3.5.3 Truy vấn gợi ý
Tìm kiếm các node liên kết chặt với người dùng ID 1 qua các cạnh đồ thị:
```cypher
MATCH (u:User {id: 1})-[:BUY]->(p)-[:SIMILAR]->(rec)
RETURN rec
```

## 3.6 RAG (Retrieval-Augmented Generation)
### 3.6.1 Pipeline
Được cấu hình trong thư mục `rag/rag_engine.py`:
1. **Retrieve**: Tìm kiếm văn bản bằng **ChromaDB** + Lấy relation graph bằng **Neo4j**.
2. **Augment**: Ghép các thông tin này thành Prompt Context.
3. **Generate**: Bắn vào **Ollama** (qwen2.5:7b) để gen câu trả lời tự nhiên cho user.

### 3.6.2 Vector Database
Sử dụng **ChromaDB**. Embedding sử dụng SentenceTransformers với pre-trained `paraphrase-multilingual-MiniLM-L12-v2`.

### 3.6.3 Ví dụ
Code xử lý tại API endpoint `/api/chat`.

## 3.7 Kết hợp Hybrid Model và Custom Encoder
Ngoài các model phổ biến, project còn thiết kế một **Custom BiTransformer Encoder** (Bidirectional BERT-style, 256-dim embeddings, 4 layers, 8 heads) với BPE Tokenizer riêng (vocab 8000) nhằm tối ưu khả năng phân loại ngôn ngữ sản phẩm E-commerce.

## 3.8 Hai dạng AI Service
### 3.8.1 1. Next Action Prediction (Analytics API)
- **API**: Call tới Port 8006 `/predict`.
- Trả về phần trăm (confidence) của 8 loại hành động tiếp theo.

### 3.8.2 2. Chatbot tư vấn đa mục đích (Chat API)
- **API**: Call tới Port 8007 `/api/chat`.
- Hỗ trợ Multi-category chatbot, tự động gán System Prompts tùy thuộc vào loại hình sản phẩm (Fashion, Tech...).

## 3.9 Triển khai AI Service
### 3.9.1 Tech stack
- PyTorch (DL Models)
- Ollama (Local LLM)
- Neo4j + ChromaDB + MongoDB Atlas
- FastAPI (High performance API)

### 3.9.2 Kiến trúc
Khối AI Service độc lập hoàn toàn bằng Python/FastAPI, giao tiếp với Front-end thông qua cổng 8006/8007, lấy dữ liệu tĩnh bằng cách query sang khối Django Microservices.

## 3.10 Bài tập
- Chạy file `train_compare.py` để trích xuất model mạnh nhất.
- Kiểm thử luồng query Neo4j.
- Thử gửi API `/api/chat` xem Ollama phản hồi chính xác Context hay không.

## 3.11 Checklist đánh giá
- Có kiến trúc pipeline mô hình hóa AI (RAG, LSTM) rõ ràng.
- Đã cài đặt đủ Ollama, ChromaDB, Neo4j, MongoDB.
- FastAPI server chạy ổn định ở các port 8006, 8007.

## 3.12 Kết luận
- Việc tích hợp Deep Learning và GenAI thay đổi cục diện hệ thống.
- Sử dụng FastAPI là quyết định đúng đắn để tối ưu băng thông cho các thuật toán AI phức tạp.

---

# Chương 4: Xây dựng hệ thống hoàn chỉnh

## 4.1 Kiến trúc tổng thể
### 4.1.1 Mô hình hệ thống
Hệ thống lớn `E-commerce` được lắp ráp từ:
- **API Gateway (Nginx)**: Cửa ngõ điều phối.
- **Business Microservices (Django)**: 6 module (User, Product, Cart, Order, Payment, Shipping).
- **AI Microservices (FastAPI)**: 2 module (Analytics, Chat).
- **Frontend Layer**: 2 giao diện riêng biệt (Admin Dashboard chạy Port 3001, User Front-end chạy Port 3000 bằng HTML tĩnh).

### 4.1.2 Nguyên tắc
- Service nào cũng chứa Database riêng. Tuân thủ `Database-per-service`.
- Tương tác network nội bộ hoàn toàn bằng REST API.

## 4.2 System Architecture
### 4.2.1 Overview
Hệ thống `E-commerce` sở hữu một kiến trúc Multi-polyglot Persistence (Sử dụng đa dạng database: MySQL, PostgreSQL, MongoDB, Neo4j, ChromaDB). 

### 4.2.2 Microservice Architecture
Chi tiết Port Mapping trên hệ thống thực tế:
- User Service (8000)
- Product Service (8001)
- Cart Service (8002)
- Order Service (8003)
- Payment Service (8004)
- Shipping Service (8005)

### 4.2.3 API Gateway
Đóng vai trò như bộ định tuyến trung tâm bảo vệ hệ thống:
- Phân luồng luồng request tới đúng cổng tương ứng.
- Đóng gói trong thư mục `gateway/nginx.conf`.

### 4.2.4 Service Communication
- **Synchronous**: Giao thức HTTP/RESTful dùng để Order gọi chéo sang Payment, hoặc Payment báo cáo cho Shipping.

### 4.2.5 Containerization and Deployment
Toàn bộ dự án đã được config trong file `docker-compose.yml`. Dùng lệnh `./run_local.sh` để kickstart toàn bộ hệ sinh thái Django, FastAPI, Databases.

### 4.2.6 System Structure
```text
E-commerce/
├── .env
├── run_local.sh
├── docker-compose.yml
├── gateway/
│   └── nginx.conf
├── services/
│   ├── user-service/             # Port 8000
│   ├── product-service/          # Port 8001
│   ├── cart-service/             # Port 8002
│   ├── order-service/            # Port 8003
│   ├── payment-service/          # Port 8004
│   ├── shipping-service/         # Port 8005
│   └── ai-service/              
│       ├── analytics/            # Port 8006
│       └── chat/                 # Port 8007
├── frontend/                     # Admin Port 3001
├── frontend-user/                # User Port 3000
```

### 4.2.7 Design Principles
Tuân thủ các luật thép:
- **Loose Coupling**: Hệ thống lỏng lẻo thông qua API.
- **Scalability**: Nới lỏng và scale từng khối theo nhu cầu.

### 4.2.8 Security Considerations
- Xác thực bằng `djangorestframework-simplejwt` cấp phát chuỗi JWT.
- RBAC chặn các role `customer` không được gọi API quản trị của `admin` ngay tại `views.py`.

### 4.2.9 Discussion
Mặc dù đánh đổi bằng sự phức tạp trong khâu vận hành (cài đặt 5-6 loại Database khác nhau), hệ thống đảm bảo sức chịu tải và hiệu năng học máy tối ưu cho AI.

## 4.3 API Gateway (Nginx)
### 4.3.1 Vai trò
- Entry point điểm đến duy nhất.
- Tự động routing đường link logic sang cổng vật lý (8000-8007).

### 4.3.2 Cấu hình mẫu
```nginx
location /users/ {
    proxy_pass http://user-service:8000;
}
location /products/ {
    proxy_pass http://product-service:8001;
}
```

## 4.4 Authentication (JWT)
### 4.4.1 Cài đặt
```bash
pip install djangorestframework-simplejwt
```

### 4.4.2 Cấu hình
Trong `user-service/api/urls.py`, route `/auth/login` sẽ được cấu hình trỏ tới class sinh Token của DRF.

### 4.4.3 Luồng
- Hệ thống user gọi `/auth/login` truyền username/password $\rightarrow$ Nhận được Access Token.
- Bất kỳ API nào như `/users/me/` cũng phải truyền JWT thông qua chuỗi Header.

## 4.5 Giao tiếp giữa các Service
### 4.5.1 REST API call
```python
import requests
# order-service gọi qua payment-service
response = requests.post("http://payment-service:8004/payment/pay")
```

### 4.5.2 Best Practice
- Áp dụng **Timeout** trên mỗi Request.
- Handle lỗi `ConnectionError`.

## 4.6 Docker hóa hệ thống
### 4.6.1 Dockerfile
Mỗi Service sở hữu một Dockerfile cài đặt theo `requirements.txt`.

### 4.6.2 docker-compose.yml
Chứa map port cho toàn bộ 6 service Django, 2 service FastAPI và Nginx Gateway.

## 4.7 Luồng hệ thống (End-to-End)
### 4.7.1 Use case: Mua hàng
1. Đăng nhập hệ thống qua cổng 8000.
2. Kiểm tra mặt hàng tại cổng 8001.
3. Nhặt đồ vào giỏ qua cổng 8002.
4. Click tạo đơn mua trên cổng 8003.
5. Đợi kết quả trừ tiền từ cổng 8004.
6. Thông báo khởi chạy dịch vụ vận chuyển thông qua cổng 8005.

### 4.7.2 Sequence logic
- Ngay khi `order-service` phát sinh, nó ping sang `payment-service`.
- Khi cờ báo `Payment = success`, lập tức bắn request thông báo `shipping-service` bắt tay vào việc.

## 4.8 Triển khai Kubernetes (Optional)
### 4.8.1 Deployment
Có thể di chuyển `docker-compose.yml` sang các manifest `Deployment.yaml` của Kubernetes để chạy trên Cloud (AWS EKS, GKE).

## 4.9 Logging và Monitoring
- Phân luồng log hệ thống vào thư mục `/logs/` (như `product_service.log`, `user_service.log`, `kb_service.log`).

## 4.10 Đánh giá hệ thống
### 4.10.1 Hiệu năng
- Tách riêng AI (tính toán nặng) ra khỏi Business Logic (giao dịch nhanh) giúp hệ thống không bị nghẽn (bottleneck).

### 4.10.2 Khả năng mở rộng
- Có thể nhân bản nhanh từng Django Service theo mong muốn.

### 4.10.3 Ưu điểm
- Kiến trúc cực kỳ vững chắc và phân định trách nhiệm rạch ròi.
- Sự kết hợp giữa AI tân tiến nhất (LLM, RAG, Graph) với E-commerce truyền thống.

### 4.10.4 Nhược điểm
- Quá trình deploy lên máy tính lập trình viên mất thời gian vì cần RAM lớn để chạy Ollama LLM, Neo4j và 8 container đồng thời.

## 4.11 Bài tập thực hành
- Chạy file `run_local.sh`.
- Dùng Frontend User (Port 3000) mua hàng.
- Sang Frontend Admin (Port 3001) kiểm tra đơn và cấp quyền.
- Test giao diện chat với AI ở Port 8007.

## 4.12 Checklist đánh giá
- Database thiết lập thành công.
- Migrate 6 service không báo lỗi.
- Run Local Script hoạt động.
- Flow Mua hàng + Flow Chatbot đều trả về phản hồi chuẩn xác.

---

# Kết luận
- Việc phân tách **Django (Business)** và **FastAPI (AI)** là một điểm nhấn cực kỳ xuất sắc của dự án, chứng minh khả năng áp dụng thiết kế đa ngôn ngữ/framework.
- Kiến trúc **Multi-polyglot Database (MySQL, PostgreSQL, MongoDB, Neo4j, ChromaDB)** phục vụ đúng mục đích cho từng Context cụ thể thay vì nhồi nhét chung.
- Dự án là một minh chứng hoàn hảo cho quy mô môn học **Thiết kế phần mềm (SoAD)**.
