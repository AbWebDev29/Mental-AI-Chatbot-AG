import os
import asyncio
from typing import List, Dict, Any

# Import the shared Motor DB instance (matches import style used in main.py)
from database import db

from crisis import (
    CRISIS_RESPONSE, FOLLOW_UP_FALLBACK, HELPLINES, IMMINENT_RESPONSE, OTHER_PERSON_FALLBACK,
    about_someone_else, assess, recently_in_crisis, safety_reply,
)
from gemini_client import generate, has_api_key
from languages import localize, script_problem
from mirra_prompt import CHAT_PROMPT, CRISIS_FOLLOW_UP_NOTE, POSSIBLE_RISK_NOTE, RISK_MARKER, SCRIPT_NOTE

# ---------------------------------------------------------------------------
# Shared system prompt – enforces mental-health UX formatting standards
# ---------------------------------------------------------------------------
SYSTEM_PROMPT_RULES = (
    "CRITICAL RESPONSE FORMATTING RULES:\n"
    "1. SHORT PARAGRAPHS: Every paragraph must be extremely concise, containing a MAXIMUM of 2 to 3 sentences.\n"
    "2. CLEAN SPACING: Separate every paragraph with a blank line. "
    "Your closing question MUST be separated from the preceding text by a double line break "
    "(i.e. a completely blank line before it) so it sits entirely on its own line.\n"
    "3. NO REPETITION: Do not echo the user's words back at them. "
    "Avoid cliché pairings like 'on one hand / on the other hand' or repeating 'mix of emotions'.\n"
    "4. STRICT QUESTION LIMIT: You may ask at most ONE question per response. "
    "It MUST be the very last line. No other questions may appear anywhere else in your reply.\n"
)


HISTORY_TURNS = 20
CONNECTION_REPLY = (
    "I'm having trouble connecting right now. Your message matters, so please try sending it again in a moment.\n\n"
    "If you are in danger or thinking about hurting yourself, call 14416 (Tele MANAS, 24/7) or 112 in India, "
    "or find a local line at findahelpline.com."
)
HELPLINE_NOTE = f"If things get heavier, please reach a person straight away:\n{HELPLINES}"


def fallback_reply(user_input: str, history: List[Dict[str, str]]) -> str:
    """Reply for when the model cannot answer."""
    ai_replies = [str(turn.get("ai") or "") for turn in history]
    in_crisis = recently_in_crisis(ai_replies)
    risk = assess(user_input, ai_replies[-1] if ai_replies else "", in_crisis)
    if risk == "imminent":
        return safety_reply(IMMINENT_RESPONSE, user_input, ai_replies[-1] if ai_replies else "")
    if risk == "possible" and about_someone_else(user_input):
        return localize(OTHER_PERSON_FALLBACK, user_input)
    if risk != "none":
        return safety_reply(CRISIS_RESPONSE, user_input)
    return localize(FOLLOW_UP_FALLBACK if in_crisis else CONNECTION_REPLY, user_input)


def generate_llama_response(user_input: str, history: List[Dict[str, str]]) -> str:
    """
    Reply to user_input. history is this chat's turns, oldest first, as {"user", "ai"}.
    Clear crisis messages get a fixed reply and never depend on the model.
    """
    ai_replies = [str(turn.get("ai") or "") for turn in history]
    in_crisis = recently_in_crisis(ai_replies)
    risk = assess(user_input, ai_replies[-1] if ai_replies else "", in_crisis)

    if risk == "imminent":
        return safety_reply(IMMINENT_RESPONSE, user_input, ai_replies[-1] if ai_replies else "")
    if risk == "explicit" and not in_crisis:
        return safety_reply(CRISIS_RESPONSE, user_input)

    if not has_api_key():
        print("⚠️ GOOGLE_API_KEY is missing from environment variables!")
        return fallback_reply(user_input, history)

    system_prompt = CHAT_PROMPT
    if in_crisis:
        system_prompt += CRISIS_FOLLOW_UP_NOTE
    elif risk == "possible":
        system_prompt += POSSIBLE_RISK_NOTE

    messages = []
    for turn in history[-HISTORY_TURNS:]:
        if turn.get("user") and turn.get("ai"):
            messages += [("user", turn["user"]), ("model", turn["ai"])]
    messages.append(("user", user_input))

    try:
        # Google advises keeping Gemini 3 models at temperature 1.0
        reply = generate(system_prompt, messages, temperature=1.0, max_output_tokens=2000,
                         thinking_level="low")
    except Exception as e:
        print(f"Gemini request error: {type(e).__name__} {getattr(e, 'code', '')}")
        return fallback_reply(user_input, history)

    earlier = [str(turn.get("user") or "") for turn in history[-HISTORY_TURNS:]]
    off, problem = script_problem(reply, user_input, earlier)
    if off and RISK_MARKER not in reply:
        try:
            retry = generate(system_prompt + SCRIPT_NOTE.format(problem=problem), messages, temperature=1.0,
                             max_output_tokens=2000, thinking_level="low", timeout_s=15)
            if RISK_MARKER in retry or script_problem(retry, user_input, earlier)[0] < off:
                reply = retry
        except Exception as e:
            print(f"Gemini retry error: {type(e).__name__} {getattr(e, 'code', '')}")

    if RISK_MARKER in reply:
        return safety_reply(CRISIS_RESPONSE, user_input)
    if risk == "explicit" and "14416" not in reply:
        reply += "\n\n" + localize(HELPLINE_NOTE, user_input)
    return reply


def generate_greeting(user_name: str, memory: Dict[str, Any]) -> str:
    """
    Generates a personalized welcoming message using Gemini based on historical mental health analytics.
    """
    if not has_api_key():
        return f"Hey {user_name}, welcome back! How are things tracking today?"

    system_prompt = (
        f"You are Mirra, a warm mental wellness companion. Write a short, friendly welcome back message for {user_name}.\n\n"
        f"RULES:\n"
        f"- Maximum 1-2 sentences\n"
        f"- Write in the language and script of their latest_message; use English if there is none\n"
        f"- Be warm and casual, like a friend saying hello\n"
        f"- Do NOT assume they are struggling or feeling overwhelmed unless their history clearly shows it\n"
        f"- Do NOT say things like 'I can sense you're struggling' or 'life has been overwhelming' unless their data shows severe distress\n"
        f"- If their latest message shows thoughts of suicide or self-harm, skip the cheer and gently ask how they are doing since then\n"
        f"- Never mention a diagnosis or clinical label\n"
        f"- If their history shows mostly positive emotions, reflect that positivity\n"
        f"- End with one simple open question like 'How are you feeling today?' or 'What's on your mind?'\n\n"
        f"User history summary:\n{memory}"
    )

    try:
        return generate(system_prompt, "Say hello to me.", temperature=0.7, max_output_tokens=800, timeout_s=15)
    except Exception as e:
        print(f"Greeting Generation Error: {e}")

    return f"Hey {user_name}, welcome back! How are things tracking today?"


# ---------------------------------------------------------------------------
# Dynamic database retrieval + dynamic prompt generation
# ---------------------------------------------------------------------------
async def fetch_latest_conversation_thread(user_id: str) -> List[Dict[str, Any]]:
    """
    Fetches the single most recent conversation thread for `user_id`.
    """
    collection = db.sessions

    # Step 1: get the absolute latest document for this user
    latest_cursor = collection.find({"user_id": user_id}).sort("timestamp", -1).limit(1)
    latest_list = await latest_cursor.to_list(length=1)
    if not latest_list:
        return []

    latest_doc = latest_list[0]
    session_id = latest_doc.get("session_id")

    # Step 2: fetch the full thread for that session_id in chronological order
    thread_cursor = collection.find({"user_id": user_id, "session_id": session_id}).sort("timestamp", 1)
    thread_docs = await thread_cursor.to_list(length=1000)
    return thread_docs


def format_thread_for_model(thread_docs: List[Dict[str, Any]]) -> str:
    """
    Formats a list of session documents into a clean, compact context string for the model.
    """
    lines = []
    for d in thread_docs:
        ts = d.get("timestamp")
        try:
            ts_str = ts.isoformat() if hasattr(ts, "isoformat") else str(ts)
        except Exception:
            ts_str = str(ts)

        user_msg = d.get("message", "")
        ai_msg = d.get("ai_reply", "")
        if user_msg:
            lines.append(f"[{ts_str}] User: {user_msg}")
        if ai_msg:
            lines.append(f"[{ts_str}] AI: {ai_msg}")

    return "\n".join(lines)


def build_dynamic_emotion_system_prompt(thread_context: str) -> str:
    """
    Returns a system prompt template that instructs the model to summarise
    and reflect the emotional tone and main theme of the latest thread.
    """
    prompt = (
        "You are an empathetic, concise mental-health companion.\n\n"
        + SYSTEM_PROMPT_RULES
        + (
            f"\n\nTASK:\n"
            "Given the conversation thread provided in the 'THREAD' block, do the following without\n"
            "inventing facts or referencing any application-specific keywords:\n"
            "1) Identify the user's absolute most recent message (the last User turn) and the primary theme or situation it expresses.\n"
            "2) Provide a one-line theme label (very short).\n"
            "3) Write a concise 2-3 sentence emotional summary that directly reflects that most recent message and its tone.\n"
            "4) End with exactly ONE short check-in question on its own line, separated from the body by a blank line.\n"
            "RESTRICTIONS: Do NOT hardcode or guess topics; use only what appears in the thread. Avoid introducing prior examples or branching logic.\n\n"
            f"THREAD:\n{thread_context}\n\n"
            "OUTPUT FORMAT (strict):\n"
            "Theme: <one-line label>\n\n"
            "Summary: <2-3 short sentences reflecting the user's most recent message>\n\n"
            "Question: <one short question on its own line>\n"
        )
    )
    return prompt


def summarize_latest_thread_sync(user_id: str) -> str:
    """
    Synchronous wrapper that fetches the latest thread and asks Gemini to
    summarize the user's most recent emotion/theme dynamically.
    """
    if not has_api_key():
        return "I don't have any recent messages to summarise right now. How are you feeling today?"

    try:
        thread_docs = asyncio.run(fetch_latest_conversation_thread(user_id))
    except Exception:
        thread_docs = []

    if not thread_docs:
        return "I don't have any recent messages to summarise right now. How are you feeling today?"

    context_text = format_thread_for_model(thread_docs)
    system_prompt = build_dynamic_emotion_system_prompt(context_text)

    try:
        return generate(system_prompt, "Please produce the Theme / Summary / Question as instructed.",
                        temperature=0.5, max_output_tokens=1200)
    except Exception as e:
        print(f"Gemini summary error: {e}")
        return "I'm summarizing our recent chats internally right now. Let's keep exploring how you feel today."