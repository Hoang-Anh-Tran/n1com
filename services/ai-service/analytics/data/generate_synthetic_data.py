"""
Generate synthetic e-commerce data and populate MongoDB.
Creates realistic Vietnamese e-commerce data.
"""
import asyncio
import random
import sys
import os
from datetime import datetime, timedelta
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import motor.motor_asyncio
import config

# Vietnamese data
VIETNAMESE_FIRST_NAMES = [
    "An", "Anh", "Bảo", "Bình", "Chi", "Công", "Cường", "Dũng", "Duy",
    "Đức", "Giang", "Hà", "Hải", "Hạnh", "Hiền", "Hoàng", "Hồng",
    "Hương", "Huy", "Khánh", "Lan", "Linh", "Long", "Mai", "Minh",
    "Nam", "Ngọc", "Nhân", "Phong", "Phúc", "Quang", "Sơn", "Tâm",
    "Thảo", "Thiên", "Thu", "Thủy", "Tiến", "Trang", "Trung", "Tuấn",
    "Tùng", "Uyên", "Vân", "Vinh", "Xuân", "Yến",
]

VIETNAMESE_LAST_NAMES = [
    "Nguyễn", "Trần", "Lê", "Phạm", "Hoàng", "Huỳnh", "Phan", "Vũ",
    "Võ", "Đặng", "Bùi", "Đỗ", "Hồ", "Ngô", "Dương", "Lý",
]

CITIES = [
    "Hà Nội", "TP. Hồ Chí Minh", "Đà Nẵng", "Hải Phòng", "Cần Thơ",
    "Nha Trang", "Huế", "Biên Hòa", "Vũng Tàu", "Quy Nhơn",
    "Buôn Ma Thuột", "Thái Nguyên", "Nam Định", "Vinh", "Đà Lạt",
]

PRODUCT_CATALOG = {
    "dien_tu": {
        "subcategories": ["Smartphone", "Laptop", "Tai nghe", "Phụ kiện"],
        "products": [
            ("iPhone 16 Pro Max 256GB", 34990000, "Flagship Apple mới nhất với chip A18 Pro, camera 48MP, màn hình Super Retina XDR 6.9 inch"),
            ("Samsung Galaxy S25 Ultra", 33990000, "Siêu phẩm Android với bút S-Pen, camera 200MP, chip Snapdragon 8 Elite"),
            ("Xiaomi 15 Pro", 16990000, "Flagship Xiaomi với Leica camera, chip Snapdragon 8 Elite, sạc nhanh 120W"),
            ("MacBook Air M4 15 inch", 37990000, "Laptop mỏng nhẹ nhất với chip M4, 16GB RAM, 512GB SSD, pin 18 tiếng"),
            ("Dell XPS 14", 42990000, "Ultrabook cao cấp, màn hình OLED 3.2K, Intel Core Ultra 7"),
            ("AirPods Pro 3", 6990000, "Tai nghe không dây cao cấp, chống ồn chủ động ANC, chip H3"),
            ("Cáp sạc USB-C 2m", 190000, "Cáp sạc nhanh 60W, bền, dây dài 2m"),
        ]
    },
    "thoi_trang": {
        "subcategories": ["Áo", "Quần", "Giày dép", "Phụ kiện"],
        "products": [
            ("Áo polo nam Uniqlo", 590000, "Áo polo cotton 100%, form regular fit, nhiều màu"),
            ("Quần jeans nữ Levi's 501", 1890000, "Quần jeans ống đứng cổ điển, cotton wash nhẹ"),
            ("Giày Nike Air Force 1 '07", 2990000, "Giày sneaker kinh điển, da trắng, đế Air"),
            ("Balo laptop Herschel", 1790000, "Balo đựng laptop 15.6 inch, chống nước, ngăn thông minh"),
            ("Đồng hồ Casio G-Shock GA-2100", 3290000, "Đồng hồ thể thao chống sốc 200m, carbon core guard"),
        ]
    },
    "nha_cua": {
        "subcategories": ["Nhà bếp", "Điện gia dụng", "Nội thất"],
        "products": [
            ("Nồi chiên không dầu Philips 6.2L", 3490000, "Nồi chiên không dầu kỹ thuật số, 6.2 lít, 8 chương trình nấu"),
            ("Robot hút bụi Ecovacs Deebot T30", 12990000, "Robot hút bụi lau nhà tự động, trạm giặt sấy, AI navigation"),
            ("Máy lọc không khí Xiaomi 4 Pro", 4990000, "HEPA H13, diện tích 60m², hiển thị PM2.5, điều khiển app"),
            ("Bộ nồi inox Fissler 4 món", 8990000, "Bộ nồi inox 18/10 Đức, đáy 3 lớp, dùng bếp từ"),
            ("Quạt trần Panasonic", 4290000, "Quạt trần 5 cánh, điều khiển remote, đèn LED tích hợp"),
        ]
    },
    "lam_dep": {
        "subcategories": ["Skincare", "Makeup", "Chăm sóc tóc"],
        "products": [
            ("Serum Vitamin C The Ordinary", 290000, "Serum sáng da 23% Vitamin C, chiết xuất tự nhiên"),
            ("Kem chống nắng Anessa SPF50+", 490000, "Kem chống nắng Nhật, chống nước, dạng sữa nhẹ"),
            ("Son MAC Lipstick Matte", 590000, "Son lì nhẹ môi, bảng màu đa dạng, lên sắc chuẩn"),
            ("Dầu gội Moroccanoil", 790000, "Dầu gội argan oil phục hồi tóc hư tổn, 250ml"),
            ("Cushion Laneige Neo", 890000, "Phấn nước che phủ cao, SPF50, lâu trôi 24h"),
        ]
    },
    "sach": {
        "subcategories": ["Sách", "Văn phòng phẩm", "Đồ dùng học tập"],
        "products": [
            ("Đắc Nhân Tâm - Dale Carnegie", 86000, "Sách kỹ năng giao tiếp kinh điển, bìa cứng"),
            ("Atomic Habits - James Clear", 149000, "Sách về thói quen, bestseller toàn cầu, bản tiếng Việt"),
            ("Bút Pilot FriXion 0.5mm", 45000, "Bút gel xóa được, nét mảnh 0.5mm"),
            ("Sổ Moleskine Classic A5", 590000, "Sổ tay bìa cứng cao cấp, giấy ivory 70g, 240 trang"),
        ]
    },
    "y_te": {
        "subcategories": ["Thuốc", "Thực phẩm chức năng", "Thiết bị y tế"],
        "products": [
            ("Vitamin C DHC", 150000, "Viên uống bổ sung Vitamin C tăng cường sức đề kháng"),
            ("Viên sủi Plusssz Gold", 80000, "Viên sủi bổ sung vitamin tổng hợp, tăng cường thể lực"),
            ("Máy đo huyết áp Omron", 1200000, "Máy đo huyết áp bắp tay tự động, độ chính xác cao"),
        ]
    },
    "do_choi": {
        "subcategories": ["Đồ chơi giáo dục", "Đồ chơi mô hình", "Board game"],
        "products": [
            ("Lego Classic 1000 mảnh", 790000, "Đồ chơi lắp ráp trí tuệ cho phái trẻ em"),
            ("Board Game Mèo nổ", 150000, "Trò chơi thẻ thẻ bài siêu vui nhộn giải trí cho gia đình"),
        ]
    },
    "the_thao": {
        "subcategories": ["Dụng cụ thể thao", "Quần áo thể thao", "Outdoor"],
        "products": [
            ("Tạ tay cao su 5kg", 450000, "Tạ tay bọc cao su chống trượt tốt, dành cho tập luyện cơ bắp"),
            ("Vợt cầu lông Yonex Astrox", 1500000, "Vợt cầu lông khung thân carbon siêu nhẹ và bền"),
        ]
    },
    "thuc_pham": {
        "subcategories": ["Thực phẩm sạch", "Đồ uống", "Gia vị"],
        "products": [
            ("Mật ong hoa rừng nguyên chất 1L", 350000, "Mật ong khai thác tự nhiên, mang lại dinh dưỡng cao"),
            ("Trà Oolong thượng hạng hộp gỗ", 220000, "Hộp trà đặc sản lý tưởng dùng làm quà biếu"),
        ]
    },
    "o_to": {
        "subcategories": ["Phụ kiện ô tô", "Chăm sóc ô tô"],
        "products": [
            ("Bơm lốp ô tô cầm tay Xiaomi", 890000, "Bơm điện tử thông minh, với tính năng tự động ngắt"),
            ("Nước rửa kính ô tô Wurth", 120000, "Nước rửa kính cao cấp, làm sạch siêu đỉnh bay mọi bụi bẩn"),
        ]
    }
}

ACTIONS = ["view", "click", "add_to_cart", "purchase", "review", "search", "wishlist"]
ACTION_WEIGHTS = [35, 25, 15, 10, 5, 8, 2]
SEGMENTS = ["VIP", "Thân thiết", "Thường xuyên", "Mới", "Tiềm năng rời bỏ"]


def generate_products():
    """Generate product documents."""
    products = []
    pid = 1
    for category, data in PRODUCT_CATALOG.items():
        subcats = data["subcategories"]
        for name, price, description in data["products"]:
            subcat = random.choice(subcats)
            tags = [category.lower(), subcat.lower()]
            if price > 10000000:
                tags.append("cao cấp")
            elif price > 3000000:
                tags.append("tầm trung")
            else:
                tags.append("phổ thông")

            products.append({
                "product_id": f"PRD-{pid:04d}",
                "name": name,
                "category": category,
                "subcategory": subcat,
                "price": price,
                "description": description,
                "rating": round(random.uniform(3.5, 5.0), 1),
                "review_count": random.randint(10, 2000),
                "stock": random.randint(0, 500),
                "tags": tags,
                "created_at": datetime(2024, 1, 1) + timedelta(days=random.randint(0, 365)),
            })
            pid += 1
    return products


def generate_customers(n=500):
    """Generate customer documents."""
    customers = []
    for i in range(1, n + 1):
        first = random.choice(VIETNAMESE_FIRST_NAMES)
        last = random.choice(VIETNAMESE_LAST_NAMES)
        name = f"{last} {first}"
        age = random.randint(18, 65)
        gender = random.choice(["Nam", "Nữ"])
        city = random.choice(CITIES)
        reg_date = datetime(2023, 1, 1) + timedelta(days=random.randint(0, 730))

        # Simulate different spending patterns
        segment_roll = random.random()
        if segment_roll < 0.05:
            segment = "VIP"
            total_spent = random.uniform(50_000_000, 200_000_000)
            order_count = random.randint(20, 80)
        elif segment_roll < 0.2:
            segment = "Thân thiết"
            total_spent = random.uniform(10_000_000, 50_000_000)
            order_count = random.randint(10, 30)
        elif segment_roll < 0.5:
            segment = "Thường xuyên"
            total_spent = random.uniform(3_000_000, 15_000_000)
            order_count = random.randint(5, 15)
        elif segment_roll < 0.8:
            segment = "Mới"
            total_spent = random.uniform(200_000, 5_000_000)
            order_count = random.randint(1, 5)
        else:
            segment = "Tiềm năng rời bỏ"
            total_spent = random.uniform(1_000_000, 10_000_000)
            order_count = random.randint(3, 10)

        email_base = f"{first.lower().replace(' ', '')}{i}"
        customers.append({
            "customer_id": f"CUST-{i:04d}",
            "name": name,
            "email": f"{email_base}@email.com",
            "age": age,
            "gender": gender,
            "location": city,
            "registration_date": reg_date,
            "total_spent": round(total_spent),
            "order_count": order_count,
            "segment": segment,
        })
    return customers


def generate_orders(customers, products, n=5000):
    """Generate order documents."""
    orders = []
    statuses = ["Hoàn thành", "Đang giao", "Đã hủy", "Chờ xác nhận"]
    status_weights = [70, 15, 5, 10]

    for i in range(1, n + 1):
        customer = random.choice(customers)
        num_items = random.choices([1, 2, 3, 4, 5], weights=[40, 30, 15, 10, 5])[0]
        order_products = random.sample(products, min(num_items, len(products)))

        items = []
        total = 0
        for prod in order_products:
            qty = random.choices([1, 2, 3], weights=[70, 25, 5])[0]
            price = prod["price"]
            # Occasional discount
            if random.random() < 0.3:
                price = int(price * random.uniform(0.8, 0.95))
            items.append({
                "product_id": prod["product_id"],
                "name": prod["name"],
                "quantity": qty,
                "price": price,
            })
            total += price * qty

        reg = customer["registration_date"]
        order_date = reg + timedelta(
            days=random.randint(0, max(1, (datetime(2026, 4, 1) - reg).days))
        )

        orders.append({
            "order_id": f"ORD-{i:06d}",
            "customer_id": customer["customer_id"],
            "products": items,
            "total_amount": total,
            "status": random.choices(statuses, weights=status_weights)[0],
            "payment_method": random.choice(["COD", "Thẻ tín dụng", "Chuyển khoản", "Ví MoMo", "ZaloPay"]),
            "created_at": order_date,
        })
    return orders


def generate_interactions(customers, products, n=20000):
    """Generate interaction/behavior events."""
    interactions = []

    for i in range(1, n + 1):
        customer = random.choice(customers)
        product = random.choice(products)
        action = random.choices(ACTIONS, weights=ACTION_WEIGHTS)[0]

        reg = customer["registration_date"]
        ts = reg + timedelta(
            seconds=random.randint(0, max(1, int((datetime(2026, 4, 1) - reg).total_seconds())))
        )
        session_id = f"SES-{customer['customer_id']}-{ts.strftime('%Y%m%d')}-{random.randint(1, 5)}"

        interaction = {
            "customer_id": customer["customer_id"],
            "product_id": product["product_id"],
            "category": product["category"],
            "action": action,
            "timestamp": ts,
            "session_id": session_id,
        }

        if action == "search":
            interaction["search_query"] = random.choice([
                product["name"].split()[0],
                product["category"],
                product.get("subcategory", ""),
            ])

        interactions.append(interaction)

    return interactions


def generate_reviews(customers, products, n=2000):
    """Generate product reviews."""
    reviews = []
    positive_comments = [
        "Sản phẩm rất tốt, đúng mô tả!",
        "Giao hàng nhanh, đóng gói cẩn thận",
        "Chất lượng tuyệt vời, sẽ mua lại",
        "Rất hài lòng với sản phẩm này",
        "Giá cả hợp lý, chất lượng ổn",
        "Shop tư vấn nhiệt tình, sản phẩm đẹp",
        "Dùng rất thích, recommend cho mọi người",
        "Chính hãng 100%, rất yên tâm",
    ]
    neutral_comments = [
        "Sản phẩm bình thường, tạm được",
        "Được, nhưng có thể cải thiện thêm",
        "Giao hàng hơi chậm nhưng sản phẩm ok",
        "Đúng mô tả, không có gì đặc biệt",
    ]
    negative_comments = [
        "Sản phẩm không như mong đợi",
        "Giao hàng chậm, đóng gói không cẩn thận",
        "Chất lượng không tương xứng với giá",
    ]

    for i in range(n):
        customer = random.choice(customers)
        product = random.choice(products)
        rating = random.choices([5, 4, 3, 2, 1], weights=[35, 30, 20, 10, 5])[0]

        if rating >= 4:
            comment = random.choice(positive_comments)
        elif rating == 3:
            comment = random.choice(neutral_comments)
        else:
            comment = random.choice(negative_comments)

        reg = customer["registration_date"]
        review_date = reg + timedelta(
            days=random.randint(1, max(2, (datetime(2026, 4, 1) - reg).days))
        )

        reviews.append({
            "customer_id": customer["customer_id"],
            "product_id": product["product_id"],
            "product_name": product["name"],
            "rating": rating,
            "comment": comment,
            "created_at": review_date,
        })
    return reviews


async def populate_database():
    """Generate all data and insert into MongoDB."""
    print("=" * 60)
    print("🚀 Generating synthetic e-commerce data...")
    print("=" * 60)

    client = motor.motor_asyncio.AsyncIOMotorClient(config.MONGODB_URI)
    db = client[config.MONGODB_DB_NAME]

    # Drop existing collections
    for col in ["customers", "products", "orders", "interactions", "reviews"]:
        await db[col].drop()
        print(f"  ✓ Dropped collection: {col}")

    # Generate data
    print("\n📦 Generating products...")
    products = generate_products()
    await db.products.insert_many(products)
    print(f"  ✓ Inserted {len(products)} products")

    print("👤 Generating customers...")
    customers = generate_customers(500)
    await db.customers.insert_many(customers)
    print(f"  ✓ Inserted {len(customers)} customers")

    print("🛒 Generating orders...")
    orders = generate_orders(customers, products, 5000)
    await db.orders.insert_many(orders)
    print(f"  ✓ Inserted {len(orders)} orders")

    print("🔄 Generating interactions...")
    interactions = generate_interactions(customers, products, 20000)
    # Insert in batches
    batch_size = 5000
    for j in range(0, len(interactions), batch_size):
        batch = interactions[j : j + batch_size]
        await db.interactions.insert_many(batch)
    print(f"  ✓ Inserted {len(interactions)} interactions")

    print("⭐ Generating reviews...")
    reviews = generate_reviews(customers, products, 2000)
    await db.reviews.insert_many(reviews)
    print(f"  ✓ Inserted {len(reviews)} reviews")

    # Create indexes
    print("\n📇 Creating indexes...")
    await db.customers.create_index([("customer_id", 1)], unique=True)
    await db.customers.create_index([("segment", 1)])
    await db.products.create_index([("product_id", 1)], unique=True)
    await db.products.create_index([("category", 1)])
    await db.orders.create_index([("order_id", 1)], unique=True)
    await db.orders.create_index([("customer_id", 1)])
    await db.orders.create_index([("created_at", -1)])
    await db.interactions.create_index([("customer_id", 1), ("timestamp", -1)])
    await db.interactions.create_index([("action", 1)])
    await db.reviews.create_index([("product_id", 1)])
    print("  ✓ All indexes created")

    client.close()
    print("\n" + "=" * 60)
    print("✅ Database populated successfully!")
    print(f"   📊 {len(customers)} customers | {len(products)} products")
    print(f"   🛒 {len(orders)} orders | 🔄 {len(interactions)} interactions")
    print(f"   ⭐ {len(reviews)} reviews")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(populate_database())
