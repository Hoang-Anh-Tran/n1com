import os
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

load_dotenv()

MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
MONGODB_DB_NAME = os.getenv("MONGODB_DB_NAME", "healthmart_ai")

async def seed_staff():
    client = AsyncIOMotorClient(MONGODB_URI)
    db = client[MONGODB_DB_NAME]
    
    admin_data = {
        "staff_id": "STAFF-0001",
        "name": "ShopAI Admin",
        "email": "admin@shopai.com",
        "password": "admin123", # Simple for local testing
        "role": "staff"
    }
    
    # Check if exists
    existing = await db.staff.find_one({"email": admin_data["email"]})
    if existing:
        print(f"Admin {admin_data['email']} already exists.")
    else:
        await db.staff.insert_one(admin_data)
        print(f"Admin {admin_data['email']} created successfully!")
        print("Username: admin@shopai.com")
        print("Password: admin123")
    
    client.close()

if __name__ == "__main__":
    asyncio.run(seed_staff())
