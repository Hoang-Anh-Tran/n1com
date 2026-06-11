#!/usr/bin/env python
"""
🔄 MongoDB → SQL Migration Script
Chuyển dữ liệu từ MongoDB Atlas sang MySQL/PostgreSQL databases.

Collections:
  customers (502) → user-service (MySQL ecom_user)
  products (40)   → product-service (PostgreSQL ecom_product)
  reviews (2000)  → product-service (PostgreSQL ecom_product)
  orders (5008)   → order-service (PostgreSQL ecom_order)
  staff (1)       → user-service (MySQL ecom_user)
  
Lưu ý: interactions (20008) và chat_sessions (9) giữ nguyên trong MongoDB
        vì được dùng bởi AI services (analytics, chat).
"""
import os
import sys
import json
import pymongo
import pymysql
import psycopg2
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv

# Load .env
ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / '.env')

# ─── MongoDB connection ───
MONGO_URI = os.getenv('MONGODB_URI', 'mongodb+srv://ecomm:Finn123456@ecomm.5xfxs2f.mongodb.net/?appName=ecomm')
MONGO_DB = os.getenv('MONGODB_DB_NAME', 'healthmart_ai')

# ─── MySQL connection ───
MYSQL_CFG = {
    'host': os.getenv('MYSQL_HOST', 'localhost'),
    'port': int(os.getenv('MYSQL_PORT', 3306)),
    'user': os.getenv('MYSQL_USER', 'ecom_admin'),
    'password': os.getenv('MYSQL_PASSWORD', 'Ecom@2026!'),
    'charset': 'utf8mb4',
}

# ─── PostgreSQL connection ───
PG_CFG = {
    'host': os.getenv('PG_HOST', 'localhost'),
    'port': int(os.getenv('PG_PORT', 5432)),
    'user': os.getenv('PG_USER', 'ecom_admin'),
    'password': os.getenv('PG_PASSWORD', 'Ecom@2026!'),
}


def get_mongo():
    client = pymongo.MongoClient(MONGO_URI)
    return client[MONGO_DB]


def get_mysql(db_name):
    return pymysql.connect(database=db_name, **MYSQL_CFG)


def get_pg(db_name):
    return psycopg2.connect(dbname=db_name, **PG_CFG)


# ═══════════════════════════════════════
# 1. Migrate customers + staff → user-service (MySQL ecom_user)
# ═══════════════════════════════════════
def migrate_users():
    print("\n" + "="*60)
    print("👤 Migrating customers + staff → ecom_user (MySQL)")
    print("="*60)
    
    mongo = get_mongo()
    conn = get_mysql('ecom_user')
    cur = conn.cursor()
    
    # Map status VN → EN for order status
    STATUS_MAP = {
        'Mới': 'Mới',
        'Thân thiết': 'Thân thiết',
        'Thường xuyên': 'Thường xuyên',
        'Tiềm năng rời bỏ': 'Tiềm năng rời bỏ',
        'VIP': 'VIP',
    }
    
    # --- Staff ---
    staff_count = 0
    for s in mongo.staff.find():
        try:
            # Django password hash (pbkdf2) — tạm dùng dummy hash, user sẽ cần reset
            # Dùng format: pbkdf2_sha256$<iterations>$<salt>$<hash>
            # Tạm set password plain, Django admin sẽ hash lại khi cần
            cur.execute("""
                INSERT INTO user (password, is_superuser, username, first_name, last_name, 
                    email, is_staff, is_active, date_joined, role, phone, address, 
                    segment, total_spent, order_count)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                'pbkdf2_sha256$600000$salt$hash',  # placeholder — sẽ set lại bằng manage.py
                s.get('role') == 'admin',  # is_superuser
                s.get('email', '').split('@')[0],  # username
                s.get('name', '').split()[0] if s.get('name') else '',
                ' '.join(s.get('name', '').split()[1:]) if s.get('name') else '',
                s.get('email', ''),
                True,  # is_staff
                True,
                datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'staff',
                '', '', 'Mới', 0, 0
            ))
            staff_count += 1
        except Exception as e:
            print(f"  ⚠ Staff {s.get('email')}: {e}")
    
    print(f"  ✅ Staff: {staff_count} records")
    
    # --- Customers ---
    customer_count = 0
    customer_id_map = {}  # customer_id (CUST-0001) → SQL id
    
    for c in mongo.customers.find():
        try:
            cust_id = c.get('customer_id', '')
            name_parts = c.get('name', '').split()
            first_name = name_parts[0] if name_parts else ''
            last_name = ' '.join(name_parts[1:]) if len(name_parts) > 1 else ''
            
            reg_date = c.get('registration_date')
            if isinstance(reg_date, str):
                reg_date = datetime.strptime(reg_date, '%Y-%m-%d %H:%M:%S')
            elif isinstance(reg_date, datetime):
                pass
            else:
                reg_date = datetime.now()
                
            cur.execute("""
                INSERT INTO user (password, is_superuser, username, first_name, last_name,
                    email, is_staff, is_active, date_joined, role, phone, address,
                    segment, total_spent, order_count)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                'pbkdf2_sha256$600000$salt$hash',  # placeholder
                False,
                cust_id.lower().replace('-', '_'),  # e.g. cust_0001
                first_name,
                last_name,
                c.get('email', ''),
                False,
                True,
                reg_date.strftime('%Y-%m-%d %H:%M:%S'),
                'customer',
                '',
                c.get('location', ''),
                c.get('segment', 'Mới'),
                c.get('total_spent', 0),
                c.get('order_count', 0),
            ))
            customer_id_map[cust_id] = cur.lastrowid
            customer_count += 1
        except Exception as e:
            print(f"  ⚠ Customer {c.get('customer_id')}: {e}")
    
    conn.commit()
    print(f"  ✅ Customers: {customer_count} records")
    
    cur.close()
    conn.close()
    return customer_id_map


# ═══════════════════════════════════════
# 2. Migrate products + reviews → product-service (PostgreSQL ecom_product)
# ═══════════════════════════════════════
def migrate_products():
    print("\n" + "="*60)
    print("🛍️  Migrating products + reviews → ecom_product (PostgreSQL)")
    print("="*60)
    
    mongo = get_mongo()
    conn = get_pg('ecom_product')
    cur = conn.cursor()
    
    # --- Categories ---
    CATEGORY_MAP = {
        'dien_tu': ('Điện tử', '📱', '#3b82f6'),
        'thoi_trang': ('Thời trang', '👗', '#ec4899'),
        'lam_dep': ('Làm đẹp', '💄', '#f43f5e'),
        'thuc_pham': ('Thực phẩm', '🍎', '#22c55e'),
        'sach': ('Sách', '📚', '#8b5cf6'),
        'the_thao': ('Thể thao', '⚽', '#f97316'),
        'nha_cua': ('Nhà cửa', '🏠', '#06b6d4'),
        'y_te': ('Y tế', '🏥', '#ef4444'),
        'o_to': ('Ô tô', '🚗', '#6366f1'),
        'do_choi': ('Đồ chơi', '🧸', '#eab308'),
    }
    
    cat_id_map = {}  # category key → SQL id
    for key, (name, icon, color) in CATEGORY_MAP.items():
        cur.execute("""
            INSERT INTO category (name, icon, color, description)
            VALUES (%s, %s, %s, %s) RETURNING id
        """, (name, icon, color, f'Danh mục {name}'))
        cat_id_map[key] = cur.fetchone()[0]
    
    print(f"  ✅ Categories: {len(cat_id_map)} records")
    
    # --- Products ---
    product_count = 0
    product_id_map = {}  # product_id (PRD-0001) → SQL id
    
    for p in mongo.products.find():
        try:
            prd_id = p.get('product_id', '')
            cat_key = p.get('category', 'dien_tu')
            cat_sql_id = cat_id_map.get(cat_key, cat_id_map.get('dien_tu'))
            
            created = p.get('created_at')
            if isinstance(created, str):
                created = datetime.strptime(created, '%Y-%m-%d %H:%M:%S')
            elif not isinstance(created, datetime):
                created = datetime.now()
            
            tags = p.get('tags', [])
            if not isinstance(tags, list):
                tags = []
            
            cur.execute("""
                INSERT INTO product (name, price, stock, description, category_id, 
                    rating, review_count, tags, created_at, updated_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING id
            """, (
                p.get('name', ''),
                p.get('price', 0),
                p.get('stock', 0),
                p.get('description', ''),
                cat_sql_id,
                p.get('rating', 0),
                p.get('review_count', 0),
                json.dumps(tags, ensure_ascii=False),
                created,
                datetime.now(),
            ))
            product_id_map[prd_id] = cur.fetchone()[0]
            product_count += 1
        except Exception as e:
            print(f"  ⚠ Product {p.get('product_id')}: {e}")
    
    print(f"  ✅ Products: {product_count} records")
    
    # --- Reviews ---
    review_count = 0
    for r in mongo.reviews.find():
        try:
            prd_id = r.get('product_id', '')
            product_sql_id = product_id_map.get(prd_id)
            
            created = r.get('created_at')
            if isinstance(created, str):
                created = datetime.strptime(created, '%Y-%m-%d %H:%M:%S')
            elif not isinstance(created, datetime):
                created = datetime.now()
            
            cur.execute("""
                INSERT INTO review (customer_id, product_id, product_name, rating, comment, created_at)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (
                r.get('customer_id', ''),
                product_sql_id,
                r.get('product_name', ''),
                r.get('rating', 5),
                r.get('comment', ''),
                created,
            ))
            review_count += 1
        except Exception as e:
            print(f"  ⚠ Review: {e}")
    
    conn.commit()
    print(f"  ✅ Reviews: {review_count} records")
    
    cur.close()
    conn.close()
    return product_id_map


# ═══════════════════════════════════════
# 3. Migrate orders → order-service (PostgreSQL ecom_order)
# ═══════════════════════════════════════
def migrate_orders(customer_id_map, product_id_map):
    print("\n" + "="*60)
    print("📦 Migrating orders → ecom_order (PostgreSQL)")
    print("="*60)
    
    mongo = get_mongo()
    conn = get_pg('ecom_order')
    cur = conn.cursor()
    
    STATUS_MAP = {
        'Chờ xác nhận': 'pending',
        'Hoàn thành': 'delivered',
        'Đang giao': 'shipping',
        'Đã hủy': 'cancelled',
    }
    
    order_count = 0
    order_item_count = 0
    
    for o in mongo.orders.find():
        try:
            cust_id = o.get('customer_id', '')
            user_sql_id = customer_id_map.get(cust_id, 0)
            
            created = o.get('created_at')
            if isinstance(created, str):
                created = datetime.strptime(created, '%Y-%m-%d %H:%M:%S')
            elif not isinstance(created, datetime):
                created = datetime.now()
            
            status = STATUS_MAP.get(o.get('status', ''), 'pending')
            
            cur.execute("""
                INSERT INTO orders (user_id, total_price, status, shipping_address, created_at, updated_at)
                VALUES (%s, %s, %s, %s, %s, %s) RETURNING id
            """, (
                user_sql_id,
                o.get('total_amount', 0),
                status,
                '',  # MongoDB doesn't have shipping_address
                created,
                datetime.now(),
            ))
            order_sql_id = cur.fetchone()[0]
            order_count += 1
            
            # Order Items
            products = o.get('products', [])
            if isinstance(products, list):
                for item in products:
                    prd_id = item.get('product_id', '')
                    cur.execute("""
                        INSERT INTO order_item (order_id, product_id, product_name, price, quantity)
                        VALUES (%s, %s, %s, %s, %s)
                    """, (
                        order_sql_id,
                        product_id_map.get(prd_id, 0),
                        item.get('name', ''),
                        item.get('price', 0),
                        item.get('quantity', 1),
                    ))
                    order_item_count += 1
        except Exception as e:
            print(f"  ⚠ Order {o.get('order_id')}: {e}")
    
    conn.commit()
    print(f"  ✅ Orders: {order_count} records")
    print(f"  ✅ Order Items: {order_item_count} records")
    
    cur.close()
    conn.close()


# ═══════════════════════════════════════
# 4. Migrate orders → payment-service (MySQL ecom_payment)
# ═══════════════════════════════════════
def migrate_payments():
    print("\n" + "="*60)
    print("💳 Migrating order payments → ecom_payment (MySQL)")
    print("="*60)
    
    mongo = get_mongo()
    conn = get_mysql('ecom_payment')
    cur = conn.cursor()
    
    METHOD_MAP = {
        'COD': 'cod',
        'Chuyển khoản': 'bank',
        'Thẻ tín dụng': 'card',
        'Ví MoMo': 'momo',
        'ZaloPay': 'zalopay',
    }
    
    STATUS_MAP = {
        'Hoàn thành': 'success',
        'Đang giao': 'success',
        'Chờ xác nhận': 'pending',
        'Đã hủy': 'failed',
    }
    
    payment_count = 0
    # Use order SQL id sequence (starts from 1)
    order_seq = 0
    
    for o in mongo.orders.find():
        try:
            order_seq += 1
            method = METHOD_MAP.get(o.get('payment_method', 'COD'), 'cod')
            status = STATUS_MAP.get(o.get('status', ''), 'pending')
            
            created = o.get('created_at')
            if isinstance(created, str):
                created = datetime.strptime(created, '%Y-%m-%d %H:%M:%S')
            elif not isinstance(created, datetime):
                created = datetime.now()
            
            import uuid
            txn_id = f"TXN-{uuid.uuid4().hex[:10].upper()}" if status == 'success' else None
            
            cur.execute("""
                INSERT INTO payment (order_id, amount, status, method, transaction_id, created_at, updated_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (
                order_seq,
                o.get('total_amount', 0),
                status,
                method,
                txn_id,
                created.strftime('%Y-%m-%d %H:%M:%S'),
                datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            ))
            payment_count += 1
        except Exception as e:
            print(f"  ⚠ Payment for order {order_seq}: {e}")
    
    conn.commit()
    print(f"  ✅ Payments: {payment_count} records")
    
    cur.close()
    conn.close()


# ═══════════════════════════════════════
# MAIN
# ═══════════════════════════════════════
def main():
    print("╔══════════════════════════════════════════════════════════╗")
    print("║  🔄 MongoDB → SQL Data Migration                        ║")
    print("║  healthmart_ai → MySQL/PostgreSQL                       ║")
    print("╚══════════════════════════════════════════════════════════╝")
    
    # 1. Users
    customer_id_map = migrate_users()
    
    # 2. Products + Reviews
    product_id_map = migrate_products()
    
    # 3. Orders
    migrate_orders(customer_id_map, product_id_map)
    
    # 4. Payments
    migrate_payments()
    
    # Summary
    print("\n" + "="*60)
    print("📊 MIGRATION SUMMARY")
    print("="*60)
    print(f"  MySQL  (ecom_user)    : {len(customer_id_map) + 1} users (502 customers + 1 staff)")
    print(f"  PG     (ecom_product) : 10 categories + {len(product_id_map)} products + reviews")
    print(f"  PG     (ecom_order)   : orders + order_items")
    print(f"  MySQL  (ecom_payment) : payments")
    print()
    print("  ℹ️  interactions (20008) và chat_sessions (9) giữ nguyên MongoDB")
    print("     → Dùng bởi AI analytics-service và chat-service")
    print()
    print("  ⚠️  Passwords của users là placeholder. Chạy lệnh sau để set password admin:")
    print("     cd services/user-service && python manage.py shell -c \"")
    print("       from api.models import User; u=User.objects.get(role='staff');")
    print("       u.set_password('admin123'); u.save(); print('Done!')\"")
    print()
    print("✅ MIGRATION COMPLETE!")


if __name__ == '__main__':
    main()
