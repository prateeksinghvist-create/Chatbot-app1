import json
import re
from io import BytesIO
from datetime import datetime
import pandas as pd
import qrcode
import streamlit as st

import json
import os


def load_intents():
  # Ye line current file (appu2.py) ke folder ka path nikalegi
  base_dir = os.path.dirname(os.path.abspath(__file__))
  file_path = os.path.join(base_dir, "intents.json")

  with open(file_path, "r", encoding="utf-8") as f:
    return json.load(f)

# Page configuration
st.set_page_config(page_title="मोहल्ला की भरोसे की डायरी - Appu", page_icon="🛠️", layout="centered")

# --- Business Settings ---
ADMIN_PASSWORD = "appu123"
BUSINESS_UPI_ID = "appuservices@upi"  # यहाँ अपनी असली UPI ID डालें
BUSINESS_NAME = "Mohalla Ki Bharose Ki Diary"

# Load intent dataset
@st.cache_data
def load_intents():
    with open("intents.json", "r", encoding="utf-8") as f:
        return json.load(f)

intents_data = load_intents()

# Generate Dynamic UPI QR Code (with optional amount)
def generate_upi_qr(upi_id, name, amount=0):
    if amount > 0:
        upi_url = f"upi://pay?pa={upi_id}&pn={name}&am={amount:.2f}&cu=INR"
    else:
        upi_url = f"upi://pay?pa={upi_id}&pn={name}&cu=INR"
        
    qr = qrcode.make(upi_url)
    buf = BytesIO()
    qr.save(buf, format="PNG")
    return buf.getvalue()

# Load bookings from bookings.json
def load_bookings():
    try:
        with open("bookings.json", "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return []

# Save booking in bookings.json
def save_booking(user_message):
    bookings = load_bookings()
    bookings.append({
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "details": user_message
    })
    with open("bookings.json", "w", encoding="utf-8") as f:
        json.dump(bookings, f, indent=4, ensure_ascii=False)

# Bot response logic
def get_bot_response(user_msg):
    msg_lower = user_msg.lower()

    # Check if user sent a 10-digit phone number
    if re.search(r"\b\d{10}\b", msg_lower):
        save_booking(user_msg)
        return "धन्यवाद! ✅ आपकी बुकिंग डिटेल्स सेव कर ली गई हैं। हमारे प्रतिनिधि **Appu** आपको 15 मिनट में कॉल करेंगे।\n\n💡 *नोट: आप काम पूरा होने के बाद Cash या ऊपर दिए गए Payment Options से UPI पेमेंट कर सकते हैं।*"

    # Match keywords from intents.json
    for intent in intents_data["intents"]:
        for pattern in intent["patterns"]:
            if pattern in msg_lower:
                return intent["responses"][0]

    return "माफ़ कीजिये, मैं समझ नहीं पाया। कृपया ऊपर दिए गए बटन दबाएं या सेवा का नाम लिखें (जैसे: Plumber, Electrician, AC, Mistri, Mobile, Gaadi)।"

def handle_user_input(user_text):
    st.session_state.messages.append({"role": "user", "content": user_text})
    reply = get_bot_response(user_text)
    st.session_state.messages.append({"role": "assistant", "content": reply})

# ==========================================
# 🔒 SIDEBAR ADMIN PANEL
# ==========================================
with st.sidebar:
    st.header("🔒 Admin Panel (Appu)")
    password_input = st.text_input("Admin Password डालें:", type="password")

    if password_input == ADMIN_PASSWORD:
        st.success("लॉगिन सफल! ✅")
        bookings_data = load_bookings()

        if bookings_data:
            df = pd.DataFrame(bookings_data)
            df.columns = ["समय (Timestamp)", "ग्राहक विवरण (Details)"]
            
            st.metric(label="कुल बुकिंग्स (Total Bookings)", value=len(df))
            st.dataframe(df, width="stretch")

            csv_data = df.to_csv(index=False).encode("utf-8-sig")
            st.download_button(
                label="📥 Excel / CSV डाउनलोड करें",
                data=csv_data,
                file_name=f"appu_bookings_{datetime.now().strftime('%Y%m%d')}.csv",
                mime="text/csv",
                width="stretch"
            )
        else:
            st.info("अभी तक कोई बुकिंग दर्ज नहीं हुई है।")
    elif password_input:
        st.error("गलत पासवर्ड! ❌")

# ==========================================
# 💬 MAIN CHATBOT UI
# ==========================================
st.title("🛠️ मोहल्ले की भरोसे की डायरी")
#st.caption("आपका अपना M.K Arya(appu)• 24/7 सेवा उपलब्ध | कॉल / WhatsApp: +91 7518347425, Mobile: +91 9695967425")
st.markdown(
    """
    <p style='font-size: 19px; font-weight: bold; color: #e11d48;'>
        आपका अपना M.K Arya (Appu) • 24/7 सेवा उपलब्ध | कॉल / WhatsApp: +91 7518347425, Mobile: +91 9695967425
    </p>
    """,
    unsafe_allow_html=True
)


# Quick-Click Service Buttons
st.write("**तुरंत सेवा चुनें (Quick Select):**")

services = [
    ("🔧 Plumber", "Plumber"),
    ("💡 Electrician", "Electrician"),
    ("❄️ AC / Fridge", "AC Fridge"),
    ("🎨 Mistri / Painter", "Mistri Painter"),
    ("📱 Mobile Repair", "Mobile"),
    ("🏍️ Gaadi Service", "Gaadi"),
    ("🪑 Furniture", "Furniture"),
    ("🍲 Khana / Cook", "Food Service"),
    ("sell property", "Sell Property"),
    ("buy property", "Buy Property")
]

cols = st.columns(4)
for index, (button_label, query_word) in enumerate(services):
    with cols[index % 4]:
        if st.button(button_label, width="stretch"):
            handle_user_input(query_word)

# ==========================================
# 💳 AUTO-AMOUNT PAYMENT OPTIONS SECTION
# ==========================================
with st.expander("💳 पेमेंट के विकल्प देखें (Auto-Amount UPI QR / Cash)"):
    pay_col1, pay_col2 = st.columns([1, 1.3])
    
    with pay_col2:
        st.subheader("1️⃣ ऑनलाइन UPI पेमेंट")
        bill_amount = st.number_input(
            "बिल की राशि डालें (₹ में):", 
            min_value=0, 
            max_value=50000, 
            value=0, 
            step=50,
            help="0 रखने पर ग्राहक अपनी मर्ज़ी से अमाउंट डाल सकेगा, और अमाउंट भरने पर QR में उतना ही पैसा लॉक हो जाएगा।"
        )
        
        st.write("**UPI ID (कॉपी करने के लिए टैप करें):**")
        st.code(BUSINESS_UPI_ID, language="text")
        
        st.subheader("2️⃣ Cash After Service")
        st.write("✅ काम पूरा होने के बाद कारीगर या Appu को सीधे नकद (Cash) दें।")

    with pay_col1:
        qr_bytes = generate_upi_qr(BUSINESS_UPI_ID, BUSINESS_NAME, amount=bill_amount)
        caption_text = f"₹{bill_amount} पेमेंट करने के लिए स्कैन करें" if bill_amount > 0 else "किसी भी UPI ऐप से स्कैन करें"
        st.image(qr_bytes, caption=caption_text, width=190)
        if bill_amount > 0:
            st.success(f"₹{bill_amount} का QR तैयार है!")

st.divider()

# Initialize chat history
if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": "नमस्ते! 🙏 ऊपर दिए गए बटन दबाएं या नीचे लिखकर बताएं कि आपको कौन सी सेवा चाहिए?"
        }
    ]

# Display previous chat messages
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Chat input box at the bottom
if prompt := st.chat_input("यहाँ अपना नाम, पता और फोन नंबर या समस्या लिखें..."):
    handle_user_input(prompt)
    st.rerun()

st.divider()
st.markdown(
    """
    <div style="text-align: center; padding: 12px; background-color: #fdf2f8; border: 1.5px solid #f472b6; border-radius: 10px; margin-top: 20px;">
        <span style="font-size: 16px; color: #334155;">💻 Website Designed & Developed by </span>
        <span style="font-size: 18px; font-weight: bold; color: #db2777;">Prateek Singh Vist</span>
    </div>
    """,
    unsafe_allow_html=True
)
