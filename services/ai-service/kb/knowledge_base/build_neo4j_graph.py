"""
Build Knowledge Graph in Neo4j for the E-commerce System
Nodes: User, Product, Category
Relationships: 
- User -[ACTION {timestamp}]-> Product
- Product -[BELONGS_TO]-> Category
"""
import asyncio
import csv
import os
from neo4j import AsyncGraphDatabase
import psycopg2
import psycopg2.extras

NEO4J_URI = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASS = "admin123"

PG_DB = "ecom_product"
PG_USER = "ecom_admin"
PG_PASS = "Ecom@2026!"
PG_HOST = "localhost"

# Use the correct path for analytics
CSV_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 
                        "analytics", "data_user500.csv")

class KBGraphBuilder:
    def __init__(self):
        self.driver = AsyncGraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASS))
        # Sync connection for simplicity since it's just a one-time build
        self.pg_conn = psycopg2.connect(
            dbname=PG_DB, user=PG_USER, password=PG_PASS, host=PG_HOST
        )

    async def close(self):
        await self.driver.close()
        self.pg_conn.close()

    async def build_graph(self):
        print("🚀 Starting Neo4j Knowledge Graph Build...")
        await self._clear_db()
        await self._create_constraints()
        await self._import_products_and_categories()
        await self._import_user_interactions()
        print("✅ Graph build complete!")

    async def _clear_db(self):
        print("  🧹 Clearing existing Neo4j Database...")
        async with self.driver.session() as session:
            await session.run("MATCH (n) DETACH DELETE n")

    async def _create_constraints(self):
        print("  🔑 Creating constraints/indexes...")
        async with self.driver.session() as session:
            await session.run("CREATE CONSTRAINT user_id IF NOT EXISTS FOR (u:User) REQUIRE u.id IS UNIQUE")
            await session.run("CREATE CONSTRAINT product_id IF NOT EXISTS FOR (p:Product) REQUIRE p.id IS UNIQUE")
            await session.run("CREATE CONSTRAINT category_id IF NOT EXISTS FOR (c:Category) REQUIRE c.name IS UNIQUE")

    async def _import_products_and_categories(self):
        print("  📦 Importing Products & Categories from PostgreSQL...")
        cursor = self.pg_conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
        cursor.execute("""
            SELECT p.id, p.name, p.price, p.description, c.name as category_name
            FROM product p
            LEFT JOIN category c ON p.category_id = c.id
        """)
        products = cursor.fetchall()
        
        async with self.driver.session() as session:
            for p in products:
                # Use PostgreSQL id (converted to string to match Neo4j property type)
                pid = str(p["id"])
                name = p["name"] or "Unknown"
                price = float(p["price"] or 0)
                category = p["category_name"] or "Uncategorized"
                description = p["description"] or ""
                
                query = """
                MERGE (c:Category {name: $category})
                MERGE (pr:Product {id: $pid})
                SET pr.name = $name, pr.price = $price, pr.description = $description
                MERGE (pr)-[:BELONGS_TO]->(c)
                """
                await session.run(query, pid=pid, name=name, price=price, 
                                  category=category, description=description)
        print(f"    Added {len(products)} products to Graph.")
        cursor.close()

    async def _import_user_interactions(self):
        print("  👤 Importing User Interactions from CSV...")
        if not os.path.exists(CSV_PATH):
            print(f"    ❌ file not found: {CSV_PATH}")
            return

        interactions = []
        with open(CSV_PATH, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                interactions.append(row)

        print(f"    Loading {len(interactions)} interactions in batches...")
        
        batch_size = 2000
        async with self.driver.session() as session:
            for i in range(0, len(interactions), batch_size):
                batch = interactions[i:i+batch_size]
                
                # We use UNWIND in cypher to process batch efficiently
                for action in ["view", "click", "add_to_cart", "purchase", "search", "review", "wishlist", "share"]:
                    action_batch = [r for r in batch if r["action"].lower() == action]
                    if action_batch:
                        cypher = f"""
                        UNWIND $batch AS row
                        MERGE (u:User {{id: row.user_id}})
                        MERGE (p:Product {{id: row.product_id}})
                        MERGE (u)-[:{action.upper()} {{timestamp: row.timestamp}}]->(p)
                        """
                        await session.run(cypher, batch=action_batch)
                        
                print(f"      Processed {min(i+batch_size, len(interactions))}/{len(interactions)}")

async def main():
    builder = KBGraphBuilder()
    try:
        await builder.build_graph()
    finally:
        await builder.close()

if __name__ == "__main__":
    asyncio.run(main())
