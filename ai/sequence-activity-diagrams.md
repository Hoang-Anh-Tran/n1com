# Biểu đồ Tuần tự (Sequence) & Biểu đồ Hoạt động (Activity)

> Cập nhật: 2026-05-11 — Đã loại bỏ Ollama, sử dụng Custom PyTorch AI

---

## 1. Sequence Diagram — Đăng ký & Đăng nhập

```mermaid
sequenceDiagram
    autonumber
    actor User as Khách hàng
    participant FE as Frontend (3000)
    participant GW as Nginx Gateway
    participant US as User Service (8000)
    participant DB as MySQL (ecom_user)

    Note over User,DB: === ĐĂNG KÝ ===
    User->>FE: Nhập thông tin đăng ký
    FE->>GW: POST /auth/register
    GW->>US: proxy → POST /auth/register
    US->>US: Validate (RegisterSerializer)
    alt Dữ liệu hợp lệ
        US->>DB: INSERT INTO user (username, email, password_hash, role='customer')
        DB-->>US: OK
        US->>US: RefreshToken.for_user(user) → JWT
        US-->>GW: 201 {user, tokens: {access, refresh}}
        GW-->>FE: 201 JSON
        FE-->>User: Đăng ký thành công + tự động đăng nhập
    else Dữ liệu không hợp lệ
        US-->>GW: 400 {errors}
        GW-->>FE: 400
        FE-->>User: Hiển thị lỗi
    end

    Note over User,DB: === ĐĂNG NHẬP ===
    User->>FE: Nhập username/password
    FE->>GW: POST /auth/login
    GW->>US: proxy → POST /auth/login
    US->>US: Validate (LoginSerializer)
    US->>DB: SELECT * FROM user WHERE username=?
    DB-->>US: User record
    US->>US: authenticate(username, password)
    alt Xác thực thành công
        US->>US: RefreshToken.for_user(user) → JWT
        US-->>GW: 200 {user, tokens: {access, refresh}}
        GW-->>FE: 200 JSON
        FE->>FE: Lưu JWT vào localStorage
        FE-->>User: Đăng nhập thành công
    else Sai mật khẩu
        US-->>GW: 401 {error: 'Invalid username or password'}
        GW-->>FE: 401
        FE-->>User: Sai tài khoản/mật khẩu
    end
```

---

## 2. Sequence Diagram — Xem sản phẩm & Thêm vào giỏ hàng

```mermaid
sequenceDiagram
    autonumber
    actor User as Khách hàng
    participant FE as Frontend (3000)
    participant PS as Product Service (8001)
    participant PG as PostgreSQL (ecom_product)
    participant CS as Cart Service (8002)
    participant MY as MySQL (ecom_cart)

    Note over User,MY: === XEM SẢN PHẨM ===
    User->>FE: Truy cập trang sản phẩm
    FE->>PS: GET /products/?category=Điện tử
    PS->>PG: SELECT p.*, c.name, e.brand, e.warranty FROM product p JOIN category c JOIN electronics e
    PG-->>PS: Product list + details
    PS-->>FE: 200 [{id, name, price, stock, category, electronics_detail, rating, tags}]
    FE-->>User: Hiển thị danh sách sản phẩm

    User->>FE: Click vào sản phẩm
    FE->>PS: GET /products/42/
    PS->>PG: SELECT * FROM product WHERE id=42 (+ select_related)
    PG-->>PS: Product + Book/Electronics/Fashion detail
    PS-->>FE: 200 {product detail + nested subclass}
    FE-->>User: Hiển thị chi tiết sản phẩm

    Note over User,MY: === THÊM VÀO GIỎ HÀNG ===
    User->>FE: Click "Thêm vào giỏ" (qty=2)
    FE->>CS: POST /cart/add {user_id:1, product_id:42, product_name:"iPhone", product_price:25000000, quantity:2}
    CS->>MY: SELECT * FROM cart WHERE user_id=1
    alt Giỏ hàng chưa tồn tại
        CS->>MY: INSERT INTO cart (user_id=1)
    end
    CS->>MY: SELECT * FROM cart_item WHERE cart_id=? AND product_id=42
    alt Item chưa có trong giỏ
        CS->>MY: INSERT INTO cart_item (cart_id, product_id, product_name, product_price, quantity=2)
    else Item đã có
        CS->>MY: UPDATE cart_item SET quantity = quantity + 2
    end
    MY-->>CS: OK
    CS-->>FE: 200 {status:'success', cart: {items, total}}
    FE-->>User: Cập nhật giỏ hàng UI
```

---

## 3. Sequence Diagram — Luồng Đặt hàng (Order → Payment → Shipping)

```mermaid
sequenceDiagram
    autonumber
    actor User as Khách hàng
    participant FE as Frontend (3000)
    participant OS as Order Service (8003)
    participant PG as PostgreSQL (ecom_order)
    participant PAY as Payment Service (8004)
    participant MY1 as MySQL (ecom_payment)
    participant US as User Service (8000)
    participant MY2 as MySQL (ecom_user)
    participant SH as Shipping Service (8005)
    participant MY3 as MySQL (ecom_shipping)

    Note over User,MY3: === TẠO ĐƠN HÀNG ===
    User->>FE: Click "Đặt hàng" + nhập địa chỉ
    FE->>OS: POST /orders/ {user_id, items:[{product_id, product_name, price, quantity}], shipping_address}
    OS->>OS: Validate (CreateOrderSerializer)
    OS->>OS: Tính total_price = Σ(price × quantity)
    OS->>PG: INSERT INTO orders (user_id, total_price, status='pending', shipping_address)
    PG-->>OS: order.id = 101
    OS->>PG: INSERT INTO order_item (order_id=101, product_id, product_name, price, quantity) × N items
    PG-->>OS: OK

    Note over OS,MY1: === GỌI PAYMENT (best effort) ===
    OS->>PAY: POST /payment/pay {order_id:101, amount:50000000, method:'cod'}
    PAY->>MY1: SELECT * FROM payment WHERE order_id=101
    alt Chưa có payment
        PAY->>MY1: INSERT INTO payment (order_id=101, amount, method='cod', status='success', transaction_id='TXN-A1B2C3')
        MY1-->>PAY: OK
        PAY-->>OS: 201 {status:'success', payment:{id, order_id, transaction_id}}
    else Đã có payment
        PAY-->>OS: 200 {status:'exists', payment:{...}}
    end

    Note over OS,MY2: === CẬP NHẬT USER STATS ===
    OS->>US: POST /auth/update-stats/ {user_id:1, amount:50000000}
    US->>MY2: SELECT * FROM user WHERE id=1
    US->>US: total_spent += 50000000, order_count += 1
    US->>US: Tính segment (VIP nếu > 10M)
    US->>MY2: UPDATE user SET total_spent=?, order_count=?, segment='VIP'
    MY2-->>US: OK
    US-->>OS: 200 {status:'success'}

    OS-->>FE: 201 {status:'success', order:{id:101, status:'pending', items, total_price}}
    FE-->>User: Đặt hàng thành công!

    Note over User,MY3: === STAFF XÁC NHẬN → SHIPPING ===
    rect rgb(240, 248, 255)
        Note right of FE: Staff/Admin thao tác
        FE->>OS: PUT /orders/101/status {status:'paid'}
        OS->>PG: UPDATE orders SET status='paid' WHERE id=101
        PG-->>OS: OK
        OS->>SH: POST /shipping/create {order_id:101, address:'123 ABC'}
        SH->>MY3: INSERT INTO shipment (order_id=101, address, status='processing', tracking_number='SHIP-X1Y2Z3', estimated_delivery=+3days)
        MY3-->>SH: OK
        SH-->>OS: 201 {status:'success', shipment:{tracking_number:'SHIP-X1Y2Z3'}}
        OS-->>FE: 200 {order: {status:'paid'}}
    end
```

---

## 4. Sequence Diagram — AI Chat (RAG + Behavior Prediction)

```mermaid
sequenceDiagram
    autonumber
    actor User as Khách hàng
    participant FE as Frontend (3000)
    participant CHAT as Chat Service (8007)
    participant CS as ChatService
    participant RAG as RAGEngine
    participant KB as ChromaDB
    participant NEO as Neo4j
    participant BP as BehaviorPredictor
    participant MONGO as MongoDB

    User->>FE: Gõ "Điện thoại nào tốt nhất dưới 10 triệu?"
    FE->>CHAT: POST /api/chat {message, session_id, customer_id:'C001'}
    CHAT->>CS: chat(message, session_id, customer_id)

    Note over CS,MONGO: === BEHAVIOR CONTEXT ===
    CS->>MONGO: get_customer('C001')
    MONGO-->>CS: {name:'Nguyễn Văn A', segment:'VIP'}
    CS->>MONGO: get_interaction_sequences('C001', limit=50)
    MONGO-->>CS: [{action:'view', product_id:'PRD-001'}, ...]
    CS->>BP: predict(interactions, customer)
    BP->>BP: Encode action_ids + product_ids (max 10 steps)
    BP->>BP: model_best(a_tensor, p_tensor) → logits
    BP->>BP: softmax → predicted_action='purchase' (conf=0.85)
    BP-->>CS: {purchase_probability, predicted_segment, churn_risk, next_items, top_categories}
    CS->>CS: Build behavior_context from template

    Note over CS,NEO: === RAG RETRIEVAL ===
    CS->>RAG: generate(query, behavior_context, chat_history)
    RAG->>KB: vector search (SentenceTransformer embed → top-5 chunks)
    KB-->>RAG: [{text, metadata, relevance_score}]
    RAG->>NEO: Cypher query (MATCH Product-BELONGS_TO-Category WHERE name CONTAINS 'điện thoại')
    NEO-->>RAG: [{name:'iPhone 15', price:9990000, category:'Điện tử'}]
    RAG->>RAG: Merge vector + graph results
    RAG->>RAG: Build context string
    RAG-->>CS: {answer: context, sources: ['KB doc1', 'Neo4j']}

    Note over CS,MONGO: === SAVE & RESPOND ===
    CS->>CS: Append to session history (in-memory)
    CS->>MONGO: save_chat_message(session_id, 'user', message)
    CS->>MONGO: save_chat_message(session_id, 'assistant', answer)
    CS->>CS: Generate suggestions (keyword-based)
    CS-->>CHAT: {session_id, answer, sources, suggestions, customer_id, timestamp}
    CHAT-->>FE: 200 JSON
    FE-->>User: Hiển thị câu trả lời + gợi ý
```

---

## 5. Sequence Diagram — Product AI Chatbot (Custom PyTorch RAG)

```mermaid
sequenceDiagram
    autonumber
    actor User as Khách hàng
    participant FE as Frontend
    participant BOT as ProductChatService
    participant PRAG as ProductRAGEngine
    participant PIPE as CustomRAGPipeline
    participant TOK as BPE Tokenizer
    participant ENC as BiTransformer Encoder
    participant VS as Vector Store

    User->>FE: Chat trong category "Điện tử"
    FE->>BOT: POST /api/products/chat {message, category:'dien_tu'}
    BOT->>BOT: Validate category_id ∈ VALID_CATEGORY_IDS
    BOT->>BOT: Create/get session key = "dien_tu::session-123"
    BOT->>PRAG: generate(query, category_id='dien_tu', chat_history)

    alt Pipeline chưa init hoặc chưa train
        PRAG-->>BOT: {answer: "⚠️ AI đang nâng cấp..."}
    else Pipeline sẵn sàng
        PRAG->>PIPE: generate_answer(query, 'dien_tu')

        Note over PIPE,VS: === RETRIEVE ===
        PIPE->>TOK: encode(query, max_length=128)
        TOK-->>PIPE: token_ids [102, 45, 88, ...]
        PIPE->>ENC: forward(input_ids, attention_mask)
        ENC-->>PIPE: query_embedding (256-dim vector)
        PIPE->>VS: search(query_emb, 'dien_tu', top_k=5)
        VS-->>PIPE: [{text, metadata, score}]

        Note over PIPE,PIPE: === SAFEGUARDS ===
        PIPE->>PIPE: Keyword Filter (loại stopwords, penalize nếu không match)
        PIPE->>PIPE: Similarity Gap Filter (loại score < 60% best)
        PIPE->>PIPE: Brand Enforcement (kiểm tra tên riêng)

        alt Không có tài liệu đạt chuẩn
            PIPE-->>PRAG: ("🛡️ Ngoài phạm vi chuyên môn...", [])
        else Có tài liệu phù hợp
            PIPE->>PIPE: Strict Expertise Check (score > similarity_threshold)
            PIPE->>PIPE: Build Structured Answer từ top-3 docs
            PIPE-->>PRAG: (structured_answer, retrieved_docs)
        end

        PRAG-->>BOT: {answer, sources, category}
    end

    BOT->>BOT: Save to session history
    BOT->>BOT: Get category suggestions
    BOT-->>FE: {session_id, answer, sources, suggestions, category_name}
    FE-->>User: Hiển thị câu trả lời
```

---

## 6. Sequence Diagram — Dự đoán hành vi (Analytics)

```mermaid
sequenceDiagram
    autonumber
    actor Admin as Admin/Staff
    participant FE as Admin Dashboard (3001)
    participant AN as Analytics Service (8006)
    participant BP as BehaviorPredictor
    participant MODEL as model_best (RNN/LSTM/BiLSTM)
    participant MONGO as MongoDB

    Admin->>FE: Mở Dashboard → chọn khách hàng C001
    FE->>AN: GET /api/analytics/customer/C001

    AN->>MONGO: get_customer('C001')
    MONGO-->>AN: {name, email, segment}
    AN->>MONGO: get_customer_orders('C001', limit=10)
    MONGO-->>AN: [orders]
    AN->>MONGO: get_customer_interactions('C001', limit=50)
    MONGO-->>AN: [{action_type:'view', product_id:'PRD-001'}, ...]

    alt Có interaction history
        AN->>BP: predict_next_action(actions[:10], products[:10])
        BP->>BP: Map actions → action2idx, products → product2idx
        BP->>BP: Pad sequences to length 10
        BP->>MODEL: forward(action_tensor, product_tensor)
        MODEL-->>BP: logits [8 dims]
        BP->>BP: softmax(logits) → probabilities
        BP->>BP: argmax → predicted_action='add_to_cart'
        BP-->>AN: {predicted_action:'add_to_cart', confidence:0.72, probabilities:{view:0.05, click:0.08, add_to_cart:0.72, purchase:0.10, ...}, model:'BiLSTM'}
    end

    AN-->>FE: {customer, orders, recent_interactions, prediction, total_orders, total_interactions}
    FE-->>Admin: Hiển thị chi tiết KH + biểu đồ dự đoán

    Note over Admin,MONGO: === XEM SO SÁNH 3 MODELS ===
    Admin->>FE: Click tab "Model Comparison"
    FE->>AN: GET /api/analytics/models/comparison
    AN->>BP: get_comparison_results()
    BP-->>AN: {models:{RNN:{accuracy, f1}, LSTM:{...}, BiLSTM:{...}}, model_best:'BiLSTM', plots:[...]}
    AN-->>FE: JSON + plot URLs
    FE-->>Admin: Hiển thị biểu đồ so sánh Accuracy/F1/Loss
```

---

## 7. Sequence Diagram — Knowledge Base Management

```mermaid
sequenceDiagram
    autonumber
    actor Admin as Admin
    participant FE as Admin Dashboard (3001)
    participant CHAT as Chat Service (8007)
    participant KBB as KBBuilder
    participant CHROMA as ChromaDB
    participant FS as File System

    Admin->>FE: Upload tài liệu mới
    FE->>CHAT: POST /api/kb/documents {filename:'policy.md', content:'...'}
    CHAT->>KBB: add_document('policy.md', content)
    KBB->>FS: Write file → knowledge_base/documents/policy.md
    FS-->>KBB: OK
    KBB->>KBB: Split content → chunks (size=500, overlap=50)
    KBB->>KBB: SentenceTransformer.encode(chunks)
    KBB->>CHROMA: collection.add(embeddings, documents, metadatas)
    CHROMA-->>KBB: OK
    KBB-->>CHAT: {status:'success', chunks_added:15}
    CHAT-->>FE: 200 JSON
    FE-->>Admin: Tài liệu đã được index

    Admin->>FE: Click "Rebuild Index"
    FE->>CHAT: POST /api/kb/rebuild
    CHAT->>KBB: build_index(force_rebuild=True)
    KBB->>CHROMA: Delete collection
    KBB->>FS: Read all documents/*.md
    KBB->>KBB: Split all → chunks
    KBB->>KBB: Encode all chunks
    KBB->>CHROMA: collection.add(all embeddings)
    CHROMA-->>KBB: OK
    KBB-->>CHAT: {status:'success', total_chunks:150}
    CHAT-->>FE: 200 JSON
    FE-->>Admin: Rebuild hoàn tất
```

---

## 8. Activity Diagram — Đăng ký tài khoản

```mermaid
flowchart TD
    A([Bắt đầu]) --> B[Khách hàng mở trang đăng ký]
    B --> C[Nhập username, email, password]
    C --> D{Dữ liệu hợp lệ?}
    D -- Không --> E[Hiển thị lỗi validation]
    E --> C
    D -- Có --> F[User Service tạo User mới]
    F --> G[role = 'customer', segment = 'Mới']
    G --> H[Lưu vào MySQL ecom_user]
    H --> I[Tạo JWT Token - access + refresh]
    I --> J[Trả về user info + tokens]
    J --> K[Frontend lưu JWT vào localStorage]
    K --> L[Chuyển hướng đến trang chủ]
    L --> M([Kết thúc])
```

---

## 9. Activity Diagram — Luồng Mua hàng đầy đủ

```mermaid
flowchart TD
    A([Bắt đầu]) --> B[Khách hàng duyệt sản phẩm]
    B --> C[GET /products/ từ Product Service]
    C --> D[Hiển thị danh sách sản phẩm]
    D --> E[Chọn sản phẩm → xem chi tiết]
    E --> F{Muốn mua?}
    F -- Không --> D
    F -- Có --> G[Click Thêm vào giỏ]
    G --> H[POST /cart/add → Cart Service]
    H --> I{Item đã có trong giỏ?}
    I -- Có --> J[quantity += new_qty]
    I -- Không --> K[Tạo CartItem mới]
    J --> L[Cập nhật giỏ hàng UI]
    K --> L
    L --> M{Tiếp tục mua?}
    M -- Có --> D
    M -- Không --> N[Xem giỏ hàng]
    N --> O[Nhập địa chỉ giao hàng]
    O --> P[Click Đặt hàng]
    P --> Q[POST /orders/ → Order Service]
    Q --> R[Tạo Order + OrderItems]
    R --> S[Gọi Payment Service]
    S --> T[Tạo Payment - status = success]
    T --> U[Gọi User Service update-stats]
    U --> V{total_spent > 10M?}
    V -- Có --> W[segment = VIP]
    V -- Không --> X{total_spent > 5M?}
    X -- Có --> Y[segment = Thân thiết]
    X -- Không --> Z[Giữ segment hiện tại]
    W --> AA[Trả về order thành công]
    Y --> AA
    Z --> AA
    AA --> AB([Kết thúc])
```

---

## 10. Activity Diagram — Xử lý đơn hàng (Order Lifecycle)

```mermaid
flowchart TD
    A([Đơn hàng được tạo]) --> B["status = 'pending'"]
    B --> C{Staff xác nhận?}
    C -- Không --> D{Hủy đơn?}
    D -- Có --> E["status = 'cancelled'"]
    E --> F([Kết thúc])
    D -- Không --> C
    C -- Có --> G["status = 'confirmed'"]
    G --> H{Thanh toán thành công?}
    H -- Không --> I[Chờ thanh toán lại]
    I --> H
    H -- Có --> J["status = 'paid'"]
    J --> K[Order Service gọi Shipping Service]
    K --> L[Tạo Shipment]
    L --> M["tracking_number = 'SHIP-XXXXXXXX'"]
    M --> N["shipment.status = 'processing'"]
    N --> O["order.status = 'shipping'"]
    O --> P{Giao hàng thành công?}
    P -- Không --> Q["shipment.status = 'returned'"]
    Q --> F
    P -- Có --> R["shipment.status = 'delivered'"]
    R --> S["order.status = 'delivered'"]
    S --> F
```

---

## 11. Activity Diagram — AI Chat (RAG Pipeline)

```mermaid
flowchart TD
    A([Khách hàng gửi tin nhắn]) --> B{Có customer_id?}
    B -- Có --> C[Truy vấn MongoDB: customer info]
    C --> D[Truy vấn interactions - 50 gần nhất]
    D --> E[BehaviorPredictor.predict]
    E --> F[Tính purchase_probability, churn_risk]
    F --> G[Build behavior_context template]
    G --> H[RAG Retrieval]
    B -- Không --> H

    H --> I[ChromaDB: vector search top-5]
    I --> J[Neo4j: Cypher query sản phẩm + category]
    J --> K[Merge results: vector + graph]
    K --> L[Build context string]
    L --> M[Tạo answer từ context]

    M --> N[Lưu vào session - in-memory]
    N --> O[Persist vào MongoDB]
    O --> P[Generate suggestions - keyword-based]
    P --> Q[Trả về response]
    Q --> R([Hiển thị cho khách hàng])
```

---

## 12. Activity Diagram — Product AI RAG (Custom PyTorch)

```mermaid
flowchart TD
    A([Nhận query + category_id]) --> B{category hợp lệ?}
    B -- Không --> C[Trả về lỗi category]
    C --> Z([Kết thúc])
    B -- Có --> D{Pipeline đã init?}
    D -- Không --> E["Trả về: AI đang nâng cấp"]
    E --> Z
    D -- Có --> F{Vector Store đã build cho category?}
    F -- Không --> G["Trả về: Dữ liệu chưa index"]
    G --> Z
    F -- Có --> H[BPE Tokenizer encode query]
    H --> I[BiTransformer Encoder → 256-dim vector]
    I --> J[Vector Store search - top_k=5]
    J --> K[Keyword Filter]
    K --> L{Có keyword match?}
    L -- Không --> M["Penalize score × 0.1"]
    L -- Có --> N["Boost score × 1.0-1.2"]
    M --> O[Similarity Gap Filter]
    N --> O
    O --> P["Loại docs có score < 60% best"]
    P --> Q{Có brand trong query?}
    Q -- Có --> R[Brand Enforcement Filter]
    R --> S{Còn tài liệu?}
    Q -- Không --> S
    S -- Không --> T["🛡️ Từ chối: ngoài phạm vi chuyên môn"]
    T --> Z
    S -- Có --> U{score > similarity_threshold?}
    U -- Không --> V["⚠️ Độ tin cậy thấp"]
    V --> Z
    U -- Có --> W[Build Structured Answer từ top-3 docs]
    W --> X[Trả về answer + sources]
    X --> Z
```

---

## 13. Activity Diagram — Dự đoán hành vi khách hàng

```mermaid
flowchart TD
    A([Admin xem khách hàng]) --> B[GET /api/analytics/customer/C001]
    B --> C[MongoDB: get customer info]
    C --> D[MongoDB: get orders - limit 10]
    D --> E[MongoDB: get interactions - limit 50]
    E --> F{Có interaction history?}
    F -- Không --> G[prediction = null]
    G --> L
    F -- Có --> H[Lấy 10 interactions gần nhất]
    H --> I["Map actions → indices (action2idx)"]
    I --> J["Map products → indices (product2idx)"]
    J --> K{Sequence < 10?}
    K -- Có --> K1[Pad bằng 0 ở đầu]
    K1 --> K2
    K -- Không --> K2[Truncate lấy 10 cuối]
    K2 --> K3["model_best.forward(action_tensor, product_tensor)"]
    K3 --> K4["softmax → probabilities cho 8 actions"]
    K4 --> K5["argmax → predicted_action"]
    K5 --> L[Trả về customer + orders + prediction]
    L --> M[Hiển thị trên Dashboard]
    M --> N([Kết thúc])
```

---

## 14. Activity Diagram — Training & Model Selection

```mermaid
flowchart TD
    A([Bắt đầu train_compare.py]) --> B[Load data từ MongoDB/CSV]
    B --> C[Preprocessing: encode actions + products]
    C --> D[Split: Train/Val/Test]

    D --> E1[Train BehaviorRNN]
    D --> E2[Train BehaviorLSTM]
    D --> E3[Train BehaviorBiLSTM]

    E1 --> F1[Evaluate: accuracy, F1, loss]
    E2 --> F2[Evaluate: accuracy, F1, loss]
    E3 --> F3[Evaluate: accuracy, F1, loss]

    F1 --> G[So sánh 3 models]
    F2 --> G
    F3 --> G

    G --> H["Chọn model_best (highest val_accuracy)"]
    H --> I["Save model_best.pt + model_meta.pt"]
    I --> J["Save comparison_results.json"]
    J --> K[Generate plots: loss curves, accuracy, F1, confusion matrices]
    K --> L([Kết thúc - Model sẵn sàng cho inference])
```

---

*Cập nhật lần cuối: 2026-05-11*
