"""
Generate data_user500.csv — User Behavior Data
500 users × 8 action types with REALISTIC behavioral patterns.

Patterns modeled:
  P1  Browse   : search → view → view → click
  P2  Funnel   : view → click → add_to_cart → purchase
  P3  Engage   : purchase → review → share
  P4  Wishlist : view → click → wishlist → view
  P5  Abandon  : view → click → add_to_cart → view → search
  P6  Return   : search → click → view → click → purchase
  P7  Quick    : search → click → add_to_cart → purchase → review
  P8  Casual   : view → view → view → view
"""
import asyncio
import csv
import random
import sys
import os
from datetime import datetime, timedelta
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

ACTIONS = ["view", "click", "add_to_cart", "purchase",
           "search", "review", "wishlist", "share"]

# Behavioral patterns (transition probabilities)
PATTERNS = {
    "browse":   ["search", "view", "view", "click"],
    "funnel":   ["view", "click", "add_to_cart", "purchase"],
    "engage":   ["purchase", "review", "share"],
    "wishlist": ["view", "click", "wishlist", "view"],
    "abandon":  ["view", "click", "add_to_cart", "view", "search"],
    "return":   ["search", "click", "view", "click", "purchase"],
    "quick":    ["search", "click", "add_to_cart", "purchase", "review"],
    "casual":   ["view", "view", "view", "view"],
}

# Probability that a user follows each pattern
PATTERN_WEIGHTS = {
    "browse":   0.20,
    "funnel":   0.25,
    "engage":   0.08,
    "wishlist": 0.08,
    "abandon":  0.15,
    "return":   0.10,
    "quick":    0.07,
    "casual":   0.07,
}


def generate_user_sessions(user_id, product_ids, n_sessions=8):
    """Generate realistic sessions for one user."""
    rows = []
    patterns = list(PATTERNS.keys())
    weights = [PATTERN_WEIGHTS[p] for p in patterns]

    base_time = datetime(2024, random.randint(1, 6), random.randint(1, 28),
                         random.randint(8, 22), random.randint(0, 59))

    for session_i in range(n_sessions):
        # Pick a pattern
        pattern_name = random.choices(patterns, weights=weights, k=1)[0]
        sequence = list(PATTERNS[pattern_name])

        # Add some noise (10% chance to insert random action)
        noisy_seq = []
        for action in sequence:
            if random.random() < 0.08:
                noisy_seq.append(random.choice(ACTIONS))
            noisy_seq.append(action)

        # Generate timestamps within session
        session_start = base_time + timedelta(days=session_i * random.randint(1, 5),
                                              hours=random.randint(-3, 3))
        pid = random.choice(product_ids)

        for step_i, action in enumerate(noisy_seq):
            ts = session_start + timedelta(seconds=step_i * random.randint(5, 120))
            # 30% chance to interact with a different product mid-session
            if step_i > 0 and random.random() < 0.3:
                pid = random.choice(product_ids)
            rows.append({
                "user_id": user_id,
                "product_id": pid,
                "action": action,
                "timestamp": ts.strftime("%Y-%m-%d %H:%M:%S"),
            })

    return rows


async def generate_from_mongodb():
    """Pull product IDs from MongoDB, generate patterned behavior data."""
    from data.database import MongoDB
    db = await MongoDB.get_instance()

    print("📥 Loading product/customer IDs from MongoDB...")
    customers = await db._db.customers.find({}, {"_id": 0, "customer_id": 1}).to_list(length=None)
    products = await db._db.products.find({}, {"_id": 0, "product_id": 1}).to_list(length=None)

    user_ids = sorted(set(c["customer_id"] for c in customers))[:500]
    product_ids = [p["product_id"] for p in products]

    print(f"  Users: {len(user_ids)}, Products: {len(product_ids)}")

    # Generate sessions for each user
    all_rows = []
    for uid in user_ids:
        n_sessions = random.randint(5, 15)
        rows = generate_user_sessions(uid, product_ids, n_sessions)
        all_rows.extend(rows)

    all_rows.sort(key=lambda r: (r["user_id"], r["timestamp"]))
    return all_rows


def save_csv(rows, path):
    """Save rows to CSV and print stats."""
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["user_id", "product_id", "action", "timestamp"])
        writer.writeheader()
        writer.writerows(rows)

    unique_users = len(set(r["user_id"] for r in rows))
    action_counts = Counter(r["action"] for r in rows)

    print(f"\n✅ Saved {path}")
    print(f"   {len(rows)} rows | {unique_users} users | {len(action_counts)} action types")
    print(f"   Action distribution:")
    for a in ACTIONS:
        pct = action_counts.get(a, 0) / len(rows) * 100
        print(f"     {a:15s}: {action_counts.get(a, 0):5d}  ({pct:5.1f}%)")


async def main():
    print("═" * 55)
    print("📊 Generating data_user500.csv (with behavioral patterns)")
    print("═" * 55)
    rows = await generate_from_mongodb()
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    save_csv(rows, os.path.join(base, "data_user500.csv"))


if __name__ == "__main__":
    asyncio.run(main())
