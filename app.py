import streamlit as st
import fitz  # PyMuPDF
import os
import requests
import google.generativeai as genai
from pdf2image import convert_from_bytes
from PIL import Image
import pytesseract

# ========== 🔐 API KEYS ==========
GEMINI_API_KEY = "AIzaSyA3efiyD3nRIR4iPNC5-GU0fsDgoQvB8H0"
ASSEMBLYAI_API_KEY = "15f63f2ba99243cd8e3ac101a8bc3ef3"

genai.configure(api_key=GEMINI_API_KEY)

# 👇 Update this path to your actual Tesseract install path
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

# ========== 🔧 FUNCTIONS ==========
def transcribe_audio(file_path): 
    headers = {'authorization': ASSEMBLYAI_API_KEY} 
    upload_url = 'https://api.assemblyai.com/v2/upload' 
    
    with open(file_path, 'rb') as f: 
    
        response = requests.post(upload_url, headers=headers, files={'file': f}) 
    audio_url = response.json()['upload_url'] 
    
    endpoint = "https://api.assemblyai.com/v2/transcript" 
    json_data = {'audio_url': audio_url} 
    transcribe_response = requests.post(endpoint, json=json_data, headers=headers) 
    transcript_id = transcribe_response.json()['id'] 
    
    status = 'queued' 
    while status not in ['completed', 'error']: 
        poll_response = requests.get(f"{endpoint}/{transcript_id}", headers=headers) 
        result = poll_response.json() 
        status = result['status'] 
        return result['text'] if status == 'completed' else "Transcription failed"

def analyze_with_gemini(text):
    prompt = f"""
You are an AI that analyzes question content. Given the input below:

1. Group similar or repeated questions.
2. Categorize by subject topic or unit.
3. Highlight most important or commonly asked questions.

Content:
\"\"\"{text[:16000]}\"\"\"

Format the answer clearly using headings and bullet points.
"""
    model = genai.GenerativeModel(model_name='models/gemini-2.5-flash')
    response = model.generate_content(
        prompt,
        generation_config=genai.types.GenerationConfig(temperature=0.0)
    )
    return response.text

# ========== 🎨 CUSTOM CSS THEME ==========
st.markdown(
    """
    <style>
    /* Background Gradient */
    .stApp {
        background: linear-gradient(120deg, #e0f7fa, #f1f8e9);
        font-family: 'Segoe UI', sans-serif;
    }
    /* Headings */
    h1, h2, h3 {
        color: #2e7d32;
        font-weight: 700;
    }
    /* Buttons */
    div.stButton > button {
        background-color: #4caf50;
        color: white;
        font-size: 16px;
        border-radius: 10px;
        padding: 0.6em 1.2em;
        transition: 0.3s;
    }
    div.stButton > button:hover {
        background-color: #388e3c;
        transform: scale(1.05);
    }
    /* Text area */
    textarea {
        border-radius: 10px !important;
        border: 2px solid #81c784 !important;
    }
    /* Tabs */
    .stTabs [role="tablist"] button {
        background: #c8e6c9;
        color: #1b5e20;
        border-radius: 8px;
        margin-right: 5px;
    }
    </style>
    """,
    unsafe_allow_html=True
)

# ========== 🖥 STREAMLIT UI ==========
st.set_page_config(page_title="AI Question Analyzer (PDF Only)", layout="wide")
st.title("📘 AI Question Paper Analyzer")
st.markdown("✨ Upload *PDFs or Audio* to extract and analyze important questions with AI.")

tab1, tab2 = st.tabs(["📄 PDF Upload", "🎤 Audio Upload"])

# ----------- 📄 PDF Section -----------
with tab1:
    uploaded_pdfs = st.file_uploader("📂 Upload Question Papers (PDF)", type="pdf", accept_multiple_files=True)

    if uploaded_pdfs:
        full_text = ""
        for file in uploaded_pdfs:
            pdf_bytes = file.read()
            with fitz.open(stream=pdf_bytes, filetype="pdf") as doc:
                for page in doc:
                    full_text += page.get_text()

            # OCR fallback
            if not full_text.strip():
                st.warning(f"No text found in {file.name}. Trying OCR...")
                images = convert_from_bytes(pdf_bytes)
                for img in images:
                    text = pytesseract.image_to_string(img)
                    full_text += text + "\n"

        # Show preview
        st.text_area("📝 Extracted PDF Text (preview)", full_text[:1000], height=200)

        if st.button("🔍 Analyze PDFs with Gemini"):
            with st.spinner("🤖 AI is analyzing your PDFs..."):
                result = analyze_with_gemini(full_text)
                st.markdown("### 🧠 PDF-Based Important Question Analysis")
                st.markdown(result)

#----------- 🎤 Audio Section ----------- 
with tab2: 
    audio_file = st.file_uploader("🎵 Upload Audio File (.mp3 or .wav)", type=['mp3', 'wav']) 
    if audio_file: 
        file_path = f"temp_{audio_file.name}" 
        with open(file_path, "wb") as f: 
            f.write(audio_file.read()) 
            
        if st.button("🎙 Transcribe & Analyze Audio"): 
            with st.spinner("🎧 Transcribing with AssemblyAI..."): 
                transcribed_text = transcribe_audio(file_path) 
                st.success("✅ Transcription Complete") 
                st.text_area("🔤 Transcribed Text", transcribed_text[:1000], height=200) 
                with st.spinner("🤖 Analyzing with Gemini..."): 
                    output = analyze_with_gemini(transcribed_text) 
                st.markdown("### 🧠 Audio-Based Important Question Analysis") 
                st.markdown(output)

