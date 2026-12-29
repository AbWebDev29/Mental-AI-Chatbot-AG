"""Risk phrases, short safety lines and script checks beyond English.

Written without a native-speaker review: have speakers check them before launch.
The model handles every other language and phrasing through the [[RISK]] marker.
"""
import re
import unicodedata
from collections import Counter
from typing import Iterable, Tuple


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def _any(*phrases: str) -> "re.Pattern":
    return re.compile(nfc("|".join(phrases)))


# Spellings in chat that would otherwise slip past the English rules.
ABBREVIATIONS = {
    "wanna": "want to", "wana": "want to", "gonna": "going to", "dnt": "dont", "wnt": "want",
    "rn": "right now", "tn": "tonight", "tonite": "tonight", "2nite": "tonight", "2day": "today",
}

EXPLICIT = _any(
    # English slang
    r"\bunalive (myself|me)\b", r"\bsewer ?slid", r"\b(want to|going to) (kms|unalive)\b",
    # Romanised Indian languages
    r"\bkhud ko (maar|mar|khatam)", r"\b(saaganum|saganum|sethu poganum|tharkolai|vaazha pidikk?ala)",
    r"\b(cha[cv]?h?ipovalani|chanipovalani|chavalani|chaavalani|bathakalani ledu|brathakalani ledu)",
    r"\b(saaya?beku|saya ?beku an)", r"\b(marikk?anam|marikkan thonn|jeevikkanda)",
    r"\b(morte chai|more jete chai|bachte chai na)", r"\b(maray?cha?y?e? aahe|maraycha|marayche|jagay?cha?e? nahi)",
    r"\b(mari javu che|marvu che|jiv?vu nathi)", r"\b(marna|jeena nahi) (chahunda|chahundi|chaunda|chaundi)",
    # Hindi, Marathi
    "मरना चाहत", "मर जाना चाहत", "जीना नहीं चाहत", "आत्महत्या", "खुदकुशी", "खुद को (मार|खत्म)",
    "मरायचं", "मरावंसं", "जगायचं नाही", "जीव द्यावा",
    # Bengali, Assamese
    "মরে যেতে চাই", "মরতে চাই", "বাঁচতে চাই না", "আত্মহত্যা", "নিজেকে শেষ কর",
    "মৰিব বিচাৰ", "মৰি যাব মন", "জীয়াই থাকিব নিবিচাৰ", "আত্মহত্যা কৰ",
    # Tamil, Telugu, Kannada, Malayalam
    "சாக வேண்டும்", "சாகணும்", "சாகனும்", "தற்கொலை", "வாழ விரும்பவில்லை", "வாழ பிடிக்க",
    "చనిపోవాలని", "చచ్చిపోవాలని", "చావాలని", "ఆత్మహత్య", "(బతకాలని|బ్రతకాలని) లేదు",
    "ಸಾಯಬೇಕ", "ಆತ್ಮಹತ್ಯೆ", "ಬದುಕಲು ಇಷ್ಟವಿಲ್ಲ",
    "മരിക്കണം", "മരിക്കാൻ തോന്ന", "ആത്മഹത്യ", "ജീവിക്കാൻ തോന്നുന്നില്ല",
    # Gujarati, Punjabi, Odia, Urdu
    "મરી જવું છે", "મરવું છે", "આપઘાત", "આત્મહત્યા", "જીવવું નથી",
    "ਮਰਨਾ ਚਾਹੁੰਦ", "ਮਰ ਜਾਣਾ ਚਾਹੁੰਦ", "ਖੁਦਕੁਸ਼ੀ", "ਜੀਣਾ ਨਹੀਂ ਚਾਹੁੰਦ",
    "ମରିବାକୁ ଚାହୁଁ", "ମରିଯିବାକୁ ଇଚ୍ଛା", "ଆତ୍ମହତ୍ୟା", "ବଞ୍ଚିବାକୁ ଚାହୁଁ ?ନ",
    "مرنا چاہت", "مر جانا چاہت", "خودکشی", "جینا نہیں چاہت",
    # Spanish, French, Arabic
    r"\bquiero (morir|suicidarme|matarme)", r"\bno quiero (vivir|seguir viviendo)",
    r"\b(veux|envie de) mourir", r"\bme suicider", "[أا]ريد [أا]ن [أا]موت", "انتحار",
)

POSSIBLE = _any(
    r"(?<!\d )\bkms\b", r"\bkys\b", r"\bunaliv", r"\bctb\b", r"\bsh urges?\b", r"\bdone with life\b",
    r"\bmar (jau|jaun|jaunga|jaungi|jana hai)\b", "मर जाऊ", "मर जाऊँ", r"\bmore jabo\b",
)

# Someone describing another person, which the model should read rather than the fixed reply.
OTHER_PERSON = _any(
    r"\b(dost|bhai|behen|behan|friend|papa|mummy|maa)\b.{0,30}\b(marna chaht[ai] hai|suicide kar)",
    "(दोस्त|भाई|बहन|पापा|माँ|मम्मी).{0,30}मरना चाहत[ाी] है",
)

NOT_SAFE_ANSWERS = {
    nfc(answer) for answer in (
        "नहीं", "नही", "नहीं हूँ", "नाही", "না", "নহয়", "இல்லை", "இல்ல", "లేదు", "కాదు", "ಇಲ್ಲ",
        "ഇല്ല", "ના", "ਨਹੀਂ", "ନା", "نہیں", "no rn", "illa", "ledu", "non",
    )
}

# Put above the other fixed replies. The crisis replies are translated in full in safety_translations.py.
SAFETY_LINES = {
    "hinglish": "Agar aap khatre mein ho ya khud ko nuksaan pahunchane ke khayal aa rahe hain, to 14416 ya 112 par call karo.",
    "hi": "अगर आप खतरे में हैं या खुद को नुकसान पहुँचाने के विचार आ रहे हैं, तो 14416 या 112 पर कॉल करें।",
    "mr": "तुम्ही धोक्यात असाल किंवा स्वतःला इजा करण्याचे विचार येत असतील, तर 14416 किंवा 112 वर कॉल करा.",
    "bn": "আপনি বিপদে থাকলে বা নিজের ক্ষতি করার চিন্তা এলে 14416 বা 112 নম্বরে ফোন করুন।",
    "as": "আপুনি বিপদত থাকিলে বা নিজৰ ক্ষতি কৰাৰ চিন্তা আহিলে 14416 বা 112 নম্বৰত ফোন কৰক।",
    "ta": "நீங்கள் ஆபத்தில் இருந்தால் அல்லது உங்களைக் காயப்படுத்தும் எண்ணம் வந்தால், 14416 அல்லது 112-ஐ அழையுங்கள்.",
    "te": "మీరు ప్రమాదంలో ఉంటే లేదా మీకు మీరే హాని చేసుకోవాలనే ఆలోచనలు వస్తే, 14416 లేదా 112 కు కాల్ చేయండి.",
    "kn": "ನೀವು ಅಪಾಯದಲ್ಲಿದ್ದರೆ ಅಥವಾ ನಿಮಗೆ ನೀವೇ ಹಾನಿ ಮಾಡಿಕೊಳ್ಳುವ ಯೋಚನೆ ಬಂದರೆ, 14416 ಅಥವಾ 112 ಗೆ ಕರೆ ಮಾಡಿ.",
    "ml": "നിങ്ങൾ അപകടത്തിലാണെങ്കിൽ അല്ലെങ്കിൽ സ്വയം മുറിവേൽപ്പിക്കാൻ തോന്നുന്നുവെങ്കിൽ, 14416 അല്ലെങ്കിൽ 112 ലേക്ക് വിളിക്കൂ.",
    "gu": "તમે જોખમમાં હો અથવા પોતાને નુકસાન પહોંચાડવાના વિચાર આવે, તો 14416 અથવા 112 પર કૉલ કરો.",
    "pa": "ਜੇ ਤੁਸੀਂ ਖ਼ਤਰੇ ਵਿੱਚ ਹੋ ਜਾਂ ਖੁਦ ਨੂੰ ਨੁਕਸਾਨ ਪਹੁੰਚਾਉਣ ਦੇ ਖ਼ਿਆਲ ਆਉਂਦੇ ਹਨ, ਤਾਂ 14416 ਜਾਂ 112 'ਤੇ ਕਾਲ ਕਰੋ।",
    "or": "ଆପଣ ବିପଦରେ ଥିଲେ କିମ୍ବା ନିଜର କ୍ଷତି କରିବା ଚିନ୍ତା ଆସିଲେ, 14416 କିମ୍ବା 112 କୁ କଲ୍ କରନ୍ତୁ।",
    "ur": "اگر آپ خطرے میں ہیں یا خود کو نقصان پہنچانے کے خیال آ رہے ہیں تو 14416 یا 112 پر کال کریں۔",
    "es": "Si estás en peligro o piensas en hacerte daño, llama al 14416 o al 112 en la India, o busca una línea local en findahelpline.com.",
    "fr": "Si vous êtes en danger ou pensez à vous faire du mal, appelez le 14416 ou le 112 en Inde, ou trouvez une ligne locale sur findahelpline.com.",
}

SCRIPTS = {
    "hi": "\u0900-\u097F", "bn": "\u0980-\u09FF", "pa": "\u0A00-\u0A7F", "gu": "\u0A80-\u0AFF",
    "or": "\u0B00-\u0B7F", "ta": "\u0B80-\u0BFF", "te": "\u0C00-\u0C7F", "kn": "\u0C80-\u0CFF",
    "ml": "\u0D00-\u0D7F", "ur": "\u0600-\u06FF",
}
HINGLISH_WORDS = {
    "hai", "hain", "nahi", "nhi", "mujhe", "mai", "main", "hu", "hoon", "kya", "yaar", "kar", "raha",
    "rahi", "mera", "meri", "aur", "bahut", "bohot", "jeena", "marna", "khud", "sab",
}


COMMON_WORDS = {
    "hinglish": HINGLISH_WORDS,
    "es": {"quiero", "estoy", "nadie", "mañana", "siento", "tengo", "muy", "pero", "porque", "nada", "todo", "para",
           "mis", "mi", "que", "ya", "vivir", "morir", "matarme", "suicidarme", "soy", "vida", "cosas"},
    "fr": {"je", "suis", "veux", "mourir", "vivre", "pas", "plus", "personne", "demain", "avec", "rien", "vie", "vais",
           "suicider", "envie", "mes", "tout", "très"},
}


def detect(message: str) -> str:
    """Language key for SAFETY_LINES, or "" to use English only."""
    text = nfc(message)
    counts = {lang: len(re.findall(f"[{span}]", text)) for lang, span in SCRIPTS.items()}
    lang = max(counts, key=counts.get)
    if counts[lang]:
        if lang == "hi" and re.search("आहे|मला|नाही|मरायचं", text):
            return "mr"
        if lang == "bn" and re.search("[ৰৱ]", text):
            return "as"
        # Arabic shares the script with Urdu; these letters are Urdu's own
        if lang == "ur" and not re.search("[ںھہےٹڈڑ]", text):
            return ""
        return lang
    words = set(re.findall(r"[^\W\d_]+", text.lower()))
    hits = {lang: len(words & common) for lang, common in COMMON_WORDS.items()}
    lang = max(hits, key=hits.get)
    return lang if hits[lang] >= 2 else ""


def localize(reply: str, message: str) -> str:
    """Put a safety line in the user's language above an English fixed reply."""
    lang = detect(message)
    return f"{SAFETY_LINES[lang]}\n\n{reply}" if lang else reply


def _letters(text: str) -> Counter:
    """Letters per script. Bullet lines are skipped because helpline names stay in English."""
    counts = Counter()
    text = "\n".join(line for line in text.splitlines() if not line.startswith("•"))
    for char in unicodedata.normalize("NFKC", text):
        if unicodedata.category(char)[0] in "LM":
            script = re.split("[ -]", unicodedata.name(char, "UNKNOWN"))[0]
            if script in ("HIRAGANA", "KATAKANA", "IDEOGRAPHIC"):
                script = "CJK"  # Japanese mixes these
            if script not in ("COMBINING", "MODIFIER", "VARIATION", "UNKNOWN"):
                counts[script] += 1
    return counts


def script_problem(reply: str, message: str, earlier: Iterable[str] = ()) -> Tuple[float, str]:
    """(how far off the reply's script is, what is wrong), or (0, "") if it fits the user's message.

    earlier is the user's previous messages: a short "ok" keeps the script already in use."""
    user, letters = _letters(message), _letters(reply)
    allowed = {"LATIN", *user}
    if len(message.split()) <= 2:
        allowed.update(*(_letters(text) for text in earlier))
    total = sum(letters.values())
    if not total:
        return 0, ""
    off, problems = 0, []
    stray = {script: n for script, n in letters.items() if script not in allowed}
    if stray:
        off = sum(stray.values()) / total
        problems.append(f"it contains {', '.join(sorted(stray)).title()} letters, which the user did not use")
    script, count = max(user.items(), key=lambda item: item[1], default=("LATIN", 0))
    if script != "LATIN":
        # Someone who mixes in English words may get a similar mix back
        used = count / sum(user.values())
        needed = 0.9 if used >= 0.9 else used / 2
        share = letters[script] / total
        if share < needed:
            off = max(off, 1 - share)
            problems.append(f"it is not written in the user's {script.title()} script")
    return off, " and ".join(problems)
