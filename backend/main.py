import os
import asyncio
import datetime
import difflib
from pathlib import Path
from dotenv import load_dotenv
from typing import Optional, List, Dict, Any, Union

from bson import ObjectId
from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr, Field, field_validator
from pymongo.errors import DuplicateKeyError, PyMongoError

# 1. Environment Configuration
env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=env_path, override=True)

# Internal module imports
from database import connect_to_mongo, save_session_data, db, get_session_context
from nlp_engine import get_clinical_markers, get_secondary_variation, get_opening_phrase, get_llama_clinical_analysis
from llm_service import generate_llama_response, generate_greeting
from security import (
    BCRYPT_MAX_BYTES, chat_day_limit, chat_minute_limit, create_token, current_user_id,
    failed_login_limit, greeting_limit, hash_password, is_hashed, jwt_secret, limit_auth_by_ip, verify_password,
)

# 2. Initialization
app = FastAPI(title="Clinical AI Assistant API")

# --- CORS MIDDLEWARE ---
# Comma-separated list in ALLOWED_ORIGINS replaces the default sites.
origins = [o.strip().rstrip("/") for o in os.getenv("ALLOWED_ORIGINS", "https://mirraai.vercel.app,https://mirraaiag.vercel.app").split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1)(:\d+)?",
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)

@app.on_event("startup")
async def startup_db_client():
    jwt_secret()  # stop here if it is missing or too short
    await connect_to_mongo()
    try:
        await db.users.create_index(
            "email", unique=True, partialFilterExpression={"email": {"$type": "string"}})
    except PyMongoError as e:
        print(f"⚠️ Could not create the unique email index: {type(e).__name__}")
    try:
        await db.sessions.create_index([("user_id", 1), ("timestamp", -1), ("_id", -1)])
        await db.sessions.create_index([("user_id", 1), ("session_id", 1), ("timestamp", 1)])
    except PyMongoError as e:
        print(f"⚠️ Could not create the session indexes: {type(e).__name__}")

# --- ROUTES ---

SUMMARY_FIELDS = {
    "timestamp": 1, "message": 1,
    "clinical_markers.emotion_tag": 1, "clinical_markers.emotion_cluster": 1,
}

class ChatTurn(BaseModel):
    message: str = Field(max_length=4000)
    ai_reply: str = Field(max_length=8000)

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    session_id: str = Field(default="default", min_length=1, max_length=100)
    anonymous: bool = False
    # Anonymous chats are never stored, so the browser sends the recent turns itself.
    recent: List[ChatTurn] = Field(default_factory=list, max_length=10)

@app.post("/chat")
async def chat_with_analysis(body: ChatRequest, user_id: str = Depends(current_user_id)):
    """
    Processes user message with 'Adaptive Intent Detection' and 'Loop Prevention'.
    """
    chat_minute_limit.hit(user_id)
    chat_day_limit.hit(user_id)
    message, session_id = body.message, body.session_id

    # 1. Fetch Chat History for this session only
    if body.anonymous:
        latest_thread = [turn.model_dump() for turn in body.recent]
    else:
        latest_thread = await get_session_context(user_id, session_id)

    # latest_thread is chronological (oldest -> newest). Build last_responses
    last_responses = []
    for doc in reversed(latest_thread):
        if len(last_responses) >= 2:
            break
        last_responses.append(str(doc.get("ai_reply", "")))

    last_ai_msg = last_responses[0] if last_responses else ""

    # Clean History for Context Layer (chronological order)
    clean_history = [
        {"user": doc.get("message", ""), "ai": doc.get("ai_reply", ""), "markers": doc.get("clinical_markers", {})}
        for doc in latest_thread
    ]

    # Create Context Layer from History
    context_from_history = "\n".join([f"User: {h['user']} AI: {h['ai']}" for h in clean_history])
    
    # 4. Get the reply and the clinical analysis at the same time
    ai_reply, clinical_analysis = await asyncio.gather(
        run_in_threadpool(generate_llama_response, message, context_from_history),
        run_in_threadpool(get_llama_clinical_analysis, message, clean_history),
        return_exceptions=True,
    )
    if isinstance(ai_reply, BaseException):
        print(f"Llama Error: {ai_reply}")
        ai_reply = "I'm here, but I'm having a little trouble thinking. Can we try that again?"

    if isinstance(clinical_analysis, BaseException):
        print(f"⚠️ Clinical Analysis Error: {clinical_analysis}")
        # Fallback: use safe defaults
        clinical_analysis = {
            "emotion_tag": "Overwhelmed",
            "emotion_cluster": "COMPLEX",
            "clinical_label": "Emotional Distress",
            "clinical_category": "MOOD",
            "intensity": 5,
            "trigger_source": "Unknown",
            "is_recurring": False,
            "functional_impact": 5,
            "reasoning": "Analysis unavailable"
        }

    # 6. Create basic markers for the database (UPDATED to include clinical analysis)
    markers = {
        "status": "Conversing",
        "model": "gemini-3.5-flash-lite"
    }

    # 6. ANTI-IDENTICAL & LOOP PREVENTION (Gentle)
    is_repeat = False
    hard_pivot_msg = ""
    
    # Check last 2 AI replies for semantic match
    for i, prev_reply in enumerate(last_responses):
        ratio = difflib.SequenceMatcher(None, ai_reply.lower(), prev_reply.lower()).ratio()
        
        if ai_reply.strip() == prev_reply.strip():
            print(f"🚨 EXACT MATCH DETECTED: Forcing Breathing Pivot")
            hard_pivot_msg = "I want to make sure I'm truly listening. Let's set the usual talk aside—how are you actually breathing right now? Is it shallow or deep?"
            is_repeat = True
            break
        elif ratio > 0.95:  # Only pivot if almost identical
            print(f"⚠️ SEMANTIC MATCH (>95%): Forcing Sleep Pivot")
            hard_pivot_msg = "I want to make sure I'm not just repeating myself while you're going through this. Let's look at one specific thing: How is your sleep holding up through all this stress?"
            is_repeat = True
            break
            
    if is_repeat:
        ai_reply = hard_pivot_msg
        markers["source"] = "absolute_repetition_guard"

    # 7. Save and Return
    if not body.anonymous:
        await save_session_data(user_id, message, ai_reply, clinical_analysis, session_id)
    return {"reply": ai_reply, "analysis": clinical_analysis, "markers": markers}

# --- AUTH ROUTES ---
class SignInRequest(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=128)

class SignUpRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    full_name: Optional[str] = Field(default=None, max_length=80)

    @field_validator("password")
    @classmethod
    def fits_bcrypt(cls, value: str) -> str:
        if len(value.encode()) > BCRYPT_MAX_BYTES:
            raise ValueError(f"Password must be at most {BCRYPT_MAX_BYTES} bytes")
        return value

@app.post("/auth/signup", dependencies=[Depends(limit_auth_by_ip)])
async def signup(auth: SignUpRequest):
    email = auth.email.lower()
    if await db.users.find_one({"email": {"$in": [auth.email, email]}}):
        raise HTTPException(status_code=409, detail="An account with this email already exists. Please sign in.")

    full_name = (auth.full_name or "").strip() or email.split("@")[0]
    try:
        new_user = await db.users.insert_one({
            "email": email,
            "auth_provider": "email",
            "password": await run_in_threadpool(hash_password, auth.password),
            "full_name": full_name,
            "created_at": datetime.datetime.utcnow()
        })
    except DuplicateKeyError:
        raise HTTPException(status_code=409, detail="An account with this email already exists. Please sign in.")
    user_id = str(new_user.inserted_id)
    return {"user_id": user_id, "full_name": full_name, "email": email,
            "token": create_token(user_id), "status": "success"}

@app.post("/auth/signin", dependencies=[Depends(limit_auth_by_ip)])
async def signin(auth: SignInRequest):
    typed = auth.email.strip()
    email = typed.lower()
    failed_login_limit.check(email)

    # Accounts made before emails were lowercased may be stored as typed.
    user = await db.users.find_one({"email": {"$in": [typed, email]}, "auth_provider": "email"})
    stored = user.get("password") if user else None
    if not await run_in_threadpool(verify_password, auth.password, stored):
        failed_login_limit.record(email)
        raise HTTPException(status_code=401, detail="Email or password is incorrect.")
    failed_login_limit.clear(email)

    if not is_hashed(stored):
        hashed = await run_in_threadpool(hash_password, auth.password)
        await db.users.update_one({"_id": user["_id"]}, {"$set": {"password": hashed}})

    user_id = str(user["_id"])
    return {
        "user_id": user_id,
        "full_name": user.get("full_name"),
        "email": user["email"],
        "token": create_token(user_id),
        "status": "success"
    }

@app.get("/history")
async def get_patient_history(user_id: str = Depends(current_user_id)):
    """
    Returns the latest 5 sessions for this user.
    """
    try:
        cursor = db.sessions.find(
            {"user_id": user_id},
            {"_id": 0, "session_id": 1, "timestamp": 1, "clinical_markers": 1},
        ).sort("timestamp", -1).limit(5)
        return await cursor.to_list(length=5)
    except Exception as e:
        print(f"❌ HISTORY ERROR: {str(e)}")
        raise HTTPException(status_code=500, detail="Database retrieval failed")
    
@app.delete("/auth/account")
async def delete_account(user_id: str = Depends(current_user_id)):
    try:
        # Chats first: if this fails halfway, the user can still sign in and retry
        await db.sessions.delete_many({"user_id": user_id})
        await db.users.delete_one({"_id": ObjectId(user_id)})
        return {"status": "deleted"}
    except PyMongoError as e:
        print(f"❌ DELETE ACCOUNT ERROR: {type(e).__name__}")
        raise HTTPException(status_code=500, detail="Could not delete the account. Please try again.")

# --- SESSION ROUTES ---

@app.get("/sessions")
async def get_user_sessions(user_id: str = Depends(current_user_id)):
    """
    Returns grouped conversations for the sidebar.
    Each session has a session_id, first message, and timestamp.
    """
    try:
        pipeline = [
            {"$match": {"user_id": user_id}},
            {"$sort": {"timestamp": -1}},
            {"$group": {
                "_id": "$session_id",
                "first_message": {"$last": "$message"},
                "last_time": {"$first": "$timestamp"},
                "message_count": {"$sum": 1}
            }},
            {"$sort": {"last_time": -1}},
            {"$limit": 20}
        ]
        sessions = await db.sessions.aggregate(pipeline).to_list(length=20)
        for s in sessions:
            s["session_id"] = str(s["_id"])
            del s["_id"]
            s["last_time"] = str(s["last_time"])
        return sessions
    except Exception as e:
        print(f"❌ SESSIONS ERROR: {str(e)}")
        raise HTTPException(status_code=500, detail="Something went wrong. Please try again.")

@app.get("/session/{session_id}")
async def get_session_messages(session_id: str, user_id: str = Depends(current_user_id)):
    """
    Returns all messages for a specific session.
    """
    try:
        cursor = db.sessions.find({"session_id": session_id, "user_id": user_id}).sort("timestamp", 1)
        messages = await cursor.to_list(length=100)
        for m in messages:
            m["_id"] = str(m["_id"])
            m["timestamp"] = str(m["timestamp"])
        return messages
    except Exception as e:
        print(f"❌ DATABASE ERROR: {type(e).__name__}")
        raise HTTPException(status_code=500, detail="Something went wrong. Please try again.")

@app.get("/memory")
async def get_user_memory(user_id: str = Depends(current_user_id)):
    """
    Returns a memory summary of the user's past conversations.
    Used to give the bot context about who the user is.
    """
    try:
        cursor = db.sessions.find({"user_id": user_id}, SUMMARY_FIELDS).sort([("timestamp", -1), ("_id", -1)]).limit(50)
        history = await cursor.to_list(length=50)

        emotions = [h.get("clinical_markers", {}).get("emotion_tag") for h in history if h.get("clinical_markers")]
        emotions = [e for e in emotions if e]

        topics = [h.get("message", "")[:60] for h in history[:5]]

        top_emotion = None
        if emotions:
            freq = {}
            for e in emotions:
                freq[e] = freq.get(e, 0) + 1
            top_emotion = max(freq, key=freq.get)

        # Strictly look at the single most recently updated conversation entry to determine latest mood state
        latest_emotion = None
        latest_state_is_positive = False
        latest_message = ""
        latest_topic = "things being heavy"
        
        if history:
            latest_doc = history[0]
            latest_message = latest_doc.get("message", "")
            markers = latest_doc.get("clinical_markers") or {}
            latest_emotion = markers.get("emotion_tag")
            latest_cluster = markers.get("emotion_cluster")
            
            # Identify the topic keyword dynamically
            msg_lower = latest_message.lower()
            if "homesick" in msg_lower:
                latest_topic = "homesickness"
            elif "sad" in msg_lower or "saad" in msg_lower:
                latest_topic = "feeling down"
            elif "stress" in msg_lower or "stressed" in msg_lower:
                latest_topic = "stress"
            elif "work" in msg_lower:
                latest_topic = "work stress"
            elif latest_emotion:
                latest_topic = latest_emotion.lower()
            
            positive_keywords = {"good", "happy", "fine", "great", "well", "joy", "excited", "cheerful", "relieved", "better"}
            negative_keywords = {"sad", "saad", "stressed", "bad", "anxious", "homesick", "depressed", "overwhelmed", "exhausted", "lonely", "tearful", "forlorn"}
            
            has_pos_kw = any(w in msg_lower for w in positive_keywords)
            has_neg_kw = any(w in msg_lower for w in negative_keywords)
            
            if (latest_cluster == "JOY" or has_pos_kw) and not has_neg_kw:
                latest_state_is_positive = True
                if not latest_emotion:
                    latest_emotion = "Joyful"
            else:
                latest_state_is_positive = False

        return {
            "total_sessions": len(history),
            "top_emotion": top_emotion,
            "recent_topics": topics,
            "last_session": str(history[0]["timestamp"]) if history else None,
            "latest_emotion": latest_emotion,
            "latest_state_is_positive": latest_state_is_positive,
            "latest_message": latest_message,
            "latest_topic": latest_topic
        }
    except Exception as e:
        print(f"❌ DATABASE ERROR: {type(e).__name__}")
        raise HTTPException(status_code=500, detail="Something went wrong. Please try again.")

@app.get("/greeting")
async def get_dynamic_greeting(name: str = Query(default="friend", max_length=80), user_id: str = Depends(current_user_id)):
    """
    Generates a dynamic, personalised welcome greeting by reading the user's
    real conversation history from MongoDB and passing it to Gemini.
    """
    greeting_limit.hit(user_id)
    try:
        # 1. Build the same memory summary used by /memory
        cursor = db.sessions.find({"user_id": user_id}, SUMMARY_FIELDS).sort([("timestamp", -1), ("_id", -1)]).limit(50)
        history = await cursor.to_list(length=50)

        emotions = [
            h.get("clinical_markers", {}).get("emotion_tag")
            for h in history if h.get("clinical_markers")
        ]
        emotions = [e for e in emotions if e]

        topics = [h.get("message", "")[:60] for h in history[:5]]

        top_emotion = None
        if emotions:
            freq = {}
            for e in emotions:
                freq[e] = freq.get(e, 0) + 1
            top_emotion = max(freq, key=freq.get)

        # Strictly look at the single most recently updated conversation entry to determine latest mood state
        latest_emotion = None
        latest_state_is_positive = False
        latest_message = ""
        latest_topic = "things being heavy"
        
        if history:
            latest_doc = history[0]
            latest_message = latest_doc.get("message", "")
            markers = latest_doc.get("clinical_markers") or {}
            latest_emotion = markers.get("emotion_tag")
            latest_cluster = markers.get("emotion_cluster")
            
            # Identify the topic keyword dynamically
            msg_lower = latest_message.lower()
            if "homesick" in msg_lower:
                latest_topic = "homesickness"
            elif "sad" in msg_lower or "saad" in msg_lower:
                latest_topic = "feeling down"
            elif "stress" in msg_lower or "stressed" in msg_lower:
                latest_topic = "stress"
            elif "work" in msg_lower:
                latest_topic = "work stress"
            elif latest_emotion:
                latest_topic = latest_emotion.lower()
            
            positive_keywords = {"good", "happy", "fine", "great", "well", "joy", "excited", "cheerful", "relieved", "better"}
            negative_keywords = {"sad", "saad", "stressed", "bad", "anxious", "homesick", "depressed", "overwhelmed", "exhausted", "lonely", "tearful", "forlorn"}
            
            has_pos_kw = any(w in msg_lower for w in positive_keywords)
            has_neg_kw = any(w in msg_lower for w in negative_keywords)
            
            if (latest_cluster == "JOY" or has_pos_kw) and not has_neg_kw:
                latest_state_is_positive = True
                if not latest_emotion:
                    latest_emotion = "Joyful"
            else:
                latest_state_is_positive = False

        memory = {
            "total_sessions": len(history),
            "top_emotion": top_emotion,
            "recent_topics": topics,
            "last_session": str(history[0]["timestamp"]) if history else None,
            "latest_emotion": latest_emotion,
            "latest_state_is_positive": latest_state_is_positive,
            "latest_message": latest_message,
            "latest_topic": latest_topic
        }

        # 2. First-time user → skip the model, return a lightweight static greeting
        if memory["total_sessions"] == 0:
            return {
                "greeting": (
                    f"Hello {name} 🌸 I'm your Mirra AI companion. "
                    "I'm here to listen, support, and guide you through anything you're feeling.\n\n"
                    "What's on your mind today?"
                )
            }

        # 3. Returning user → generate a dynamic greeting via Gemini
        greeting_text = await run_in_threadpool(generate_greeting, name, memory)
        return {"greeting": greeting_text}

    except Exception as e:
        print(f"❌ GREETING ERROR: {str(e)}")
        # Graceful fallback so the UI always has something to show
        return {
            "greeting": (
                f"Hey {name} 🌸 Welcome back.\n\n"
                "How are you feeling today?"
            )
        }

# --- SECURE GOOGLE AUTH ---
from google.auth.exceptions import GoogleAuthError, TransportError
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token

# Public value. It must match GOOGLE_CLIENT_ID in frontend/auth.js.
GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID") or "892809143728-qr7s9vs642l137cspepi4s709gu67qbh.apps.googleusercontent.com"

class GoogleAuthRequest(BaseModel):
    token: str = Field(min_length=1, max_length=8192)

def verify_google_token(token: str) -> dict:
    return id_token.verify_oauth2_token(token, google_requests.Request(), GOOGLE_CLIENT_ID, clock_skew_in_seconds=10)

@app.post("/auth/google", dependencies=[Depends(limit_auth_by_ip)])
async def google_auth(body: GoogleAuthRequest):
    try:
        idinfo = await run_in_threadpool(verify_google_token, body.token)
    except TransportError:
        raise HTTPException(status_code=503, detail="Could not reach Google. Please try again.")
    except (ValueError, GoogleAuthError) as e:
        print(f"⚠️ Google token rejected: {type(e).__name__}")
        raise HTTPException(status_code=401, detail="Google sign-in failed. Please try again.")

    email = (idinfo.get("email") or "").lower()
    if not email or not idinfo.get("email_verified"):
        raise HTTPException(status_code=400, detail="Your Google account needs a verified email address.")
    google_id = idinfo["sub"]  # stays the same even if the email changes
    name = idinfo.get("name") or email.split("@")[0]
    picture = idinfo.get("picture", "")

    user = await db.users.find_one({"google_id": google_id})
    if not user:
        user = await db.users.find_one({"email": {"$in": [idinfo["email"], email]}})
        if user and user.get("auth_provider") != "google":
            # Password accounts never proved they own the email, so they are not linked automatically
            raise HTTPException(
                status_code=409,
                detail="This email is registered with a password. Please sign in with email instead."
            )
        if user and user.get("google_id") and user["google_id"] != google_id:
            raise HTTPException(status_code=409, detail="This email belongs to a different Google account.")

    if user:
        await db.users.update_one(
            {"_id": user["_id"]},
            {"$set": {"full_name": name, "picture": picture, "google_id": google_id}}
        )
        user_id = str(user["_id"])
    else:
        try:
            created = await db.users.insert_one({
                "email": email,
                "full_name": name,
                "google_id": google_id,
                "picture": picture,
                "auth_provider": "google",
                "created_at": datetime.datetime.utcnow()
            })
        except DuplicateKeyError:
            raise HTTPException(status_code=409, detail="This account was just created. Please sign in again.")
        user_id = str(created.inserted_id)

    return {
        "user_id": user_id,
        "full_name": name,
        "email": email,
        "picture": picture,
        "token": create_token(user_id),
        "status": "success"
    }

@app.delete("/session/{session_id}")
async def delete_session(session_id: str, user_id: str = Depends(current_user_id)):
    try:
        result = await db.sessions.delete_many({"session_id": session_id, "user_id": user_id})
        return {"deleted": result.deleted_count, "session_id": session_id}
    except Exception as e:
        print(f"❌ DATABASE ERROR: {type(e).__name__}")
        raise HTTPException(status_code=500, detail="Something went wrong. Please try again.")
