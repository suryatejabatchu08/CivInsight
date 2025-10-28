# 🇮🇳 Government Schemes RAG Chatbot with Multilingual Support

A Retrieval-Augmented Generation (RAG) based chatbot to help users discover relevant Indian government schemes based on their profile (education level, state, category, etc.). **Now with support for 13+ Indian languages!**

## 🎯 Features

- **🌍 Multilingual Support**: Query in 13+ Indian languages (Hindi, Telugu, Tamil, Malayalam, Kannada, Bengali, Marathi, Gujarati, Punjabi, Urdu, Odia, Assamese, English)
- **🔄 Automatic Translation**: Input and output translation handled seamlessly
- **🎤 Voice Support Ready**: Audio response generation capability (Text-to-Speech)
- **Intelligent Search**: Uses RAG to find relevant government schemes
- **State-Specific Filtering**: Get schemes specific to your state
- **Free & Open Source**: Uses free APIs (Groq, HuggingFace, Google Translate)
- **RESTful API**: FastAPI-based backend for easy integration with any UI
- **Comprehensive Coverage**: Education, social welfare, scholarships, and more

## 🛠️ Technology Stack

- **LLM**: Groq API (llama-3.3-70b-versatile) - FREE
- **Embeddings**: HuggingFace sentence-transformers - FREE
- **Vector Database**: ChromaDB - FREE & Local
- **Translation**: deep-translator (Google Translate) - FREE
- **Text-to-Speech**: gTTS (Google Text-to-Speech) - FREE
- **Framework**: LangChain + FastAPI
- **Data Source**: data.gov.in APIs

## 🌍 Supported Languages

| Language | Code | Language | Code |
|----------|------|----------|------|
| English | en | Malayalam | ml |
| Hindi | hi | Kannada | kn |
| Telugu | te | Bengali | bn |
| Tamil | ta | Marathi | mr |
| Gujarati | gu | Punjabi | pa |
| Urdu | ur | Odia | or |
| Assamese | as | | |

## 📋 Prerequisites

1. Python 3.8 or higher
2. Groq API Key (Free) - Get from https://console.groq.com/

## 🚀 Setup Instructions

### Step 1: Clone or Download

Download this project to your local machine.

### Step 2: Install Dependencies

```powershell
pip install -r requirements.txt
```

### Step 3: Set up Environment Variables

1. Open the `.env` file
2. Get your free API key from https://console.groq.com/
3. Replace `your_groq_api_key_here` with your actual API key:

```
GROQ_API_KEY=gsk_your_actual_key_here
```

### Step 4: Run the Application

```powershell
python app.py
```

The application will:
1. Load the embedding model
2. Initialize the vector database
3. Set up the RAG pipeline with translation support
4. Launch a FastAPI server at http://127.0.0.1:8000

## 🎮 How to Use the API

### 1. **Check Available Languages**
```bash
GET http://127.0.0.1:8000/languages
```

### 2. **Query in Any Language**

**English Query:**
```json
POST http://127.0.0.1:8000/query
{
  "question": "What scholarships are available for 9th standard students?",
  "state": "Telangana",
  "language": "en"
}
```

**Hindi Query:**
```json
POST http://127.0.0.1:8000/query
{
  "question": "मुझे छात्रवृत्ति चाहिए",
  "language": "hi"
}
```

**Telugu Query:**
```json
POST http://127.0.0.1:8000/query
{
  "question": "నాకు స్కాలర్‌షిప్ కావాలి",
  "language": "te"
}
```

**Response Format:**
```json
{
  "answer": "Translated answer in user's language",
  "sources": ["Source 1...", "Source 2...", "Source 3..."],
  "audio": "base64_encoded_audio (optional)"
}
```

### 3. **Interactive API Documentation**
Visit: http://127.0.0.1:8000/docs

## 🔄 Translation Flow

```
User Input (Any Indian Language)
         ↓
  [Translate to English]
         ↓
    [RAG Processing]
         ↓
  [English Response]
         ↓
  [Translate to User's Language]
         ↓
  Final Answer (User's Language)
```

## 🎤 Integration with React Frontend

Your React team should implement:

### **1. Language Selection**
```javascript
const [selectedLanguage, setSelectedLanguage] = useState('en');

// Fetch available languages
const languages = await fetch('http://localhost:8000/languages').then(r => r.json());
```

### **2. Voice Input (Speech-to-Text)**
```javascript
// Using Web Speech API
const recognition = new webkitSpeechRecognition();
recognition.lang = selectedLanguage; // e.g., 'hi-IN', 'te-IN'
recognition.onresult = (event) => {
  const transcript = event.results[0][0].transcript;
  sendQuery(transcript);
};
```

### **3. Text/Voice Query**
```javascript
const sendQuery = async (question) => {
  const response = await fetch('http://localhost:8000/query', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      question: question,
      state: selectedState,
      language: selectedLanguage // 'hi', 'te', 'ta', etc.
    })
  });
  
  const data = await response.json();
  displayAnswer(data.answer); // Already translated!
  
  // Optional: Play audio if available
  if (data.audio) {
    playAudio(data.audio);
  }
};
```

### **4. Voice Output (Text-to-Speech)**
```javascript
// Option 1: Use backend-generated audio
const playAudio = (base64Audio) => {
  const audio = new Audio(`data:audio/mp3;base64,${base64Audio}`);
  audio.play();
};

// Option 2: Use browser TTS
const speak = (text, language) => {
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = language;
  window.speechSynthesis.speak(utterance);
};
```

### **5. UI Language Switching**
```javascript
// Use i18n library for UI translation
import i18n from 'i18next';

// Change UI language based on user selection
i18n.changeLanguage(selectedLanguage);
```

## 📊 Expanding the Database

### Method 1: Add More Schemes Manually

Edit `fetch_schemes.py` and add schemes to the `load_sample_schemes()` function:

```python
{
    "scheme_name": "Scheme Name",
    "description": "Detailed description",
    "state": "State or National",
    "ministry": "Responsible Ministry",
    "eligibility": "Who can apply",
    "benefits": "What benefits are provided",
    "category": "Category tags",
    "age_group": "Applicable age range",
    "class_level": "Education level"
}
```

### Method 2: Fetch from data.gov.in APIs

1. Visit https://data.gov.in/
2. Register for a free API key
3. Browse APIs at https://www.data.gov.in/apis
4. Find relevant scheme APIs
5. Update `fetch_schemes.py` with API endpoints
6. Run: `python fetch_schemes.py`

Example API integration:

```python
def fetch_from_datagov_api(api_key):
    url = "https://api.data.gov.in/resource/YOUR_RESOURCE_ID"
    headers = {'api-key': api_key}
    response = requests.get(url, headers=headers)
    return response.json()
```

## 🎯 Hackathon Tips

### 1. Improve Accuracy
- Add more schemes to the database
- Fine-tune the retrieval parameters (k value, chunk size)
- Improve the prompt template for better responses

### 2. Add Features
- Multi-language support (Hindi, regional languages)
- Document upload (analyze user documents to suggest schemes)
- Application form generation
- Email/SMS notifications
- Bookmark favorite schemes

### 3. Better UI
- Customize Gradio theme
- Add scheme comparison feature
- Add filters (by category, ministry, benefits)
- Create a timeline of application deadlines

### 4. Deployment
- Deploy on Hugging Face Spaces (FREE)
- Use Streamlit Cloud (FREE alternative to Gradio)
- Deploy on Render/Railway (FREE tiers available)

## 📁 Project Structure

```
likhitha new/
├── app.py                  # Main application
├── fetch_schemes.py        # Scheme data management
├── requirements.txt        # Dependencies
├── .env                    # Environment variables
├── README.md              # This file
└── chroma_db/             # Vector database (auto-created)
```

## 🔧 Troubleshooting

### Issue: Import errors
**Solution**: Make sure all packages are installed:
```powershell
pip install -r requirements.txt
```

### Issue: GROQ API key error
**Solution**: 
1. Check if `.env` file exists
2. Verify your API key is correct
3. Make sure you didn't include quotes around the key

### Issue: Slow response
**Solution**: 
- First run will be slower (downloads embedding model)
- Reduce the `k` value in retriever (line ~213 in app.py)
- Use a smaller embedding model

### Issue: Out of memory
**Solution**:
- Use CPU for embeddings (already configured)
- Reduce chunk size in text splitter
- Process fewer schemes at once

## 🌟 Key Advantages for Hackathon

1. **Completely Free**: No paid APIs required
2. **Privacy-Friendly**: Vector DB stored locally
3. **Scalable**: Easy to add more schemes
4. **Modern Tech Stack**: RAG is cutting-edge
5. **Real-World Impact**: Helps citizens access government benefits
6. **Open Source**: Can be expanded and customized

## 📝 Sample Questions to Test (Multilingual)

### English
```
1. "My daughter is studying in 9th standard. What schemes are applicable to her?"
2. "What scholarships are available for SC students in Maharashtra?"
3. "I am from minority community studying in class 11. What benefits can I get?"
```

### Hindi (हिंदी)
```
1. "मेरी बेटी 9वीं कक्षा में पढ़ती है। उसके लिए कौन सी योजनाएं हैं?"
2. "SC छात्रों के लिए क्या छात्रवृत्ति उपलब्ध है?"
3. "मुझे शिक्षा के लिए सरकारी योजनाओं की जानकारी चाहिए"
```

### Telugu (తెలుగు)
```
1. "నా కూతురు 9వ తరగతి చదువుతోంది. ఆమెకు ఏ పథకాలు వర్తిస్తాయి?"
2. "SC విద్యార్థులకు ఏ స్కాలర్‌షిప్‌లు అందుబాటులో ఉన్నాయి?"
3. "మైనారిటీ విద్యార్థులకు ప్రభుత్వం ఏ సౌకర్యాలు అందిస్తోంది?"
```

### Tamil (தமிழ்)
```
1. "என் மகள் 9வது வகுப்பு படிக்கிறாள். அவளுக்கு என்ன திட்டங்கள் பொருந்தும்?"
2. "SC மாணவர்களுக்கு என்ன உதவித்தொகை கிடைக்கும்?"
```

## 🚀 Future Enhancements

- [x] Multilingual support (13+ Indian languages)
- [x] Translation layer integration
- [x] Text-to-Speech capability
- [ ] Voice input processing in backend
- [ ] Integration with actual data.gov.in APIs
- [ ] Mobile app
- [ ] Scheme recommendation system
- [ ] Application status tracking
- [ ] Document verification assistance
- [ ] Deadline reminders
- [ ] Offline mode support

## 🎯 Hackathon Tips

### 1. **Improve Multilingual Accuracy**
- Fine-tune translation prompts
- Add language-specific context
- Test with native speakers

### 2. **Add Features**
- Enable audio responses (uncomment TTS in code)
- Add voice input processing
- Document upload for eligibility checking
- Comparison of multiple schemes
- Bookmark/save favorite schemes

### 3. **Better UI/UX**
- Language switcher in header
- Voice input button
- Audio playback controls
- Loading animations during translation
- Offline language packs

### 4. **Performance Optimization**
- Cache translations
- Lazy load audio generation
- Compress audio responses
- Use CDN for static assets

## 📞 Support

For issues or questions:
1. Check the troubleshooting section
2. Review Groq API documentation: https://console.groq.com/docs
3. Check LangChain documentation: https://python.langchain.com/

## 📄 License

MIT License - Feel free to use for your hackathon and beyond!

## 🙏 Acknowledgments

- Groq for free LLM API
- HuggingFace for free embeddings
- LangChain for RAG framework
- Gradio for easy UI
- data.gov.in for open data

---

**Good luck with your hackathon! 🎉**
