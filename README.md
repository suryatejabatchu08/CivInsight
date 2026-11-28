# Government Schemes RAG Chatbot with Multilingual Support

A Retrieval-Augmented Generation (RAG) based chatbot to help users discover relevant Indian government schemes based on their profile (education level, state, category, etc.). **Now with support for 13+ Indian languages!**

## 🎯 Features

- **Multilingual Support**: Query in 13+ Indian languages (Hindi, Telugu, Tamil, Malayalam, Kannada, Bengali, Marathi, Gujarati, Punjabi, Urdu, Odia, Assamese, English)
- **Automatic Translation**: Input and output translation handled seamlessly
- **Voice Support Ready**: Audio response generation capability (Text-to-Speech)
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

## Docker upload storage

The Docker image reads and writes uploads under `/app/storage`. Keep `encrypted_uploads/` and its matching `file_encryption.key` together on persistent storage. To serve existing uploads, mount the directory containing both at container startup. Preserve the encrypted filenames and the original key.

```powershell
$storage = (Resolve-Path 'C:/path/to/private-civinsight-storage').Path
docker build -t civinsight .
docker run --rm -p 7860:7860 --env-file .env `
  --mount "type=bind,source=$storage,target=/app/storage" civinsight
```

For a new installation, use a named volume such as `--mount type=volume,source=civinsight-storage,target=/app/storage`. The first upload creates the key in that volume. Reuse the same volume when replacing the container. Outside Docker, set `CIVINSIGHT_STORAGE_DIR` to use a different storage directory. By default the app uses the directory containing `app.py`.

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
