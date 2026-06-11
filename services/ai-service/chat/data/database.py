"""
MongoDB database layer using Motor (async driver).
Handles all database operations for the e-commerce AI system.
"""
import motor.motor_asyncio
from pymongo import IndexModel, ASCENDING, DESCENDING
from datetime import datetime
from typing import Optional, List, Dict, Any
import config


class MongoDB:
    """Async MongoDB client wrapper."""

    _instance = None
    _client = None
    _db = None

    @classmethod
    async def get_instance(cls) -> "MongoDB":
        if cls._instance is None:
            cls._instance = MongoDB()
            await cls._instance.connect()
        return cls._instance

    async def connect(self):
        """Connect to MongoDB and create indexes."""
        self._client = motor.motor_asyncio.AsyncIOMotorClient(config.MONGODB_URI)
        self._db = self._client[config.MONGODB_DB_NAME]
        await self._create_indexes()
        print(f"[DB] Connected to MongoDB: {config.MONGODB_DB_NAME}")

    async def close(self):
        if self._client:
            self._client.close()
            print("[DB] MongoDB connection closed.")

    @property
    def db(self):
        return self._db

    async def _create_indexes(self):
        """Create indexes for efficient querying."""
        # Customers
        await self._db.customers.create_indexes([
            IndexModel([("customer_id", ASCENDING)], unique=True),
            IndexModel([("segment", ASCENDING)]),
            IndexModel([("email", ASCENDING)], unique=True),
        ])
        # Products
        await self._db.products.create_indexes([
            IndexModel([("product_id", ASCENDING)], unique=True),
            IndexModel([("category", ASCENDING)]),
            IndexModel([("price", ASCENDING)]),
        ])
        # Orders
        await self._db.orders.create_indexes([
            IndexModel([("order_id", ASCENDING)], unique=True),
            IndexModel([("customer_id", ASCENDING)]),
            IndexModel([("created_at", DESCENDING)]),
        ])
        # Interactions
        await self._db.interactions.create_indexes([
            IndexModel([("customer_id", ASCENDING), ("timestamp", DESCENDING)]),
            IndexModel([("product_id", ASCENDING)]),
            IndexModel([("action", ASCENDING)]),
            IndexModel([("session_id", ASCENDING)]),
        ])
        # Reviews
        await self._db.reviews.create_indexes([
            IndexModel([("customer_id", ASCENDING)]),
            IndexModel([("product_id", ASCENDING)]),
        ])
        # Chat sessions
        await self._db.chat_sessions.create_indexes([
            IndexModel([("session_id", ASCENDING)], unique=True),
            IndexModel([("customer_id", ASCENDING)]),
        ])

    # ============ CUSTOMER OPERATIONS ============

    async def get_customer(self, customer_id: str) -> Optional[Dict]:
        return await self._db.customers.find_one(
            {"customer_id": customer_id}, {"_id": 0}
        )

    async def get_customers(
        self, skip: int = 0, limit: int = 20, segment: Optional[str] = None
    ) -> List[Dict]:
        query = {}
        if segment:
            query["segment"] = segment
        cursor = self._db.customers.find(query, {"_id": 0}).skip(skip).limit(limit)
        return await cursor.to_list(length=limit)

    async def get_customer_count(self) -> int:
        return await self._db.customers.count_documents({})

    async def search_customers(self, query: str, limit: int = 10) -> List[Dict]:
        """Search customers by name or email."""
        regex = {"$regex": query, "$options": "i"}
        cursor = self._db.customers.find(
            {"$or": [{"name": regex}, {"email": regex}, {"customer_id": regex}]},
            {"_id": 0},
        ).limit(limit)
        return await cursor.to_list(length=limit)

    # ============ PRODUCT OPERATIONS ============

    async def get_product(self, product_id: str) -> Optional[Dict]:
        return await self._db.products.find_one(
            {"product_id": product_id}, {"_id": 0}
        )

    async def get_products(
        self, skip: int = 0, limit: int = 20, category: Optional[str] = None
    ) -> List[Dict]:
        query = {}
        if category:
            query["category"] = category
        cursor = self._db.products.find(query, {"_id": 0}).skip(skip).limit(limit)
        return await cursor.to_list(length=limit)

    async def get_categories(self) -> List[str]:
        return await self._db.products.distinct("category")

    # ============ ORDER OPERATIONS ============

    async def get_customer_orders(
        self, customer_id: str, limit: int = 20
    ) -> List[Dict]:
        cursor = (
            self._db.orders.find({"customer_id": customer_id}, {"_id": 0})
            .sort("created_at", DESCENDING)
            .limit(limit)
        )
        return await cursor.to_list(length=limit)

    async def get_order_stats(self) -> Dict:
        pipeline = [
            {
                "$group": {
                    "_id": None,
                    "total_orders": {"$sum": 1},
                    "total_revenue": {"$sum": "$total_amount"},
                    "avg_order_value": {"$avg": "$total_amount"},
                }
            }
        ]
        result = await self._db.orders.aggregate(pipeline).to_list(1)
        return result[0] if result else {}

    async def get_revenue_by_month(self) -> List[Dict]:
        pipeline = [
            {
                "$group": {
                    "_id": {
                        "year": {"$year": "$created_at"},
                        "month": {"$month": "$created_at"},
                    },
                    "revenue": {"$sum": "$total_amount"},
                    "orders": {"$sum": 1},
                }
            },
            {"$sort": {"_id.year": 1, "_id.month": 1}},
            {"$limit": 12},
        ]
        return await self._db.orders.aggregate(pipeline).to_list(12)

    # ============ INTERACTION OPERATIONS ============

    async def get_customer_interactions(
        self, customer_id: str, limit: int = 100
    ) -> List[Dict]:
        cursor = (
            self._db.interactions.find({"customer_id": customer_id}, {"_id": 0})
            .sort("timestamp", DESCENDING)
            .limit(limit)
        )
        return await cursor.to_list(length=limit)

    async def get_interaction_sequences(
        self, customer_id: str, limit: int = 50
    ) -> List[Dict]:
        """Get ordered interaction sequence for behavior model input."""
        cursor = (
            self._db.interactions.find(
                {"customer_id": customer_id},
                {"_id": 0, "product_id": 1, "action": 1, "timestamp": 1, "category": 1},
            )
            .sort("timestamp", ASCENDING)
            .limit(limit)
        )
        return await cursor.to_list(length=limit)

    async def get_action_distribution(self) -> List[Dict]:
        pipeline = [
            {"$group": {"_id": "$action", "count": {"$sum": 1}}},
            {"$sort": {"count": -1}},
        ]
        return await self._db.interactions.aggregate(pipeline).to_list(20)

    # ============ SEGMENT OPERATIONS ============

    async def get_segment_distribution(self) -> List[Dict]:
        pipeline = [
            {"$group": {"_id": "$segment", "count": {"$sum": 1}}},
            {"$sort": {"count": -1}},
        ]
        return await self._db.customers.aggregate(pipeline).to_list(10)

    async def get_segment_revenue(self) -> List[Dict]:
        pipeline = [
            {
                "$group": {
                    "_id": "$segment",
                    "total_spent": {"$sum": "$total_spent"},
                    "avg_spent": {"$avg": "$total_spent"},
                    "count": {"$sum": 1},
                }
            },
            {"$sort": {"total_spent": -1}},
        ]
        return await self._db.customers.aggregate(pipeline).to_list(10)

    # ============ REVIEW OPERATIONS ============

    async def get_product_reviews(self, product_id: str) -> List[Dict]:
        cursor = (
            self._db.reviews.find({"product_id": product_id}, {"_id": 0})
            .sort("created_at", DESCENDING)
            .limit(20)
        )
        return await cursor.to_list(length=20)

    # ============ CHAT SESSION OPERATIONS ============

    async def save_chat_message(
        self, session_id: str, role: str, content: str,
        customer_id: Optional[str] = None
    ):
        await self._db.chat_sessions.update_one(
            {"session_id": session_id},
            {
                "$setOnInsert": {
                    "session_id": session_id,
                    "customer_id": customer_id,
                    "created_at": datetime.utcnow(),
                },
                "$push": {
                    "messages": {
                        "role": role,
                        "content": content,
                        "timestamp": datetime.utcnow(),
                    }
                },
                "$set": {"updated_at": datetime.utcnow()},
            },
            upsert=True,
        )

    async def get_chat_history(self, session_id: str) -> Optional[Dict]:
        return await self._db.chat_sessions.find_one(
            {"session_id": session_id}, {"_id": 0}
        )

    async def delete_chat_history(self, session_id: str):
        await self._db.chat_sessions.delete_one({"session_id": session_id})

    # ============ DASHBOARD AGGREGATIONS ============

    async def get_dashboard_stats(self) -> Dict:
        customer_count = await self._db.customers.count_documents({})
        product_count = await self._db.products.count_documents({})
        order_count = await self._db.orders.count_documents({})
        interaction_count = await self._db.interactions.count_documents({})

        order_stats = await self.get_order_stats()
        segments = await self.get_segment_distribution()
        revenue_monthly = await self.get_revenue_by_month()
        action_dist = await self.get_action_distribution()

        top_products_pipeline = [
            {"$unwind": "$products"},
            {
                "$group": {
                    "_id": "$products.product_id",
                    "total_sold": {"$sum": "$products.quantity"},
                    "revenue": {"$sum": {"$multiply": ["$products.price", "$products.quantity"]}},
                }
            },
            {"$sort": {"revenue": -1}},
            {"$limit": 10},
        ]
        top_products = await self._db.orders.aggregate(top_products_pipeline).to_list(10)

        # Enrich top products with names
        for p in top_products:
            prod = await self.get_product(p["_id"])
            p["name"] = prod["name"] if prod else p["_id"]
            p["category"] = prod.get("category", "N/A") if prod else "N/A"

        return {
            "customers": customer_count,
            "products": product_count,
            "orders": order_count,
            "interactions": interaction_count,
            "total_revenue": order_stats.get("total_revenue", 0),
            "avg_order_value": order_stats.get("avg_order_value", 0),
            "segments": [{"name": s["_id"], "count": s["count"]} for s in segments],
            "revenue_monthly": [
                {
                    "month": f"{r['_id']['year']}-{r['_id']['month']:02d}",
                    "revenue": r["revenue"],
                    "orders": r["orders"],
                }
                for r in revenue_monthly
            ],
            "action_distribution": [
                {"action": a["_id"], "count": a["count"]} for a in action_dist
            ],
            "top_products": top_products,
        }
