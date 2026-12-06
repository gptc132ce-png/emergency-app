"""AI situation classifier: TF-IDF (character n-grams) + Logistic Regression.
Character n-grams handle spelling mistakes, Tamil script and Tanglish.
Run `python classifier.py` to print accuracy for your report."""
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.model_selection import cross_val_score

DATA = [
    # ---------- hospital ----------
    ("my father has chest pain and cannot breathe", "hospital"),
    ("accident happened and he is bleeding a lot", "hospital"),
    ("someone fainted and is not responding", "hospital"),
    ("snake bite please help", "hospital"),
    ("high fever and vomiting since morning", "hospital"),
    ("my mother is unconscious", "hospital"),
    ("heart attack symptoms", "hospital"),
    ("pregnant woman in labour pain", "hospital"),
    ("child swallowed something and is choking", "hospital"),
    ("broken leg after falling from bike", "hospital"),
    ("severe burn injury", "hospital"),
    ("epilepsy fits seizure", "hospital"),
    ("appa ku nenju vali irukku", "hospital"),
    ("vibathu aaiduchu rathham varudhu", "hospital"),
    ("amma mayakkam pottu vizhunthutanga", "hospital"),
    ("paambu kadichuduchu", "hospital"),
    ("romba kaaichal vaanthi irukku", "hospital"),
    ("moochu vida mudiyala", "hospital"),
    ("நெஞ்சு வலி மூச்சு விட முடியவில்லை", "hospital"),
    ("விபத்து நடந்தது இரத்தம் வருகிறது", "hospital"),
    ("பாம்பு கடித்துவிட்டது", "hospital"),
    ("மயக்கம் போட்டு விழுந்துவிட்டார்", "hospital"),
    ("பிரசவ வலி வந்துவிட்டது", "hospital"),
    # ---------- police ----------
    ("someone stole my phone and bag", "police"),
    ("i am being followed by a stranger", "police"),
    ("robbery in our street", "police"),
    ("a man is threatening me with a knife", "police"),
    ("domestic violence in neighbour house", "police"),
    ("my vehicle was stolen from parking", "police"),
    ("harassment and eve teasing", "police"),
    ("fight and violence near the bus stand", "police"),
    ("i want to file a complaint", "police"),
    ("missing child please help", "police"),
    ("kidnap attempt", "police"),
    ("en phone thirudi poitanga", "police"),
    ("yaaro ennai follow pannitu irukanga", "police"),
    ("thiruttu nadanthuduchu", "police"),
    ("sandai nadakkudhu rowdy kaluthil kathi vachirukaan", "police"),
    ("bike kaanum thirudiduchu", "police"),
    ("என் செல்போன் திருடு போய்விட்டது", "police"),
    ("ஒருவர் என்னை பின் தொடர்கிறார்", "police"),
    ("திருட்டு நடந்தது புகார் கொடுக்க வேண்டும்", "police"),
    ("சண்டை நடக்கிறது ரௌடி மிரட்டுகிறான்", "police"),
    # ---------- fire ----------
    ("fire in my house", "fire"),
    ("building is burning and smoke everywhere", "fire"),
    ("gas cylinder leak and flames", "fire"),
    ("short circuit sparks and fire in shop", "fire"),
    ("forest fire spreading", "fire"),
    ("car caught fire on the road", "fire"),
    ("people trapped in a collapsed building", "fire"),
    ("flood water entering house need rescue", "fire"),
    ("cat stuck in a well need rescue", "fire"),
    ("veetla theeppidichiduchu", "fire"),
    ("gas cylinder leak aagudhu pugai varudhu", "fire"),
    ("kadaila thee pidichiruku", "fire"),
    ("vellam veetukulla vandhuduchu kaapathunga", "fire"),
    ("வீட்டில் தீ பிடித்துவிட்டது", "fire"),
    ("கேஸ் சிலிண்டர் கசிவு புகை வருகிறது", "fire"),
    ("கடையில் தீ விபத்து", "fire"),
    ("கிணற்றில் விழுந்துவிட்டார் மீட்க வேண்டும்", "fire"),
    # ---------- pharmacy ----------
    ("i need medicine urgently at night", "pharmacy"),
    ("where can i buy paracetamol", "pharmacy"),
    ("need insulin for my grandfather", "pharmacy"),
    ("out of bp tablets", "pharmacy"),
    ("need first aid kit and bandage", "pharmacy"),
    ("cough syrup and cold tablets", "pharmacy"),
    ("need an inhaler for asthma", "pharmacy"),
    ("medical shop open now", "pharmacy"),
    ("maathirai venum", "pharmacy"),
    ("night la medical shop enga irukku", "pharmacy"),
    ("sugar maathirai theenthuduchu vaanganum", "pharmacy"),
    ("thalai vali kaichal maruthu venum", "pharmacy"),
    ("மருந்து கடை எங்கே இருக்கிறது", "pharmacy"),
    ("மாத்திரை வாங்க வேண்டும்", "pharmacy"),
    ("இன்சுலின் தேவை", "pharmacy"),
    ("காய்ச்சல் மாத்திரை வேண்டும்", "pharmacy"),
]

_texts = [t for t, _ in DATA]
_labels = [l for _, l in DATA]

model = make_pipeline(
    TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), lowercase=True, sublinear_tf=True),
    LogisticRegression(max_iter=2000, C=10),
)
model.fit(_texts, _labels)

CRITICAL = [
    "unconscious", "not responding", "cannot breathe", "can't breathe", "chest pain", "heart attack",
    "bleeding a lot", "snake", "seizure", "fits", "choking", "labour", "knife", "trapped", "fire", "burn",
    "mayakkam", "nenju vali", "moochu", "paambu", "rathham", "thee",
    "மயக்கம்", "நெஞ்சு வலி", "மூச்சு", "பாம்பு", "இரத்தம்", "தீ ", "பிரசவ",
]

FIRST_AID = {
    "hospital": [
        "Call 108 (ambulance) or 112 now.",
        "Keep the patient calm, lying down, and do not give food or water.",
        "Heavy bleeding: press firmly with a clean cloth and do not remove it.",
        "Not breathing: start chest compressions (about 100-120 per minute) if you are trained.",
        "Snake bite: keep the limb still and below heart level; do not cut or suck the wound.",
    ],
    "police": [
        "Call 100 or 112. Move to a safe, well-lit public place.",
        "Do not confront the person. Note their appearance, vehicle number and direction.",
        "Share your live location with a trusted contact.",
    ],
    "fire": [
        "Call 101 or 112. Leave the building immediately; do not use lifts.",
        "Stay low under smoke and close doors behind you.",
        "Gas leak: do not switch on lights or any electrical device; open windows.",
        "Never go back inside for belongings.",
    ],
    "pharmacy": [
        "Show the old strip or prescription to the pharmacist if you have it.",
        "For severe symptoms do not self-medicate; go to a hospital instead.",
        "Check the expiry date and take only the stated dose.",
    ],
}


def classify(text: str) -> dict:
    text = (text or "").strip()
    if not text:
        return {"category": None, "confidence": 0.0, "severity": "unknown", "tips": [], "ranked": []}
    probs = model.predict_proba([text])[0]
    ranked = sorted(zip(model.classes_, probs), key=lambda x: -x[1])
    category, confidence = ranked[0]
    low = text.lower()
    severity = "critical" if any(k in low for k in CRITICAL) or category == "fire" else (
        "high" if category in ("hospital", "police") else "normal")
    return {
        "category": category,
        "confidence": round(float(confidence), 2),
        "severity": severity,
        "tips": FIRST_AID.get(category, []),
        "ranked": [{"category": c, "score": round(float(p), 2)} for c, p in ranked],
    }


def evaluate(folds: int = 5) -> dict:
    scores = cross_val_score(model, _texts, _labels, cv=folds)
    return {"samples": len(_texts), "folds": folds, "accuracy": round(float(scores.mean()) * 100, 1)}


if __name__ == "__main__":
    print(evaluate())
    for s in ["fire in my kitchen", "appa ku nenju vali", "en bike thirudi poitanga", "காய்ச்சல் மாத்திரை வேண்டும்"]:
        print(s, "->", classify(s)["category"])
