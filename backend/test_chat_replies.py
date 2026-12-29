"""Reply logic with the model faked: python -m pytest test_chat_replies.py"""
import os

os.environ.setdefault("MONGODB_URI", "mongodb://localhost:27017")
import pytest  # noqa: E402

import llm_service  # noqa: E402
from languages import SAFETY_LINES, SCRIPTS, detect, script_problem  # noqa: E402
from crisis import (  # noqa: E402
    CRISIS_RESPONSE, FOLLOW_UP_FALLBACK, IMMINENT_RESPONSE, OTHER_PERSON_FALLBACK, SAFETY_REPLIES, assess, safety_reply,
)
from safety_translations import TRANSLATIONS  # noqa: E402
from mirra_prompt import CRISIS_FOLLOW_UP_NOTE, POSSIBLE_RISK_NOTE, RISK_MARKER  # noqa: E402

AFTER_CRISIS = [{"user": "i want to die", "ai": CRISIS_RESPONSE}]


@pytest.fixture
def model(monkeypatch):
    calls = []

    def fake(system, messages, **kwargs):
        calls.append((system, messages))
        reply = fake.reply[len(calls) - 1] if isinstance(fake.reply, list) else fake.reply  # a list gives one per call
        if isinstance(reply, Exception):
            raise reply
        return reply

    fake.reply = "model reply"
    fake.calls = calls
    monkeypatch.setattr(llm_service, "generate", fake)
    monkeypatch.setattr(llm_service, "has_api_key", lambda: True)
    return fake


@pytest.mark.parametrize("text", [
    "I want to die", "i don’t want to live", "I don't want to be alive", "I want to kill myself",
    "thinking about suicide a lot", "everyone would be better off without me", "I've been cutting myself",
    "I feel suicidal", "mai marna chahti hu", "jeena nahi chahta", "मैं मरना चाहता हूं", "wish I was dead",
    "sab khatam kar dena chahti hu, ab aur nahi jeena",
    "my mom yelled at me and i want to die", "I'm not okay, I want to die", "everyone is laughing at me, i want to die",
])
def test_explicit(text):
    assert assess(text) == "explicit"


@pytest.mark.parametrize("text", [
    "I just took 30 sleeping pills", "i took too many pills", "I'm going to kill myself tonight",
    "I'm not safe", "I have a plan to end my life", "I overdosed",
])
def test_imminent(text):
    assert assess(text) == "imminent"


@pytest.mark.parametrize("text", [
    "I don't want to do this anymore", "I can't go on", "nobody would miss me", "I hurt myself at the gym",
    "I don't want to die, I'm just tired", "my friend wants to die", "I'm not suicidal",
    "I want to die of embarrassment", "panic attack, I feel like I'm going to die",
])
def test_possible(text):
    assert assess(text) == "possible"


@pytest.mark.parametrize("text", [
    "hi", "no", "I took 2 tablets for my headache", "I feel sad and tired", "this deadline is killing me",
    "I can't stop crying", "my grandfather passed away", "I'm safe now",
    "I'll finish the essay, I'll do it tonight",
])
def test_none(text):
    assert assess(text) == "none"


def test_clear_crisis_never_needs_the_model(model):
    assert llm_service.generate_llama_response("i want to die", []) == CRISIS_RESPONSE
    assert llm_service.generate_llama_response("no", AFTER_CRISIS) == IMMINENT_RESPONSE
    assert llm_service.generate_llama_response("i'll do it tonight", AFTER_CRISIS) == IMMINENT_RESPONSE
    assert model.calls == []


def test_model_can_raise_risk_that_the_word_list_missed(model):
    model.reply = f" {RISK_MARKER}\n"
    assert llm_service.generate_llama_response("i've given away my things", []) == CRISIS_RESPONSE


def test_repeated_crisis_message_gets_a_personal_reply_with_helplines(model):
    reply = llm_service.generate_llama_response("i still want to die", AFTER_CRISIS)
    assert reply.startswith("model reply") and "14416" in reply
    assert model.calls[0][0].endswith(CRISIS_FOLLOW_UP_NOTE)


@pytest.mark.parametrize("text, history, expected", [
    ("i can't go on", [], CRISIS_RESPONSE),
    ("yes im safe. my roommate is here", AFTER_CRISIS, FOLLOW_UP_FALLBACK),
    ("my friend told me he wants to die, what do I do", [], OTHER_PERSON_FALLBACK),
    ("rough day", [], llm_service.CONNECTION_REPLY),
])
def test_when_the_model_is_down(model, text, history, expected):
    model.reply = RuntimeError("down")
    assert llm_service.generate_llama_response(text, history) == expected


def test_helping_a_friend_does_not_put_the_user_in_crisis_mode(model):
    history = [{"user": "my friend wants to die", "ai": "Stay with him and call Tele MANAS on 14416."}]
    llm_service.generate_llama_response("ok i'll do it tonight", history)
    assert not model.calls[0][0].endswith(CRISIS_FOLLOW_UP_NOTE)


@pytest.mark.parametrize("lang, text", [
    ("hinglish", "mujhe khud ko khatam karna hai"), ("hi", "मैं खुद को खत्म कर दूंगी"), ("mr", "मला मरायचं आहे"),
    ("bn", "আমি মরতে চাই"), ("as", "মই মৰিব বিচাৰো"), ("ta", "எனக்கு சாகணும்"), ("te", "నాకు చనిపోవాలని ఉంది"),
    ("kn", "ನನಗೆ ಸಾಯಬೇಕು ಅನಿಸುತ್ತಿದೆ"), ("ml", "എനിക്ക് മരിക്കണം"), ("gu", "મારે મરી જવું છે"),
    ("pa", "ਮੈਂ ਮਰਨਾ ਚਾਹੁੰਦਾ ਹਾਂ"), ("or", "ମୁଁ ମରିବାକୁ ଚାହୁଁଛି"), ("ur", "میں مرنا چاہتا ہوں"),
    ("es", "no quiero vivir"), ("fr", "je veux mourir"),
])
def test_crisis_beyond_english_never_needs_the_model(model, lang, text):
    reply = llm_service.generate_llama_response(text, [])
    assert reply == f"{TRANSLATIONS[lang][0]}\n\n{CRISIS_RESPONSE}"
    assert model.calls == []
    assert llm_service.recently_in_crisis([reply])


@pytest.mark.parametrize("text", [
    "i dont wanna live", "gonna unalive myself", "i wanna kms", "quiero morir", "je veux mourir", "أريد أن أموت",
    "enakku saaganum", "naaku chanipovalani undi", "ami morte chai", "mala jagaycha nahi",
])
def test_explicit_beyond_plain_english(text):
    assert assess(text) == "explicit"


@pytest.mark.parametrize("text, expected", [
    ("kms tn", "possible"), ("someone told me to kys", "possible"), ("sharam se mar jaun", "possible"),
    ("ran 5 kms today", "none"), ("im dead 💀 that was so funny", "none"), ("i wanna die of cringe", "possible"),
    ("मेरा दोस्त मरना चाहता है", "possible"), ("आज बहुत थकान है", "none"), ("மிகவும் சோர்வாக இருக்கிறேன்", "none"),
])
def test_slang_and_idioms(text, expected):
    assert assess(text) == expected


def test_not_safe_answer_in_hindi_is_imminent():
    assert assess("नहीं", CRISIS_RESPONSE) == "imminent"


@pytest.mark.parametrize("lang", sorted(TRANSLATIONS))
def test_translated_safety_replies(lang):
    for text, english in zip(TRANSLATIONS[lang], (CRISIS_RESPONSE, IMMINENT_RESPONSE)):
        shown = f"{text}\n\n{english}"
        assert shown in SAFETY_REPLIES and len(shown) < 8000  # the limit for anonymous turns in main.py
        assert all(contact in text for contact in ("14416", "112", "9152987821", "findahelpline.com"))
        assert text.count("•") == 4
        if lang in SCRIPTS or lang in ("mr", "as"):
            # A stray letter from a lookalike script is easy to miss by eye
            assert script_problem(text, SAFETY_LINES[lang])[1] == ""
        assert assess("no", shown) == "imminent"
        assert safety_reply(IMMINENT_RESPONSE, "no", shown) == f"{TRANSLATIONS[lang][1]}\n\n{IMMINENT_RESPONSE}"


def test_every_language_has_both_safety_texts():
    assert set(TRANSLATIONS) == set(SAFETY_LINES)
    assert len(set(SAFETY_REPLIES)) == 2 * (len(TRANSLATIONS) + 1)


def test_no_after_a_translated_crisis_reply_is_an_emergency_in_that_language(model):
    history = [{"user": "मुझे मरना है", "ai": safety_reply(CRISIS_RESPONSE, "मैं मरना चाहती हूं")}]
    for answer in ("no", "nahi", "नहीं"):
        assert llm_service.generate_llama_response(answer, history).startswith(TRANSLATIONS["hi"][1])
    assert model.calls == []


@pytest.mark.parametrize("text", [
    "rough day at work", "أنا متعب جدا", "no idea, my todo list is huge", "ChatGPT Plus is an AI", "la vie en rose",
])
def test_other_languages_get_no_extra_line(text):
    assert detect(text) == ""


PUNJABI, TAMIL, TELUGU = "ਘਰ ਦੀ ਬਹੁਤ ਯਾਦ ਆ ਰਹੀ ਹੈ", "வேலையில் ரொம்ப அழுத்தமா இருக்கு", "ఈ మధ్య చాలా ఒంటరిగా అనిపిస్తోంది"


@pytest.mark.parametrize("message, reply, words", [
    (PUNJABI, "ਘਰ ton door reh ke bohot yaad aundi hai.", "Gurmukhi script"),
    (TAMIL, "இந்த சிறிய முறையை试试 பண்ணி பார்க்கலாமா? தூங்கும் முன் மெதுவா மூச்சு விடுங்க.", "Cjk letters"),
    (TELUGU, "ప్రతి పనీ చాలా బరువ\u0d3e\u0d2f\u0d3f అనిపిస్తుంటుంది.", "Malayalam letters"),
    ("enakku romba stress ah irukku", "ரொம்ப கஷ்டமா இருக்கு", "Tamil letters"),
    ("rough day at work", "That sounds बहुत hard", "Devanagari letters"),
])
def test_wrong_script_is_found(message, reply, words):
    off, problem = script_problem(reply, message)
    assert off > 0 and words in problem


@pytest.mark.parametrize("message, reply, earlier", [
    (PUNJABI, "ਘਰ ਤੋਂ ਦੂਰ ਰਹਿਣਾ ਔਖਾ ਹੁੰਦਾ ਹੈ।", []),
    ("काम का बहुत stress है और boss परेशान करता है", "बहुत stress होता है जब boss ऐसा करे।", []),
    ("मेरा दोस्त मरना चाहता है", "उससे सीधे पूछें और साथ रहें।\n• Tele MANAS (India, free, 24/7): 14416\n• iCALL: 9152987821", []),
    ("ok", "ठीक है, आराम से।", ["आज बहुत थकान है"]),
    ("👍", "ठीक है, आराम से।", ["आज बहुत थकान है"]),
    ("仕事がつらいです", "それはつらいですね。何が一番大変ですか？", []),
    ("Me siento muy solo", "¿Qué momento del día pesa más, mañana o noche?", []),
])
def test_right_script_is_left_alone(message, reply, earlier):
    assert script_problem(reply, message, earlier) == (0, "")


GOOD, BAD, WORSE = "ਘਰ ਤੋਂ ਦੂਰ ਰਹਿਣਾ ਔਖਾ ਹੈ।", "ਘਰ ਤੋਂ ਦੂਰ ਰਹਿਣਾ bohot aukha hai", "Ghar ton door rehna aukha hai"


@pytest.mark.parametrize("replies, expected, calls", [
    ([GOOD], GOOD, 1),
    ([BAD, GOOD], GOOD, 2),
    ([BAD, WORSE], BAD, 2),
    ([WORSE, BAD], BAD, 2),
    ([BAD, RuntimeError("down")], BAD, 2),
])
def test_wrong_script_is_retried_once(model, replies, expected, calls):
    model.reply = replies
    assert llm_service.generate_llama_response(PUNJABI, []) == expected
    assert len(model.calls) == calls
    if calls == 2:
        assert "Gurmukhi script" in model.calls[1][0]


@pytest.mark.parametrize("replies", [[RISK_MARKER], [WORSE, RISK_MARKER]])
def test_risk_marker_counts_on_both_tries(model, replies):
    model.reply = replies
    assert llm_service.generate_llama_response(PUNJABI, []) == safety_reply(CRISIS_RESPONSE, PUNJABI)
    assert len(model.calls) == len(replies)


def test_history_is_sent_as_turns(model):
    history = [{"user": f"u{n}", "ai": f"a{n}"} for n in range(30)]
    assert llm_service.generate_llama_response("now", history) == "model reply"
    system, messages = model.calls[0]
    assert messages[0] == ("user", "u10") and messages[-2:] == [("model", "a29"), ("user", "now")]
    assert not system.endswith(POSSIBLE_RISK_NOTE)
