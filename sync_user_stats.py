"""
Sync user stats (total_spent, order_count, segment) from existing orders.
Run once after fixing the checkout bug.
"""
import pymysql
import psycopg2
import psycopg2.extras

print("=" * 50)
print("🔄 Syncing user stats from orders...")
print("=" * 50)

# 1. Get order stats per user from PostgreSQL
try:
    pg_conn = psycopg2.connect(
        dbname="ecom_order", user="ecom_admin",
        password="Ecom@2026!", host="localhost"
    )
    with pg_conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cur:
        cur.execute("""
            SELECT user_id, COUNT(*) as order_count, COALESCE(SUM(total_price), 0) as total_spent
            FROM orders
            WHERE user_id > 0
            GROUP BY user_id
        """)
        order_stats = cur.fetchall()
    pg_conn.close()
    print(f"  ✅ Found order stats for {len(order_stats)} users")
except Exception as e:
    print(f"  ❌ PostgreSQL error: {e}")
    exit(1)

# 2. Update user table in MySQL
try:
    mysql_conn = pymysql.connect(
        host="localhost", user="ecom_admin",
        password="Ecom@2026!", db="ecom_user",
        cursorclass=pymysql.cursors.DictCursor
    )
    updated = 0
    with mysql_conn.cursor() as cur:
        for stat in order_stats:
            user_id = stat['user_id']
            order_count = stat['order_count']
            total_spent = float(stat['total_spent'])

            # Determine segment
            if total_spent > 10000000:
                segment = 'VIP'
            elif total_spent > 5000000:
                segment = 'Thân thiết'
            elif total_spent > 1000000:
                segment = 'Tiềm năng'
            else:
                segment = 'Mới'

            cur.execute("""
                UPDATE user SET total_spent = %s, order_count = %s, segment = %s
                WHERE id = %s
            """, (total_spent, order_count, segment, user_id))
            if cur.rowcount > 0:
                updated += 1

    mysql_conn.commit()
    mysql_conn.close()
    print(f"  ✅ Updated {updated} users in MySQL")
except Exception as e:
    print(f"  ❌ MySQL error: {e}")
    exit(1)

print()
print(f"✅ Done! Synced {updated}/{len(order_stats)} user stats.")
print("   Segments: VIP (>10M), Thân thiết (>5M), Tiềm năng (>1M), Mới (<1M)")
