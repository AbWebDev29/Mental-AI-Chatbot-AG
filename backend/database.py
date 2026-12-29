import os
import datetime
import certifi  # <--- Step 1: Import certifi
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

load_dotenv()

# Step 2: Get the path to the certificate bundle
ca = certifi.where()

# Step 3: Initialize the client with the tlsCAFile parameter
mongo_uri = os.getenv("MONGO_URI") or os.getenv("MONGODB_URL") or os.getenv("MONGODB_URI")

# We pass the 'ca' path here so Python trusts the MongoDB certificate
# A local mongod has no TLS, and passing tlsCAFile would switch TLS on
is_local = (mongo_uri or "").startswith(("mongodb://localhost", "mongodb://127.0.0.1"))
client = AsyncIOMotorClient(mongo_uri, **({} if is_local else {"tlsCAFile": ca}))
db = client.get_database("mental_health_db")

async def connect_to_mongo():
    try:
        # A ping verifies the "handshake" is successful
        await client.admin.command('ping')
        print("✅ Successfully connected to MongoDB Atlas with SSL Fix")
    except Exception as e:
        print(f"❌ Could not connect to MongoDB: {e}")

async def save_session_data(user_id: str, message: str, ai_reply: str, markers: dict, session_id: str = "default"):
    collection = db.sessions
    try:
        await collection.insert_one(
            {
                "user_id": user_id,
                "session_id": session_id,
                "timestamp": datetime.datetime.utcnow(),
                "message": message,
                "ai_reply": ai_reply,
                "clinical_markers": markers,
            }
        )
    except Exception as e:
        print(f"❌ MongoDB write failed: {type(e).__name__}")
        raise


async def get_session_context(user_id: str, session_id: str, max_messages: int = 50):
    """Return the newest messages of one session, oldest first."""
    docs = await (
        db.sessions.find(
            {"user_id": user_id, "session_id": session_id},
            {"_id": 0, "message": 1, "ai_reply": 1},
        )
        .sort([("timestamp", -1), ("_id", -1)])  # _id settles equal timestamps
        .limit(max_messages)
        .to_list(length=max_messages)
    )
    return docs[::-1]
