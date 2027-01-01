"""from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
from rapidfuzz import process, fuzz
import json
from pathlib import Path

# 1. FastAPI ऐप इनिशियलाइज़ करें
app = FastAPI(title="Academic Helpdesk Chatbot API")

# CORS सेटअप
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 2. फ़ाइलों के पाथ सेट करें
BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "data/test.json"
HTML_FILE = BASE_DIR / "templates/index1.html"

def load_data():
    if not DATA_FILE.exists():
        raise FileNotFoundError(f"❌ {DATA_FILE} फ़ाइल नहीं मिली!")
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

# 3. डेटा मॉडल्स (Pydantic)
class ChatRequest(BaseModel):
    message: str

class ContactSearchRequest(BaseModel):
    institution_name: str
    state: str
    type: str
    aishe_code: str

# --- Routes & Endpoints ---

# होमपेज पर सीधे index.html दिखाएँ
@app.get("/")
def serve_frontend():
    if not HTML_FILE.exists():
        return {"error": "index.html फ़ाइल फ़ोल्डर में नहीं मिली!"}
    return FileResponse(HTML_FILE)

# चैटबॉट सवालों का जवाब (Fuzzy Matching)
@app.post("/api/chat")
def chat_endpoint(request: ChatRequest):
    data = load_data()
    faqs = data.get("faqs", [])
    user_query = request.message.lower().strip()

    best_match = None
    highest_score = 0

    for faq in faqs:
        searchable_texts = faq.get("keywords", []) + [faq.get("question", "")]
        match = process.extractOne(user_query, searchable_texts, scorer=fuzz.partial_ratio)

        if match and match[1] > highest_score:
            highest_score = match[1]
            best_match = faq

    if best_match and highest_score >= 70:
        return {
            "faq_id": best_match["id"],
            "question": best_match["question"],
            "reply": best_match["response_template"],
            "confidence": highest_score
        }

    return {
        "reply": "माफ़ करें, मुझे इससे जुड़ी जानकारी नहीं मिली। कृपया अपना सवाल स्पष्ट करें।",
        "confidence": highest_score
    }

# संस्थान (Institution) के आधार पर Contact खोजें
@app.post("/api/find-contact")
def find_contact_endpoint(details: ContactSearchRequest):
    data = load_data()
    contacts = data.get("contacts", [])

    for contact in contacts:
        if (
            contact["institution_name"].strip().lower() == details.institution_name.strip().lower()
            and contact["state"].strip().lower() == details.state.strip().lower()
            and contact["type"].strip().lower() == details.type.strip().lower()
            and contact["aishe_code"].strip().lower() == details.aishe_code.strip().lower()
        ):
            return {"status": "success", "contact": contact}

    raise HTTPException(status_code=404, detail="इस जानकारी से जुड़ा कोई संपर्क (Contact) नहीं मिला।")

# सीधे python app.py चलाकर सर्वर स्टार्ट करने के लिए
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("hello:app", host="127.0.0.1", port=8000, reload=True)
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from rapidfuzz import process, fuzz
import json
from pathlib import Path

app = FastAPI(title="Fast Intent-Based Chatbot (No LLM)")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 1. सही फ़ोल्डर पाथ
BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR /  "test.json"
HTML_FILE = BASE_DIR / "index1.html"

def load_data():
    if not DATA_FILE.exists():
        raise FileNotFoundError(f"❌ {DATA_FILE} फ़ाइल नहीं मिली!")
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

# 2. Intent ट्रेनिंग (TF-IDF Vectorizer)
vectorizer = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")
faq_list = []
tfidf_matrix = None

def train_intent_model():
    global faq_list, tfidf_matrix
    data = load_data()
    faq_list = data.get("faqs", [])
    
    corpus = []
    for faq in faq_list:
        # कीवर्ड्स और सवाल को मिलाकर Intent डॉक्यूमेंट बनाएँ
        keywords_str = " ".join(faq.get("keywords", []))
        question_str = faq.get("question", "")
        corpus.append(f"{keywords_str} {question_str}".lower())
        
    if corpus:
        tfidf_matrix = vectorizer.fit_transform(corpus)
    print(f"✅ {len(faq_list)} Intents सफलतापूर्वक ट्रेन हो गए!")

# सर्वर शुरू होते ही Intent मॉडल ट्रेन करें
train_intent_model()

# 3. इनपुट मॉडल्स
class ChatRequest(BaseModel):
    message: str

class ContactSearchRequest(BaseModel):
    institution_name: str
    state: str
    type: str
    aishe_code: str

# --- Routes & Endpoints ---

@app.get("/")
def serve_frontend():
    if not HTML_FILE.exists():
        return {"error": f"{HTML_FILE} फ़ाइल नहीं मिली!"}
    return FileResponse(HTML_FILE)

@app.post("/api/chat")
def detect_intent_endpoint(request: ChatRequest):
    user_query = request.message.lower().strip()
    if not user_query:
        return {"reply": "कृपया अपना सवाल लिखें।", "faq_id": None}

    best_faq = None
    best_score = 0.0

    # स्टेप 1: TF-IDF Cosine Similarity से Intent पहचानें
    if tfidf_matrix is not None:
        query_vec = vectorizer.transform([user_query])
        similarities = cosine_similarity(query_vec, tfidf_matrix).flatten()
        best_idx = similarities.argmax()
        best_score = float(similarities[best_idx])
        if best_score >= 0.25:
            best_faq = faq_list[best_idx]

    # स्टेप 2: अगर स्पेलिंग मिस्टेक हो तो RapidFuzz से Intent चेक करें
    if not best_faq:
        highest_fuzz = 0
        for faq in faq_list:
            choices = faq.get("keywords", []) + [faq.get("question", "")]
            match = process.extractOne(user_query, choices, scorer=fuzz.partial_ratio)
            if match and match[1] > highest_fuzz:
                highest_fuzz = match[1]
                if highest_fuzz >= 75:
                    best_faq = faq
                    best_score = highest_fuzz / 100.0

    if best_faq:
        return {
            "faq_id": best_faq["id"],
            "question": best_faq["question"],
            "reply": best_faq["response_template"],
            "confidence": round(best_score, 2)
        }

    return {
        "reply": "माफ़ करें, मुझे इससे जुड़ी जानकारी नहीं मिली। कृपया NAD, ABC या Marksheet Verification से जुड़ा सवाल पूछें।",
        "faq_id": None,
        "confidence": 0.0
    }

@app.post("/api/find-contact")
def find_contact_endpoint(details: ContactSearchRequest):
    data = load_data()
    contacts = data.get("contacts", [])

    for contact in contacts:
        if (
            contact["institution_name"].strip().lower() == details.institution_name.strip().lower()
            and contact["state"].strip().lower() == details.state.strip().lower()
            and contact["type"].strip().lower() == details.type.strip().lower()
            and contact["aishe_code"].strip().lower() == details.aishe_code.strip().lower()
        ):
            return {"status": "success", "contact": contact}

    raise HTTPException(status_code=404, detail="इस जानकारी से जुड़ा कोई संपर्क (Contact) नहीं मिला।")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("hello:app", host="127.0.0.1", port=8000, reload=True)
