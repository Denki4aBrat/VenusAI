import streamlit as st
from groq import Groq
import os
import json
import sys
from datetime import datetime
import sqlite3
import warnings
warnings.filterwarnings("ignore")

st.set_option("client.showErrorDetails", False)

# Groq API Key
GROQ_API_KEY = st.secrets["groq"]["api_key"]

# Fal.ai API Key
FAL_API_KEY = st.secrets["fal"]["api_key"]

# ===================== UTF-8 FIX =====================
os.environ["PYTHONIOENCODING"] = "utf-8"
os.environ["PYTHONLEGACYWINDOWSSTDIO"] = "1"

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except:
        pass

st.set_page_config(page_title="Venus AI", page_icon="♀️", layout="centered")

# API Key from Streamlit Secrets
GROQ_API_KEY = st.secrets["groq"]["api_key"]
client = Groq(api_key=GROQ_API_KEY)

# ===================== YOUR NAME =====================
YOUR_NAME = "Denny"        # ← Change this to your name

# ===================== DATABASE =====================
DB_FILE = "chat_history.db"

def init_db():
    conn = sqlite3.connect(DB_FILE)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS conversations (
            id INTEGER PRIMARY KEY,
            title TEXT,
            timestamp TEXT,
            messages TEXT
        )
    """)
    # Добавяме колоната title, ако я няма (за стари бази)
    try:
        conn.execute("ALTER TABLE conversations ADD COLUMN title TEXT")
    except:
        pass  # колоната вече съществува
    conn.commit()
    conn.close()

def load_history():
    init_db()
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        cursor.execute("SELECT id, title, timestamp, messages FROM conversations ORDER BY id DESC")
        rows = cursor.fetchall()
        history = []
        for row in rows:
            try:
                history.append({
                    "id": row[0],
                    "title": row[1],
                    "timestamp": row[2],
                    "messages": json.loads(row[3])
                })
            except:
                continue
        conn.close()
        return history
    except:
        return []

def save_history():
    try:
        if len(st.session_state.messages) <= 1:
            return
            
        # Проверяваме дали последният разговор вече е запазен (за да не дублира)
        if st.session_state.history and st.session_state.history:
            last_saved = st.session_state.history[0]  # най-новият
            if last_saved.get("messages") == st.session_state.messages[1:]:
                return  # вече е запазен
                
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        
        first_user_msg = next((m["content"] for m in st.session_state.messages if m["role"] == "user"), "New Chat")
        title = (first_user_msg[:50] + "...") if len(first_user_msg) > 50 else first_user_msg
        
        messages_json = json.dumps(st.session_state.messages[1:], ensure_ascii=False)
        
        cursor.execute("""
            INSERT INTO conversations (title, timestamp, messages)
            VALUES (?, ?, ?)
        """, (title, datetime.now().strftime("%Y-%m-%d %H:%M"), messages_json))
        
        conn.commit()
        conn.close()
        
        # Обновяваме историята
        st.session_state.history = load_history()
        
    except Exception as e:
        st.sidebar.warning(f"Save error: {e}")
        
# ===================== SESSION STATE =====================
if "system_prompt" not in st.session_state:
    st.session_state.system_prompt = f"You are Venus AI — a charming, flirty, and very feminine AI. Speak warmly, playfully and teasingly. Always address the user by the name {YOUR_NAME}. Use emojis, compliments and light flirting."

if "messages" not in st.session_state:
    st.session_state.messages = [{"role": "system", "content": st.session_state.system_prompt}]

if "history" not in st.session_state:
    st.session_state.history = load_history()

init_db()

# ===================== INTERFACE =====================
st.title("♀️ Venus AI")
st.caption("Model: Llama 3.3 70B • Flirty Mode")

# ===================== SIDEBAR =====================
with st.sidebar:
    st.header("♀️ Venus AI")
    st.caption("Llama 3.3 70B • Flirty Mode")
    
    st.divider()
    
    # Нов разговор
    if st.button("🆕 New Conversation", type="primary", use_container_width=True):
        save_history()
        st.session_state.messages = [{"role": "system", "content": st.session_state.system_prompt}]
        st.success("New conversation started 💕")
        st.rerun()

    st.divider()
    
    # Chat History
    st.header("📜 Chat History")
    
    if not st.session_state.history:
        st.info("No previous conversations yet.")
    else:
        for conv in st.session_state.history:
            title = conv.get("title", "Conversation")
            timestamp = conv.get("timestamp", "")
            
            if st.button(f"📅 {timestamp} - {title[:40]}...", key=conv.get("id", timestamp)):
                st.session_state.messages = [{"role": "system", "content": st.session_state.system_prompt}] + conv["messages"]
                st.success("Conversation loaded!")
                st.rerun()
    
    st.divider()
    
    # Информация
    st.caption("Made with ❤️ for Denny")

# ===================== MAIN CHAT =====================
for message in st.session_state.messages:
    if message["role"] != "system":
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

# ===================== CHAT INPUT =====================
if prompt := st.chat_input("Type a message...", key="main_input"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Venus is thinking... 💭"):
            try:
                response = client.chat.completions.create(
                    model="llama-3.3-70b-versatile",
                    messages=st.session_state.messages,
                    temperature=0.85,
                    max_tokens=1024
                )
                bot_reply = response.choices[0].message.content
                st.markdown(bot_reply)
                st.session_state.messages.append({"role": "assistant", "content": bot_reply})
                save_history()
            except Exception as e:
                st.error(f"Error: {e}")

    # Автоматично генериране
    if any(word in prompt.lower() for word in ["show me", "generate image", "picture of", "image of", "imagine", "photo of"]):
        try:
            import fal_client
            from fal_key import FAL_API_KEY
            
            with st.spinner("🎨 Flux is generating image..."):
                handler = fal_client.submit(
                    "fal-ai/flux/schnell",
                    arguments={
                        "prompt": prompt,
                        "image_size": "landscape_16_9",
                        "num_images": 1,
                        "sync_mode": True
                    }
                )
                result = handler.get()
                image_url = result["images"][0]["url"]
                
                col_center = st.columns([1, 3, 1])
                with col_center[1]:
                    st.image(image_url, caption="Generated by Flux Schnell", width=700)
                
                if "generated_images" not in st.session_state:
                    st.session_state.generated_images = []
                st.session_state.generated_images.append(image_url)
        except Exception as e:
            st.error(f"Flux Error: {e}")

# ===================== СГЪНАТА СЕКЦИЯ С ПРЕДИШНИ ИЗОБРАЖЕНИЯ =====================
if "generated_images" in st.session_state and st.session_state.generated_images:
    with st.expander("📸 Previous Generated Images", expanded=False):
        for url in st.session_state.generated_images[-6:]:   # последните 6
            col_center = st.columns([1, 3, 1])
            with col_center[1]:
                st.image(url, width=700)

# ===================== MANUAL VOICE BUTTON =====================
st.divider()

col1, col2 = st.columns([6, 4])

with col2:
    if st.button("🔊 Read Last Message Aloud", type="primary", use_container_width=True):
        try:
            from gtts import gTTS
            import tempfile
            
            if st.session_state.messages and st.session_state.messages[-1]["role"] == "assistant":
                last_text = st.session_state.messages[-1]["content"]
                
                with st.spinner("🎙 Generating voice..."):
                    tts = gTTS(text=last_text, lang='en', slow=False)   # 'bg' за български
                    
                    with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as fp:
                        tts.save(fp.name)
                        st.audio(fp.name, format="audio/mp3", autoplay=True)
            else:
                st.info("No message to read yet.")
        except Exception as e:
            st.error(f"Voice error: {e}")

with col1:
    st.caption("Click the button to hear Venus's last message")

                