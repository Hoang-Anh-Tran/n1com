# 📋 Project Understanding — E-Commerce Microservices (Django + FastAPI)

> **Cập nhật lần cuối: 2026-05-11**
> Tài liệu này ghi lại toàn bộ kiến trúc hệ thống SAU KHI chuyển đổi sang Django.
> **Lưu ý: Hệ thống đã BỎ DÙNG Ollama. Chat/RAG giờ sử dụng Custom PyTorch AI.**

---

## 1. Tổng quan Kiến trúc

### 1.1. Tech Stack
| Thành phần | Công nghệ |
|---|---|
| **Business Services** | **Django 4.2 + Django REST Framework** |
| **AI Services** | **FastAPI** (giữ nguyên) |
| **Database (Business)** | **MySQL** (user, cart, payment, shipping) + **PostgreSQL** (product, order) |
| **Database (AI)** | **MongoDB Atlas** + **ChromaDB** + **Neo4j** |
| **LLM / NLP** | **Custom PyTorch** — BiTransformer Encoder (256-dim) + GPT-style Generator |
| **Deep Learning** | PyTorch (RNN, LSTM, BiLSTM) — Behavior Prediction |
| **Embedding** | SentenceTransformers (paraphrase-multilingual-MiniLM-L12-v2) + Custom BiTransformer |
| **Auth** | JWT (djangorestframework-simplejwt) |
| **API Gateway** | Nginx (reverse proxy) |
| **Frontend** | Static HTML/CSS/JS (2 frontend: admin + user) |

### 1.2. Cấu trúc thư mục
```
E-commerce/
├── .env
├── run_local.sh                  # Script chạy tất cả services
├── docker-compose.yml
├── docker-compose.full.yml       # Full stack (incl. TechStore Node.js)
├── gateway/
│   ├── nginx.conf                # Gateway cho docker-compose.yml
│   └── nginx.full.conf           # Gateway cho docker-compose.full.yml
├── services/
│   ├── user-service/             # Django + MySQL      → Port 8000
│   ├── product-service/          # Django + PostgreSQL  → Port 8001
│   ├── cart-service/             # Django + MySQL      → Port 8002
│   ├── order-service/            # Django + PostgreSQL  → Port 8003
│   ├── payment-service/          # Django + MySQL      → Port 8004
│   ├── shipping-service/         # Django + MySQL      → Port 8005
│   └── ai-service/              # FastAPI
│       ├── analytics/            # PyTorch models      → Port 8006
│       ├── chat/                 # RAG (ChromaDB + Neo4j) → Port 8007
│       ├── kb/                   # Knowledge Base CRUD
│       ├── product-ai/           # Custom BiTransformer + GPT Generator
│       │   ├── models/           # encoder.py, tokenizer.py, generator.py, config.py
│       │   ├── training/         # train_encoder.py, train_generator.py, dataset.py
│       │   ├── inference/        # rag_pipeline.py (Custom RAG)
│       │   ├── vector_store/     # store.py, indexer.py
│       │   └── vocab/            # BPE vocab files
│       ├── bots/                 # Multi-category chatbots (10 categories)
│       └── knowledge_base/       # KB documents
├── frontend/                     # Admin Dashboard     → Port 3001
├── frontend-user/                # User E-Commerce     → Port 3000
├── ai/
│   ├── project-understanding.md  # This file
│   └── mermaid-diagrams.md       # Mermaid diagrams cho tiểu luận
├── neo4j/                        # Neo4j local install
└── logs/                         # Runtime logs
```

---

## 2. Chi tiết từng Service

### 2.1. User Service (Django + MySQL) — Port 8000
- **Cấu trúc**:
  ```
  user-service/
  ├── manage.py
  ├── requirements.txt
  ├── user_service/
  │   ├── settings.py              # MySQL (ecom_user), JWT config
  │   ├── urls.py
  │   └── wsgi.py
  └── api/
      ├── models.py                # User (kế thừa AbstractUser) + RBAC
      ├── serializers.py           # RegisterSerializer, UserSerializer, LoginSerializer
      ├── views.py                 # register, login, update_stats, UserList, UserDetail, me
      ├── views_compat.py          # Compat endpoints cho TechStore Node.js
      ├── permissions.py           # IsAdmin, IsStaff, IsCustomer, IsOwnerOrAdmin
      ├── urls.py                  # /auth/register, /auth/login, /auth/token/refresh
      ├── urls_users.py            # /users/, /users/me/, /users/<id>/
      ├── urls_compat.py           # Compat routes
      ├── urls_compat_staff.py     # Staff compat routes
      └── admin.py
  ```
- **API Endpoints**:
  | Method | URL | Mô tả | Auth |
  |---|---|---|---|
  | POST | `/auth/register` | Đăng ký → JWT token | ❌ |
  | POST | `/auth/login` | Đăng nhập → JWT token | ❌ |
  | POST | `/auth/token/refresh` | Refresh JWT | ❌ |
  | POST | `/auth/update-stats/` | Cập nhật total_spent, order_count (Internal) | ❌ |
  | GET | `/users/` | List users | Admin only |
  | GET | `/users/me/` | Profile hiện tại | JWT |
  | GET/PUT | `/users/<id>/` | Detail/Update user | JWT |
  | GET | `/health` | Health check | ❌ |

- **User Model**:
  ```python
  User(AbstractUser):
      role: CharField (admin/staff/customer)
      phone: CharField
      address: TextField
      segment: CharField (Mới/Tiềm năng/Thân thiết/VIP)
      total_spent: FloatField
      order_count: IntegerField
  ```

- **Segment Logic** (tự động cập nhật khi order):
  - `total_spent > 10,000,000` → **VIP**
  - `total_spent > 5,000,000` → **Thân thiết**
  - `total_spent > 1,000,000` → **Tiềm năng**
  - Mặc định: **Mới**

### 2.2. Product Service (Django + PostgreSQL) — Port 8001
- **Cấu trúc**:
  ```
  product-service/
  ├── manage.py
  ├── requirements.txt
  ├── product_service/
  │   ├── settings.py              # PostgreSQL (ecom_product)
  │   ├── urls.py
  │   └── wsgi.py
  └── api/
      ├── models.py                # Category, Product, Book, Electronics, Fashion, Review
      ├── serializers.py           # Nested serializers, ProductCreateSerializer
      ├── views.py                 # CategoryViewSet, ProductViewSet
      ├── views_compat.py          # Compat endpoints cho frontend cũ
      ├── urls.py                  # DRF Router
      ├── urls_compat.py           # Compat routes
      └── admin.py
  ```
- **API Endpoints** (DRF Router):
  | Method | URL | Mô tả |
  |---|---|---|
  | GET/POST | `/products/` | List/Create products |
  | GET/PUT/DELETE | `/products/<id>/` | Detail/Update/Delete |
  | GET/POST | `/products/categories/` | List/Create categories |

- **Models (OneToOneField inheritance)**:
  - `Category` → name, icon, color, description
  - `Product` → name, price, stock, description, category(FK), rating, review_count, tags(JSON), created_at, updated_at
  - `Book` → product(OneToOne), author, publisher, isbn, pages
  - `Electronics` → product(OneToOne), brand, warranty, specifications(JSON)
  - `Fashion` → product(OneToOne), size, color, material
  - `Review` → customer_id, product(FK), product_name, rating, comment, created_at

### 2.3. Cart Service (Django + MySQL) — Port 8002
- **API Endpoints**:
  | Method | URL | Mô tả |
  |---|---|---|
  | POST | `/cart/add` | Thêm sản phẩm vào giỏ |
  | GET | `/cart/?user_id=X` | Xem giỏ hàng |
  | PUT | `/cart/update` | Cập nhật số lượng |
  | DELETE | `/cart/remove` | Xóa item |

- **Models**:
  - `Cart` → user_id (cross-service ref), created_at, updated_at
  - `CartItem` → cart(FK), product_id, product_name, product_price, quantity, added_at

### 2.4. Order Service (Django + PostgreSQL) — Port 8003
- **API Endpoints**:
  | Method | URL | Mô tả |
  |---|---|---|
  | POST | `/orders/` | Tạo order (→ gọi payment + user-service) |
  | GET | `/orders/?user_id=X` | List orders |
  | GET | `/orders/<id>/` | Order detail |
  | PUT | `/orders/<id>/status` | Update status (→ gọi shipping nếu paid) |

- **Inter-service Communication (HTTP REST)**:
  - Tạo order → `POST payment-service:8004/payment/pay` (best effort)
  - Tạo order → `POST user-service:8000/auth/update-stats/` (cập nhật segment)
  - Status = "paid" → `POST shipping-service:8005/shipping/create`

- **Models**:
  - `Order` → user_id, total_price, status (pending→confirmed→paid→shipping→delivered→cancelled), shipping_address, created_at, updated_at
  - `OrderItem` → order(FK), product_id, product_name, price, quantity

### 2.5. Payment Service (Django + MySQL) — Port 8004
- **API Endpoints**:
  | Method | URL | Mô tả |
  |---|---|---|
  | POST | `/payment/pay` | Xử lý thanh toán (simulated) |
  | GET | `/payment/status?order_id=X` | Kiểm tra trạng thái |

- **Models**:
  - `Payment` → order_id (unique), amount, status (pending/success/failed), method (cod/bank/card/momo/zalopay), transaction_id (auto-generated TXN-xxx), created_at, updated_at

### 2.6. Shipping Service (Django + MySQL) — Port 8005
- **API Endpoints**:
  | Method | URL | Mô tả |
  |---|---|---|
  | POST | `/shipping/create` | Tạo shipment |
  | GET | `/shipping/status?order_id=X` | Kiểm tra trạng thái |
  | PUT | `/shipping/<id>/update` | Cập nhật trạng thái |

- **Models**:
  - `Shipment` → order_id (unique), address, status (processing/shipping/delivered/returned), tracking_number (auto-generated SHIP-xxx), carrier (default: Giao Hàng Nhanh), estimated_delivery (auto: +3 days), created_at, updated_at

### 2.7. AI Service (FastAPI — GIỮ NGUYÊN)

#### 2.7.1. Analytics Service — Port 8006
- **Framework**: FastAPI
- **Database**: MongoDB Atlas
- **Chức năng**: Dự đoán hành vi khách hàng (next action)
- **Models**: 3 PyTorch custom models (BehaviorRNN, BehaviorLSTM, BehaviorBiLSTM)
- **API Endpoints**:
  | Method | URL | Mô tả |
  |---|---|---|
  | GET | `/api/analytics/models/status` | Trạng thái 3 models + model_best |
  | GET | `/api/analytics/models/comparison` | So sánh chi tiết (accuracy, F1, plots) |
  | POST | `/api/analytics/predict` | Dự đoán next action từ sequence |
  | GET | `/api/analytics/dashboard` | Dashboard stats từ MongoDB |
  | GET | `/api/analytics/customers/search?q=` | Tìm khách hàng |
  | GET | `/api/analytics/customer/{id}` | Chi tiết KH + auto-predict |
  | GET | `/api/analytics/products/search?q=` | Tìm sản phẩm |

- **Cấu trúc**:
  ```
  analytics/
  ├── main.py                      # FastAPI app
  ├── config.py                    # Hyperparams, MongoDB config
  ├── api/routes_analytics.py      # API endpoints
  ├── data/database.py             # MongoDB connection
  └── models/
      ├── behavior_models.py       # BehaviorRNN, BehaviorLSTM, BehaviorBiLSTM
      ├── predictor.py             # BehaviorPredictor (singleton, loads model_best)
      ├── train_compare.py         # Training + 3-model comparison
      ├── generate_data.py         # Generate synthetic data
      └── checkpoints/             # Model weights (.pt files)
  ```

#### 2.7.2. Chat Service — Port 8007
- **Framework**: FastAPI
- **Database**: MongoDB (chat history) + ChromaDB (vector search) + Neo4j (Knowledge Graph)
- **Chức năng**: RAG Chatbot tư vấn khách hàng
- **⚠️ KHÔNG còn dùng Ollama LLM** — Sử dụng retrieval-only mode + behavior context
- **API Endpoints**:
  | Method | URL | Mô tả |
  |---|---|---|
  | POST | `/api/chat` | Gửi tin nhắn → AI response |
  | GET | `/api/chat/history/{session_id}` | Lịch sử chat |
  | DELETE | `/api/chat/history/{session_id}` | Xóa lịch sử |
  | GET | `/api/chat/suggestions` | Gợi ý câu hỏi |
  | POST | `/api/products/chat` | Compat endpoint cho frontend |
  | GET/POST/PUT/DELETE | `/api/kb/*` | KB CRUD (compat routes) |

- **Cấu trúc**:
  ```
  chat/
  ├── main.py                      # FastAPI app
  ├── config.py                    # MongoDB, Embedding config
  ├── api/
  │   ├── routes_chat.py           # /api/chat endpoints
  │   └── routes_compat.py         # Compat: /api/products/chat + /api/kb/*
  ├── rag/
  │   ├── rag_engine.py            # ChromaDB + Neo4j retrieval
  │   ├── chat_service.py          # Orchestrates RAG + BehaviorPredictor + session
  │   └── prompts.py               # System prompts, templates
  ├── data/database.py             # MongoDB (chat_sessions)
  └── knowledge_base/
      ├── kb_builder.py            # ChromaDB indexing
      └── documents/               # Source markdown docs
  ```

#### 2.7.3. KB Service
- **Framework**: FastAPI
- **Chức năng**: Knowledge Base management & vector search (standalone)
- **Cấu trúc**:
  ```
  kb/
  ├── main.py
  ├── config.py
  ├── api/routes_kb.py
  └── knowledge_base/
      ├── kb_builder.py
      └── documents/
  ```

#### 2.7.4. Product-AI (Custom PyTorch Models)
- **Chức năng**: Custom BiTransformer Encoder + GPT-style Generator cho Product RAG
- **THAY THẾ hoàn toàn Ollama** — inference thuần PyTorch
- **Cấu trúc**:
  ```
  product-ai/
  ├── models/
  │   ├── encoder.py               # BiTransformerEncoder (256-dim, 4 layers, 8 heads)
  │   ├── tokenizer.py             # BPE Tokenizer (vocab 8000)
  │   ├── generator.py             # GPT-style text generator
  │   └── config.py                # AI hyperparameters, paths
  ├── training/
  │   ├── dataset.py               # CATEGORY_NAMES, dataset loaders
  │   ├── train_encoder.py         # Train BiTransformer Encoder
  │   ├── train_generator.py       # Train GPT Generator
  │   └── losses.py                # Custom loss functions
  ├── inference/
  │   └── rag_pipeline.py          # CustomRAGPipeline (end-to-end)
  ├── vector_store/
  │   ├── store.py                 # Vector store (FAISS-like)
  │   └── indexer.py               # Document indexer
  ├── checkpoints/                 # Model weights
  └── vocab/                       # BPE vocab files
  ```

- **RAG Pipeline Flow** (CustomRAGPipeline):
  1. **Embed Query** → BiTransformer Encoder (256-dim vector)
  2. **Vector Search** → Search trong Vector Store theo category
  3. **Keyword Filter** → Lọc stopwords, penalize nếu không trùng keyword
  4. **Similarity Gap Filter** → Loại tài liệu score < 60% best score
  5. **Brand Enforcement** → Lọc theo brand/tên riêng nếu có
  6. **Structured Answer Builder** → Build answer từ top-3 documents
  7. *(Generator Refinement — disabled, ưu tiên accuracy 100% từ KB)*

#### 2.7.5. Bots Service (Multi-Category Chatbots)
- **Chức năng**: 10 category-specific chatbots sử dụng Product-AI RAG Pipeline
- **Cấu trúc**:
  ```
  bots/
  ├── chat_service.py              # ProductChatService (multi-category handler)
  ├── rag_engine.py                # ProductRAGEngine (wraps CustomRAGPipeline)
  └── category_prompts.py          # 10 category prompts + suggestions
  ```
- **Cơ chế**: Mỗi category có ChromaDB collection riêng, isolated chat session

---

## 3. Port Mapping (Local Development — run_local.sh)

| Service | Port | Framework | Database |
|---|---|---|---|
| User Service | 8000 | Django + DRF | MySQL (ecom_user) |
| Product Service | 8001 | Django + DRF | PostgreSQL (ecom_product) |
| Cart Service | 8002 | Django + DRF | MySQL (ecom_cart) |
| Order Service | 8003 | Django + DRF | PostgreSQL (ecom_order) |
| Payment Service | 8004 | Django + DRF | MySQL (ecom_payment) |
| Shipping Service | 8005 | Django + DRF | MySQL (ecom_shipping) |
| Analytics AI | 8006 | FastAPI | MongoDB Atlas |
| Chat AI | 8007 | FastAPI | MongoDB + ChromaDB + Neo4j |
| User Frontend | 3000 | Static HTML | — |
| Admin Dashboard | 3001 | Static HTML | — |

---

## 4. Database Architecture

### 4.1. MySQL Databases
| Database | Service | Tables |
|---|---|---|
| ecom_user | user-service | user |
| ecom_cart | cart-service | cart, cart_item |
| ecom_payment | payment-service | payment |
| ecom_shipping | shipping-service | shipment |

### 4.2. PostgreSQL Databases
| Database | Service | Tables |
|---|---|---|
| ecom_product | product-service | category, product, book, electronics, fashion, review |
| ecom_order | order-service | orders, order_item |

### 4.3. MongoDB Atlas
- Database: `ecommerce_ai`
- Used by: analytics-service, chat-service
- Collections: customers, interactions, orders, chat_sessions

### 4.4. Neo4j
- Connection: `bolt://localhost:7687`
- Used by: chat-service (RAG)
- Nodes: Product, Category, User
- Relationships: BELONGS_TO, PURCHASE

### 4.5. ChromaDB
- Used by: chat-service (vector search), product-ai/bots (per-category collections)
- Embedding: SentenceTransformers (paraphrase-multilingual-MiniLM-L12-v2)

---

## 5. AI Components

### 5.1. Behavior Prediction (analytics-service)
- 3 PyTorch models: **RNN**, **LSTM**, **BiLSTM**
- Input: sequence (action_ids, product_ids) — max 10 steps
- Output: next action prediction (8 actions: view, click, add_to_cart, purchase, search, review, wishlist, share)
- Auto-select `model_best` via `train_compare.py`
- Singleton `BehaviorPredictor` loads model_best on startup

### 5.2. RAG Pipeline (chat-service) — ⚠️ KHÔNG DÙNG OLLAMA
1. **Retrieve**: ChromaDB vector search + Neo4j graph queries
2. **Augment**: Build context from retrieved chunks + graph data + behavior context
3. **Return**: Trả về context trực tiếp (retrieval-only mode)
4. **Behavior Integration**: ChatService gọi BehaviorPredictor để thêm behavior context cho personalized responses

### 5.3. Custom Product-AI Pipeline — THAY THẾ OLLAMA
- **BiTransformer Encoder** — BERT-style bidirectional encoder, built from scratch
  - 256-dim embeddings, 4 layers, 8 heads
  - BPE Tokenizer (vocab 8000)
- **GPT-style Generator** — Custom text generator (optional, có thể disable)
- **Vector Store** — Per-category document storage + FAISS-like search
- **Anti-hallucination safeguards**: Keyword filter, Similarity gap filter, Brand enforcement, Strict expertise check

### 5.4. Multi-Category Bots
- 10 product categories, mỗi category có:
  - Isolated ChromaDB collection
  - Category-specific prompts + suggestions
  - Separate chat sessions

---

## 6. Inter-Service Communication

### 6.1. Synchronous HTTP REST
```
Order Service ──POST /payment/pay──→ Payment Service
Order Service ──POST /auth/update-stats/──→ User Service
Order Service ──POST /shipping/create──→ Shipping Service
Chat Service  ──import──→ BehaviorPredictor (from analytics)
```

### 6.2. Cross-Service References (by ID)
- Cart.user_id → User.id
- Order.user_id → User.id
- CartItem.product_id → Product.id
- OrderItem.product_id → Product.id
- Payment.order_id → Order.id
- Shipment.order_id → Order.id

---

## 7. Cách chạy Local

### 7.1. Yêu cầu
- Python 3.10+
- MySQL 8.0 (chạy sẵn trên port 3306)
- PostgreSQL 15 (chạy sẵn trên port 5432)
- Neo4j (cho Knowledge Graph)
- **KHÔNG cần Ollama**

### 7.2. Setup Databases
```bash
# MySQL — tạo 4 databases
mysql -u root -e "CREATE DATABASE IF NOT EXISTS ecom_user;"
mysql -u root -e "CREATE DATABASE IF NOT EXISTS ecom_cart;"
mysql -u root -e "CREATE DATABASE IF NOT EXISTS ecom_payment;"
mysql -u root -e "CREATE DATABASE IF NOT EXISTS ecom_shipping;"

# PostgreSQL — tạo 2 databases
psql -U postgres -c "CREATE DATABASE ecom_product;"
psql -U postgres -c "CREATE DATABASE ecom_order;"
```

### 7.3. Install Dependencies
```bash
# Mỗi Django service
cd services/user-service && pip install -r requirements.txt
cd services/product-service && pip install -r requirements.txt
# ... tương tự cho cart, order, payment, shipping
```

### 7.4. Run Migrations
```bash
cd services/user-service && python manage.py migrate
cd services/product-service && python manage.py migrate
cd services/cart-service && python manage.py migrate
cd services/order-service && python manage.py migrate
cd services/payment-service && python manage.py migrate
cd services/shipping-service && python manage.py migrate
```

### 7.5. Start All Services
```bash
chmod +x run_local.sh
./run_local.sh
```

---

## 8. Mermaid Diagrams
Xem file [`ai/mermaid-diagrams.md`](file:///home/hoanganh12/Downloads/Cinnamon/E-commerce/ai/mermaid-diagrams.md) — Bao gồm:
- Sequence Diagrams (Biểu đồ tuần tự)
- Activity Diagrams (Biểu đồ hoạt động)
- System Architecture, ER Diagram, Class Diagrams, v.v.

---

*Cập nhật lần cuối: 2026-05-11*
