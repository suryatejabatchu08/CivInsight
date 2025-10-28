# Quick Start Guide for Government Schemes RAG Chatbot

## ⚡ Quick Setup (5 minutes)

### 1️⃣ Get Your Free Groq API Key

1. Visit: https://console.groq.com/
2. Sign up with Google/GitHub (FREE)
3. Go to API Keys section
4. Click "Create API Key"
5. Copy your API key (starts with `gsk_...`)

### 2️⃣ Configure Environment

Open `.env` file and add your API key:
```
GROQ_API_KEY=gsk_your_actual_key_here
```

### 3️⃣ Install Dependencies

```powershell
pip install -r requirements.txt
```

This will install:
- langchain & langchain-community (RAG framework)
- langchain-groq (Groq LLM integration)
- chromadb (Vector database)
- sentence-transformers (Embeddings)
- gradio (Web UI)
- Other utilities

**Note**: First installation takes 2-3 minutes. Subsequent runs are instant.

### 4️⃣ Run the App

```powershell
python app.py
```

You'll see:
```
🚀 Initializing Government Schemes RAG System...
Loading embedding model...
Fetching government schemes data...
Preparing documents...
Creating vector store...
✅ RAG System initialized successfully!
🌐 Launching Gradio interface...
Running on local URL:  http://127.0.0.1:7860
```

### 5️⃣ Open in Browser

Click the URL or open: http://127.0.0.1:7860

## 🎯 How It Works

```
User Question
    ↓
Embedding Model (converts question to vector)
    ↓
Vector Database Search (finds relevant schemes)
    ↓
LLM (Groq) generates answer using retrieved schemes
    ↓
Response to User
```

## 💡 Pro Tips

### For Your Hackathon Demo

1. **Prepare Questions**: Test with diverse questions before demo
2. **Show State Filtering**: Demonstrate state-specific results
3. **Explain Tech**: Mention "RAG", "Vector DB", "Free APIs"
4. **Show Code**: Highlight the simplicity and modularity

### Customization Ideas

1. **Add More Schemes**: Edit `fetch_schemes.py`
2. **Change Colors**: Modify Gradio theme in `app.py`
3. **Adjust Response**: Tune temperature (line 33) for creativity
4. **Improve Search**: Change `k` value (line 213) for more/fewer results

## 🔥 Common Issues & Fixes

| Issue | Solution |
|-------|----------|
| "Import error" | Run: `pip install -r requirements.txt` |
| "API key error" | Check `.env` file has correct key |
| "Slow startup" | Normal for first run (downloads model) |
| "No response" | Check internet connection for Groq API |

## 📊 Adding Real Government Schemes

### Option 1: Manual Addition (Easy)

Edit `fetch_schemes.py` → `load_sample_schemes()` → Add your scheme dict

### Option 2: API Integration (Advanced)

```python
# In fetch_schemes.py
def fetch_from_datagov_api(api_key):
    url = "https://api.data.gov.in/resource/RESOURCE_ID"
    params = {
        'api-key': api_key,
        'format': 'json',
        'limit': 1000
    }
    response = requests.get(url, params=params)
    return response.json()
```

### Option 3: Web Scraping (Alternative)

```python
from bs4 import BeautifulSoup
import requests

def scrape_schemes():
    # Scrape from myscheme.gov.in or similar
    # Extract scheme details
    # Return structured data
    pass
```

## 🚀 Deployment Options (All FREE)

### Hugging Face Spaces
```bash
# Create new Space on huggingface.co
# Upload files
# Select Gradio SDK
# Add GROQ_API_KEY in Settings → Secrets
```

### Streamlit Cloud
```bash
# Convert to Streamlit (optional)
# Deploy on share.streamlit.io
# Add secrets in dashboard
```

### Local Sharing
```python
# In app.py, change last line:
demo.launch(share=True)  # Creates public link for 72 hours
```

## 📈 Impress the Judges

### Technical Highlights
- ✅ Uses cutting-edge RAG architecture
- ✅ Zero-cost solution (FREE APIs)
- ✅ Scalable vector database
- ✅ State-of-the-art LLM (Llama 3.1 70B)
- ✅ Privacy-first (local vector DB)

### Social Impact
- ✅ Helps underserved communities access benefits
- ✅ Reduces information asymmetry
- ✅ Available 24/7 unlike helplines
- ✅ Multi-state coverage
- ✅ Easy to expand with more schemes

### Innovation
- ✅ Context-aware responses
- ✅ Natural language understanding
- ✅ Personalized recommendations
- ✅ Source citations for trust

## 📞 Need Help?

1. Check `README.md` for detailed docs
2. Review code comments in `app.py`
3. Check Groq docs: https://console.groq.com/docs
4. LangChain docs: https://python.langchain.com/

---

**You're all set! Good luck with your hackathon! 🎉🏆**
