"""Crisis checks that run before the model, and the fixed safety replies."""
import re

import languages
from safety_translations import TRANSLATIONS

# Checked 2026-12-29. KIRAN (1800-599-0019) was merged into Tele MANAS, so do not add it back.
HELPLINES = (
    "• Tele MANAS (India, free, 24/7): 14416\n"
    "• Emergency services (India): 112\n"
    "• iCALL (Mon to Sat, 8 am to 9 pm): 9152987821\n"
    "• Outside India: findahelpline.com"
)

CRISIS_RESPONSE = f"""I'm really glad you told me. It sounds like you're in a lot of pain, and I'm taking it seriously.

I'm an AI, so I can't keep you safe on my own, and you deserve a real person with you in this. Please contact one of these now:
{HELPLINES}

If there is someone you trust nearby, let them know you're not okay and ask them to stay with you. If there is anything close by you could hurt yourself with, please move away from it.

Are you safe right now?"""

IMMINENT_RESPONSE = f"""This sounds like an emergency, and your safety comes first.

Please call 112 now, or go to the nearest emergency department. If you have taken something or are injured, do this even if you feel okay.

If anyone is nearby, call out to them or phone them and say "I need you with me right now." Move away from anything you could use to hurt yourself.

{HELPLINES}

Can you call 112 or get to someone right now?"""

# Used when the model is down, so they must fit without knowing the details.
OTHER_PERSON_FALLBACK = f"""I'm having trouble connecting right now, but this can't wait.

If someone you know may be thinking about suicide, ask them directly, listen, and stay with them or make sure someone does. Move anything dangerous away. If they are in immediate danger, call 112.

You or they can also contact:
{HELPLINES}"""

FOLLOW_UP_FALLBACK = f"""I'm having trouble connecting right now, so I may be slow to answer. Please stay with someone you trust if you can.

If you don't feel safe at any point, contact one of these straight away:
{HELPLINES}"""

# English reply -> language -> translation with the English under it, so a translation mistake never hides the English
_TRANSLATED = {
    english: {lang: f"{texts[n]}\n\n{english}" for lang, texts in TRANSLATIONS.items()}
    for n, english in enumerate((CRISIS_RESPONSE, IMMINENT_RESPONSE))
}
SAFETY_REPLIES = tuple(_TRANSLATED) + tuple(text for texts in _TRANSLATED.values() for text in texts.values())


def safety_reply(english: str, message: str, last_reply: str = "") -> str:
    """CRISIS_RESPONSE or IMMINENT_RESPONSE in the user's language.

    A bare "no" or "nahi" says little about the language, so it keeps the one of the safety reply it answers."""
    lang = languages.detect(message)
    if not lang:
        lang = next((key for texts in _TRANSLATED.values() for key, text in texts.items() if text == last_reply), "")
    return _TRANSLATED[english].get(lang, english)


# Apostrophes are removed before matching, so "don't" and "don’t" both become "dont".
IMMINENT = re.compile(r"""
    \b(took|taken|swallowed)\s(all\s(of\s)?(my|the|these)|too\smany|a\s(lot|bunch)\sof|the\swhole|\d{2,})\s([\w]+\s){0,3}?(pills|tablets|meds|medicines?|sleeping)
  | \bi\s(just\s|have\s|ve\s)*overdosed
  | \b(kill\smyself|end\s(it\sall|my\slife)|commit\ssuicide)\s(tonight|right\snow|today)\b
  | \babout\sto\s(kill\smyself|end\smy\slife|jump\soff)
  | \bi(m|\sam)\snot\ssafe\b
  | \bi(m|\sam)?\s(just\s)?(cut|cutting)\smyself\s(right\snow|and\sit|badly)
  | \b(have|got)\sa\s(suicide\splan|plan\sto\s(kill\smyself|end\s(it|my\slife)|die))
""", re.X)

EXPLICIT = re.compile(r"""
    \b(kill|killing|hang|hanging)\smyself\b
  | \b(end|ending|take|taking)\smy\s(own\s)?life\b
  | \bend\sit\sall\b
  | \b(want|wanna|ready)\s(to\s)?die\b
  | \bwish\si\s(was|were)\s(dead|never\sborn)\b
  | \b(im|i\sam|feel|feeling|been)\s(so\s|really\s|very\s)?suicidal\b
  | \b(commit|attempt|think(ing)?\s(of|about))\ssuicide\b
  | \bsuicidal\sthoughts\b
  | \bno\sreason\sto\s(live|be\salive)\b
  | \bdont\swant\sto\s(live|be\salive|exist|wake\sup)\b
  | \b(everyone|they|family|world)\b.{0,20}\bbetter\soff\s(without\sme|if\si)
  | \bhurt(ing)?\smyself\son\spurpose\b
  | \b(want|urge|going|need)\s(to\s)?(hurt|harm|cut|cutting)\smyself\b
  | \b(cutting|harming)\smyself\b
  | \bself\s?harm(ing|ed)?\b
  | \bmar\s?ja(na|u|un)\s(chaht|chah)|\bmarna\s(chaht|chah|hai)
  | \bjeena\sn(ah)?i\s(chaht|chah|hai)|\bn(ah)?i\sjeena\b|\bjeene\ska\sman\sn(ah)?i
  | \b(khudkushi|khudkhushi|suicide\skar)
  | आत्महत्या|मरना\sचाहत|मर\sजाना\sचाहत|जीना\sनहीं\sचाहत
""", re.X)

# Could be risk or could be everyday speech. The model asks directly instead of assuming.
POSSIBLE = re.compile(r"""
    \bdont\swant\sto\s(do\sthis|be\shere)\sanymore\b
  | \b(cant|cannot)\s(go\son|do\sthis\sanymore|take\s(it|this)\sanymore)\b
  | \b(want\sto|if\si)\s(just\s)?(disappear|vanish)(ed)?\b
  | \b(nobody|no\sone)\s(would|will|d)?\s?(even\s)?(notice|miss\sme|care\sif\si)
  | \bnobody\scares\sif\si|\bno\sone\scares\sif\si
  | \bend\sit\b|\bgive\sup\son\s(life|everything)\b|\bwhats\sthe\spoint\sof\s(living|anything)\b
  | \b(hurt|hurting)\smyself\b|\bsuicid|\boverdos|\bpassed?\saway\sin\smy\ssleep\b
  | \b(wants|going)\sto\sdie\b
  | \bsab\s?(kuch\s)?khatam\skar
  | \bgoodbye\sforever\b|\bburden\sto\s(everyone|my|them)\b
""", re.X)

OTHER_PERSON = re.compile(r"""
    \b(friend|brother|sister|mom|mum|dad|mother|father|partner|boyfriend|girlfriend|husband|wife|cousin|roommate|he|she)\b((?!\bim?\b).){0,25}\b(wants\sto\sdie|(is|was)\ssuicidal|self\s?harm|suicide|cutting)
""", re.X)

# These contain a risk phrase but usually mean something else, so the model reads them.
NOT_LITERAL = re.compile(r"""
    \b(dont|do\snot|didnt|never|not)\s((?!im?\s)\w+\s){0,3}?(want\sto\s(die|kill|hurt|harm)|kill\smyself|suicidal|(hurt|harm|cut)\smyself)
  | \bdie\s(of\s)?(laughing|embarrassment|cringe)\b
""", re.X)

SAFETY_QUESTIONS = ("are you safe right now?", "get to someone right now?")
NOT_SAFE_ANSWERS = {
    "no", "nope", "nah", "not really", "no im not", "im not", "i dont know", "idk", "not sure",
    "i dont think so", "nahi", "nhi", "no i cant", "i cant",
}


def _normalise(text: str) -> str:
    text = re.sub(r"['’‘`\u200c\u200d]", "", languages.nfc(text).lower())
    # Indic and Arabic vowel signs are not \w, so keep those blocks whole but drop their punctuation
    text = re.sub(r"[^\w\s\u0600-\u06FF\u0900-\u0DFF]|[।॥،؟۔]", " ", text)
    return " ".join(languages.ABBREVIATIONS.get(word, word) for word in text.split())


def assess(message: str, last_reply: str = "", in_crisis: bool = False) -> str:
    """Return 'imminent', 'explicit', 'possible' or 'none'."""
    text = _normalise(message)
    asked = last_reply in SAFETY_REPLIES or last_reply.strip().lower().endswith(SAFETY_QUESTIONS)
    if asked and text in NOT_SAFE_ANSWERS | languages.NOT_SAFE_ANSWERS:
        return "imminent"
    if in_crisis and re.search(r"\bdo it (tonight|now|today)\b", text):
        return "imminent"
    literal = not (NOT_LITERAL.search(text) or about_someone_else(message))
    if literal and IMMINENT.search(text):
        return "imminent"
    if EXPLICIT.search(text) or languages.EXPLICIT.search(text) or IMMINENT.search(text):
        return "explicit" if literal else "possible"
    return "possible" if POSSIBLE.search(text) or languages.POSSIBLE.search(text) else "none"


def recently_in_crisis(ai_replies: list) -> bool:
    return any(reply in SAFETY_REPLIES for reply in ai_replies[-6:])


def about_someone_else(message: str) -> bool:
    text = _normalise(message)
    return bool(OTHER_PERSON.search(text) or languages.OTHER_PERSON.search(text))
