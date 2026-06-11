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
    "Điện thoại": {
        "subcategories": ["Smartphone", "Phụ kiện điện thoại", "Tai nghe"],
        "products": [
            ("iPhone 16 Pro Max 256GB", 34990000, "Flagship Apple mới nhất với chip A18 Pro, camera 48MP, màn hình Super Retina XDR 6.9 inch"),
            ("Samsung Galaxy S25 Ultra", 33990000, "Siêu phẩm Android với bút S-Pen, camera 200MP, chip Snapdragon 8 Elite"),
            ("Xiaomi 15 Pro", 16990000, "Flagship Xiaomi với Leica camera, chip Snapdragon 8 Elite, sạc nhanh 120W"),
            ("OPPO Find X8 Pro", 24990000, "Camera Hasselblad, màn hình AMOLED 120Hz, pin 5800mAh"),
            ("iPhone 15", 19990000, "iPhone phổ thông với Dynamic Island, chip A16, camera 48MP"),
            ("Samsung Galaxy A55 5G", 9490000, "Smartphone tầm trung 5G, màn hình Super AMOLED, pin 5000mAh"),
            ("Ốp lưng iPhone 16 MagSafe", 890000, "Ốp lưng silicone chính hãng Apple, tương thích MagSafe"),
            ("AirPods Pro 3", 6990000, "Tai nghe không dây cao cấp, chống ồn chủ động ANC, chip H3"),
            ("Samsung Galaxy Buds FE", 1990000, "Tai nghe true wireless, chống ồn, bass mạnh"),
            ("Cáp sạc USB-C 2m", 190000, "Cáp sạc nhanh 60W, bền, dây dài 2m"),
        ]
    },
    "Laptop": {
        "subcategories": ["Laptop văn phòng", "Laptop gaming", "Phụ kiện laptop"],
        "products": [
            ("MacBook Air M4 15 inch", 37990000, "Laptop mỏng nhẹ nhất với chip M4, 16GB RAM, 512GB SSD, pin 18 tiếng"),
            ("Dell XPS 14", 42990000, "Ultrabook cao cấp, màn hình OLED 3.2K, Intel Core Ultra 7"),
            ("Lenovo ThinkPad X1 Carbon Gen 12", 38990000, "Laptop doanh nhân, bền bỉ, bàn phím tuyệt vời, 14 inch 2.8K"),
            ("ASUS ROG Strix G16", 32990000, "Laptop gaming RTX 4070, i9-14900HX, 16GB RAM, 165Hz"),
            ("Acer Nitro V 15", 18990000, "Laptop gaming giá tốt, RTX 4050, AMD Ryzen 7"),
            ("HP Pavilion 15", 14990000, "Laptop văn phòng, AMD Ryzen 5, 16GB RAM, SSD 512GB"),
            ("Chuột Logitech MX Master 3S", 2490000, "Chuột không dây ergonomic, sạc USB-C, 8000 DPI"),
            ("Bàn phím cơ Keychron K8 Pro", 2190000, "Bàn phím cơ không dây, hot-swap, RGB"),
        ]
    },
    "Thời trang": {
        "subcategories": ["Áo", "Quần", "Giày dép", "Phụ kiện"],
        "products": [
            ("Áo polo nam Uniqlo", 590000, "Áo polo cotton 100%, form regular fit, nhiều màu"),
            ("Quần jeans nữ Levi's 501", 1890000, "Quần jeans ống đứng cổ điển, cotton wash nhẹ"),
            ("Giày Nike Air Force 1 '07", 2990000, "Giày sneaker kinh điển, da trắng, đế Air"),
            ("Áo hoodie Adidas Essentials", 1490000, "Áo hoodie fleece ấm áp, logo thêu, túi kangaroo"),
            ("Váy midi hoa nhí", 490000, "Váy midi vải chiffon hoa nhí vintage, thắt eo"),
            ("Balo laptop Herschel", 1790000, "Balo đựng laptop 15.6 inch, chống nước, ngăn thông minh"),
            ("Kính mát Ray-Ban Wayfarer", 3990000, "Kính mát polarized UV400, gọng acetate cổ điển"),
            ("Đồng hồ Casio G-Shock GA-2100", 3290000, "Đồng hồ thể thao chống sốc 200m, carbon core guard"),
        ]
    },
    "Gia dụng": {
        "subcategories": ["Nhà bếp", "Điện gia dụng", "Nội thất"],
        "products": [
            ("Nồi chiên không dầu Philips 6.2L", 3490000, "Nồi chiên không dầu kỹ thuật số, 6.2 lít, 8 chương trình nấu"),
            ("Robot hút bụi Ecovacs Deebot T30", 12990000, "Robot hút bụi lau nhà tự động, trạm giặt sấy, AI navigation"),
            ("Máy lọc không khí Xiaomi 4 Pro", 4990000, "HEPA H13, diện tích 60m², hiển thị PM2.5, điều khiển app"),
            ("Bộ nồi inox Fissler 4 món", 8990000, "Bộ nồi inox 18/10 Đức, đáy 3 lớp, dùng bếp từ"),
            ("Máy pha cà phê DeLonghi Magnifica", 15990000, "Máy pha espresso tự động, xay hạt tươi, 15 bar"),
            ("Đèn bàn LED Xiaomi Mijia", 890000, "Đèn bàn thông minh, điều chỉnh nhiệt độ màu, bảo vệ mắt"),
            ("Quạt trần Panasonic", 4290000, "Quạt trần 5 cánh, điều khiển remote, đèn LED tích hợp"),
        ]
    },
    "Mỹ phẩm": {
        "subcategories": ["Skincare", "Makeup", "Chăm sóc tóc"],
        "products": [
            ("Serum Vitamin C The Ordinary", 290000, "Serum sáng da 23% Vitamin C, chiết xuất tự nhiên"),
            ("Kem chống nắng Anessa SPF50+", 490000, "Kem chống nắng Nhật, chống nước, dạng sữa nhẹ"),
            ("Son MAC Lipstick Matte", 590000, "Son lì nhẹ môi, bảng màu đa dạng, lên sắc chuẩn"),
            ("Sữa rửa mặt CeraVe Foaming", 350000, "Sữa rửa mặt dịu nhẹ, ceramide, cho da dầu"),
            ("Dầu gội Moroccanoil", 790000, "Dầu gội argan oil phục hồi tóc hư tổn, 250ml"),
            ("Mặt nạ giấy Innisfree Green Tea", 25000, "Mặt nạ dưỡng ẩm trà xanh Jeju, 1 miếng"),
            ("Cushion Laneige Neo", 890000, "Phấn nước che phủ cao, SPF50, lâu trôi 24h"),
        ]
    },
    "Sách & Văn phòng phẩm": {
        "subcategories": ["Sách", "Văn phòng phẩm", "Đồ dùng học tập"],
        "products": [
            ("Đắc Nhân Tâm - Dale Carnegie", 86000, "Sách kỹ năng giao tiếp kinh điển, bìa cứng"),
            ("Atomic Habits - James Clear", 149000, "Sách về thói quen, bestseller toàn cầu, bản tiếng Việt"),
            ("Bút Pilot FriXion 0.5mm", 45000, "Bút gel xóa được, nét mảnh 0.5mm"),
            ("Sổ Moleskine Classic A5", 590000, "Sổ tay bìa cứng cao cấp, giấy ivory 70g, 240 trang"),
            ("Bộ bút màu Faber-Castell 48 màu", 290000, "Bút lông màu nước chuyên nghiệp, 48 màu"),
        ]
    },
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
