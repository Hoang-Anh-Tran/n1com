# 📊 Mermaid Diagrams cho Tiểu luận SoAD
> Copy code Mermaid bên dưới vào tài liệu LaTeX hoặc Markdown để render sơ đồ.

---

## 1. Sơ đồ Kiến trúc Microservices Tổng thể

```mermaid
graph TB
    subgraph "Frontend"
        FE_User["🌐 User Portal<br/>(HTML/CSS/JS)"]
        FE_Admin["📊 Admin Dashboard<br/>(HTML/CSS/JS)"]
    end

    subgraph "API Gateway"
        GW["🔀 Nginx Gateway<br/>Reverse Proxy + Load Balancer"]
    end

    subgraph "Business Services (Django + DRF)"
        US["👤 User Service<br/>Django + MySQL<br/>Port 8000"]
        PS["🛍️ Product Service<br/>Django + PostgreSQL<br/>Port 8001"]
        CS["🛒 Cart Service<br/>Django + MySQL<br/>Port 8002"]
        OS["📦 Order Service<br/>Django + PostgreSQL<br/>Port 8003"]
        PAY["💳 Payment Service<br/>Django + MySQL<br/>Port 8004"]
        SHIP["🚚 Shipping Service<br/>Django + MySQL<br/>Port 8005"]
    end

    subgraph "AI Services (FastAPI)"
        AN["🤖 Analytics Service<br/>FastAPI + PyTorch<br/>Port 8006"]
        CH["💬 Chat Service<br/>FastAPI + RAG<br/>Port 8007"]
    end

    subgraph "Databases"
        MySQL_User[("MySQL<br/>ecom_user")]
        PG_Product[("PostgreSQL<br/>ecom_product")]
        MySQL_Cart[("MySQL<br/>ecom_cart")]
        PG_Order[("PostgreSQL<br/>ecom_order")]
        MySQL_Pay[("MySQL<br/>ecom_payment")]
        MySQL_Ship[("MySQL<br/>ecom_shipping")]
        MongoDB[("MongoDB Atlas<br/>healthmart_ai")]
        Neo4j[("Neo4j<br/>Knowledge Graph")]
        Chroma[("ChromaDB<br/>Vector Store")]
    end

    FE_User --> GW
    FE_Admin --> GW
    GW --> US & PS & CS & OS & PAY & SHIP & AN & CH

    US --> MySQL_User
    PS --> PG_Product
    CS --> MySQL_Cart
    OS --> PG_Order
    PAY --> MySQL_Pay
    SHIP --> MySQL_Ship
    AN --> MongoDB
    CH --> MongoDB & Neo4j & Chroma
```

---

## 2. Context Map (DDD)

```mermaid
graph LR
    subgraph "Core Domain"
        PS["Product Service<br/>(Catalog BC)"]
        OS["Order Service<br/>(Order BC)"]
    end

    subgraph "Supporting Domain"
        US["User Service<br/>(Identity BC)"]
        CS["Cart Service<br/>(Shopping BC)"]
        PAY["Payment Service<br/>(Payment BC)"]
        SHIP["Shipping Service<br/>(Logistics BC)"]
    end

    subgraph "Generic Domain"
        AI["AI Service<br/>(Intelligence BC)"]
    end

    US -->|"Customer/Conformist"| CS
    CS -->|"ACL"| PS
    CS -->|"Partnership"| OS
    OS -->|"Customer/Supplier"| PAY
    OS -->|"Customer/Supplier"| SHIP
    PS -->|"Published Language"| AI
    US -->|"Shared Kernel"| OS
```

---

## 3. Class Diagram — User Service

```mermaid
classDiagram
    class User {
        +int id
        +String username
        +String email
        +String password
        +String role
        +String phone
        +String address
        +String segment
        +float total_spent
        +int order_count
        +DateTime date_joined
        +bool is_active
        +is_admin() bool
        +is_staff_role() bool
        +is_customer() bool
    }

    class UserSerializer {
        +serialize(user) dict
        +validate(data) dict
    }

    class RegisterSerializer {
        +create(validated_data) User
    }

    class IsAdmin {
        +has_permission(request, view) bool
    }

    class IsStaff {
        +has_permission(request, view) bool
    }

    User --> UserSerializer : serialized by
    User --> RegisterSerializer : created by
    User --> IsAdmin : checked by
    User --> IsStaff : checked by
```

---

## 4. Class Diagram — Product Service

```mermaid
classDiagram
    class Category {
        +int id
        +String name
        +String icon
        +String color
        +String description
    }

    class Product {
        +int id
        +String name
        +float price
        +int stock
        +String description
        +Category category
        +float rating
        +int review_count
        +JSON tags
        +DateTime created_at
    }

    class Book {
        +Product product
        +String author
        +String publisher
        +String isbn
        +int pages
    }

    class Electronics {
        +Product product
        +String brand
        +int warranty
        +JSON specifications
    }

    class Fashion {
        +Product product
        +String size
        +String color
        +String material
    }

    Category "1" --> "*" Product : contains
    Product "1" --> "0..1" Book : OneToOne
    Product "1" --> "0..1" Electronics : OneToOne
    Product "1" --> "0..1" Fashion : OneToOne
```

---

## 5. Class Diagram — Order, Cart, Payment, Shipping

```mermaid
classDiagram
    class Cart {
        +int id
        +int user_id
        +DateTime created_at
    }

    class CartItem {
        +int id
        +Cart cart
        +int product_id
        +String product_name
        +float product_price
        +int quantity
        +subtotal() float
    }

    class Order {
        +int id
        +int user_id
        +float total_price
        +String status
        +String shipping_address
        +DateTime created_at
    }

    class OrderItem {
        +int id
        +Order order
        +int product_id
        +String product_name
        +float price
        +int quantity
        +subtotal() float
    }

    class Payment {
        +int id
        +int order_id
        +float amount
        +String status
        +String method
        +String transaction_id
    }

    class Shipment {
        +int id
        +int order_id
        +String address
        +String status
        +String tracking_number
        +String carrier
        +Date estimated_delivery
    }

    Cart "1" --> "*" CartItem : contains
    Order "1" --> "*" OrderItem : contains
    Order "1" --> "0..1" Payment : paid by
    Order "1" --> "0..1" Shipment : shipped by
```

---

## 6. Sequence Diagram — Luồng Mua hàng End-to-End

```mermaid
sequenceDiagram
    actor Customer
    participant FE as Frontend
    participant GW as API Gateway
    participant US as User Service
    participant PS as Product Service
    participant CS as Cart Service
    participant OS as Order Service
    participant PAY as Payment Service
    participant SHIP as Shipping Service

    Customer->>FE: Truy cập website
    FE->>GW: POST /auth/login
    GW->>US: Forward request
    US-->>GW: JWT Token
    GW-->>FE: JWT Token

    Customer->>FE: Xem sản phẩm
    FE->>GW: GET /products/
    GW->>PS: Forward request
    PS-->>GW: Danh sách sản phẩm
    GW-->>FE: Response

    Customer->>FE: Thêm vào giỏ hàng
    FE->>GW: POST /cart/add
    GW->>CS: Forward request
    CS-->>GW: Cart updated
    GW-->>FE: Response

    Customer->>FE: Đặt hàng
    FE->>GW: POST /orders/create
    GW->>OS: Forward request
    OS->>PAY: POST /payment/pay
    PAY-->>OS: Payment success
    OS->>SHIP: POST /shipping/create
    SHIP-->>OS: Shipment created
    OS-->>GW: Order confirmed
    GW-->>FE: Order response

    Customer->>FE: Kiểm tra đơn hàng
    FE->>GW: GET /orders/1/
    GW->>OS: Forward request
    OS-->>GW: Order detail
    GW-->>FE: Response
```

---

## 7. Sequence Diagram — Luồng Chatbot AI (RAG)

```mermaid
sequenceDiagram
    actor Customer
    participant FE as Frontend
    participant GW as API Gateway
    participant CHAT as Chat Service
    participant CHROMA as ChromaDB
    participant NEO4J as Neo4j Graph
    participant LLM as Ollama LLM
    participant DB as MongoDB

    Customer->>FE: Gửi câu hỏi
    FE->>GW: POST /api/chat
    GW->>CHAT: Forward request
    
    CHAT->>DB: Lấy chat history
    DB-->>CHAT: History messages
    
    CHAT->>CHROMA: Vector search (SentenceTransformers)
    CHROMA-->>CHAT: Top-K relevant chunks
    
    CHAT->>NEO4J: Cypher query (product relationships)
    NEO4J-->>CHAT: Graph context
    
    Note over CHAT: Build RAG prompt:<br/>System prompt + Context + History + Query
    
    CHAT->>LLM: Generate response (qwen2.5:7b)
    LLM-->>CHAT: AI response
    
    CHAT->>DB: Lưu chat message
    CHAT-->>GW: Response
    GW-->>FE: AI answer
    FE-->>Customer: Hiển thị câu trả lời
```

---

## 8. Sequence Diagram — Dự đoán Hành vi (LSTM)

```mermaid
sequenceDiagram
    actor Admin
    participant FE as Admin Dashboard
    participant GW as API Gateway
    participant AN as Analytics Service
    participant MODEL as PyTorch Model
    participant DB as MongoDB

    Admin->>FE: Xem dự đoán cho customer
    FE->>GW: GET /api/analytics/customer/CUS-001
    GW->>AN: Forward request
    
    AN->>DB: Lấy interaction history
    DB-->>AN: Action sequence + Product IDs
    
    AN->>MODEL: predict_next_action(actions, products)
    Note over MODEL: BiLSTM (model_best)<br/>Embedding → BiLSTM → Classifier
    MODEL-->>AN: {action: "purchase", confidence: 0.87}
    
    AN-->>GW: Customer detail + Prediction
    GW-->>FE: Response
    FE-->>Admin: Hiển thị dashboard
```

---

## 9. ER Diagram — Database Schema

```mermaid
erDiagram
    USER {
        int id PK
        string username UK
        string email UK
        string password
        string role
        string phone
        string segment
        float total_spent
        int order_count
        datetime date_joined
    }

    CATEGORY {
        int id PK
        string name
        string icon
        string color
    }

    PRODUCT {
        int id PK
        string name
        float price
        int stock
        int category_id FK
        float rating
        json tags
    }

    BOOK {
        int id PK
        int product_id FK
        string author
        string isbn
    }

    ELECTRONICS {
        int id PK
        int product_id FK
        string brand
        int warranty
    }

    CART {
        int id PK
        int user_id
        datetime created_at
    }

    CART_ITEM {
        int id PK
        int cart_id FK
        int product_id
        int quantity
        float price
    }

    ORDERS {
        int id PK
        int user_id
        float total_price
        string status
        string shipping_address
    }

    ORDER_ITEM {
        int id PK
        int order_id FK
        int product_id
        int quantity
        float price
    }

    PAYMENT {
        int id PK
        int order_id UK
        float amount
        string status
        string method
        string transaction_id
    }

    SHIPMENT {
        int id PK
        int order_id UK
        string address
        string status
        string tracking_number UK
    }

    CATEGORY ||--o{ PRODUCT : "has"
    PRODUCT ||--o| BOOK : "extends"
    PRODUCT ||--o| ELECTRONICS : "extends"
    CART ||--o{ CART_ITEM : "contains"
    ORDERS ||--o{ ORDER_ITEM : "contains"
    ORDERS ||--o| PAYMENT : "paid by"
    ORDERS ||--o| SHIPMENT : "shipped by"
```

---

## 10. Deployment Diagram (Docker)

```mermaid
graph TB
    subgraph "Docker Host"
        subgraph "Nginx Container"
            NGX["Nginx:alpine<br/>Port 80"]
        end

        subgraph "Django Containers"
            U["user-service<br/>:8000"]
            P["product-service<br/>:8001"]
            C["cart-service<br/>:8002"]
            O["order-service<br/>:8003"]
            PAY["payment-service<br/>:8004"]
            S["shipping-service<br/>:8005"]
        end

        subgraph "AI Containers"
            AN["analytics-service<br/>:8006"]
            CH["chat-service<br/>:8007"]
        end

        subgraph "Database Containers"
            MY[("MySQL 8.0<br/>:3306")]
            PG[("PostgreSQL 15<br/>:5432")]
            MO[("MongoDB 7.0<br/>:27017")]
        end

        subgraph "AI Infrastructure"
            N4J[("Neo4j<br/>:7687")]
            CHROMA[("ChromaDB<br/>Vector Store")]
            OLL["Ollama<br/>qwen2.5:7b"]
        end
    end

    NGX --> U & P & C & O & PAY & S & AN & CH
    U & C & PAY & S --> MY
    P & O --> PG
    AN & CH --> MO
    CH --> N4J & CHROMA & OLL
```

---

## 11. AI Architecture — 3 Models Comparison

```mermaid
graph LR
    subgraph "Input"
        A["Action Sequence<br/>[view, click, add_to_cart, ...]"]
        P["Product Sequence<br/>[P001, P002, P003, ...]"]
    end

    subgraph "Embedding Layer"
        AE["Action Embedding<br/>(9 actions, dim=32)"]
        PE["Product Embedding<br/>(50 products, dim=32)"]
    end

    subgraph "Recurrent Layer"
        RNN["Vanilla RNN<br/>(hidden=64, layers=2)"]
        LSTM["Standard LSTM<br/>(hidden=64, layers=2)"]
        BiLSTM["Bidirectional LSTM<br/>(hidden=64, layers=2)"]
    end

    subgraph "Classifier"
        CLS["Dropout → Linear(64→32)<br/>→ ReLU → Linear(32→8)"]
    end

    subgraph "Output"
        OUT["Next Action Prediction<br/>view | click | add_to_cart | purchase<br/>search | review | wishlist | share"]
    end

    A --> AE
    P --> PE
    AE --> RNN & LSTM & BiLSTM
    PE --> RNN & LSTM & BiLSTM
    RNN & LSTM & BiLSTM --> CLS
    CLS --> OUT
```

---

## 12. RAG Pipeline Architecture

```mermaid
graph TB
    subgraph "User Input"
        Q["User Query"]
        H["Chat History"]
    end

    subgraph "Retrieval"
        EMB["SentenceTransformers<br/>(paraphrase-multilingual-MiniLM)"]
        VS["ChromaDB<br/>Vector Search"]
        GR["Neo4j<br/>Graph Query"]
    end

    subgraph "Augmentation"
        CTX["Context Builder<br/>Vector chunks + Graph data"]
    end

    subgraph "Generation"
        PROMPT["Prompt Engineering<br/>System + Context + History + Query"]
        LLM["Ollama LLM<br/>qwen2.5:7b"]
    end

    subgraph "Output"
        RESP["AI Response"]
        SAVE["Save to MongoDB"]
    end

    Q --> EMB --> VS
    Q --> GR
    H --> PROMPT
    VS --> CTX
    GR --> CTX
    CTX --> PROMPT
    PROMPT --> LLM --> RESP
    RESP --> SAVE
```

---

*Tạo ngày: 2026-04-27*
