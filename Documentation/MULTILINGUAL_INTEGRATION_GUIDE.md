# 🌍 Multilingual Integration Guide

## For React Frontend Developers

This guide explains how to integrate the multilingual RAG backend with your React frontend.

---

## 📋 Overview

The backend handles **ALL translation work**. Your React app only needs to:
1. Let users select their language
2. Send queries with the language code
3. Display the translated responses

**The RAG model works only in English internally, but users never see this!**

---

## 🔄 Complete Data Flow

```
┌─────────────────────────────────────────────────────────────┐
│                      REACT FRONTEND                          │
│  1. User selects language (Hindi/Telugu/Tamil/etc.)         │
│  2. User types or speaks in their language                  │
│  3. Send to backend with language code                      │
└─────────────────────┬───────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────┐
│                   FASTAPI BACKEND                            │
│  4. Receive query in user's language                        │
│  5. Translate to English (deep-translator)                  │
│  6. Query RAG model (English only)                          │
│  7. Get English response                                    │
│  8. Translate back to user's language                       │
│  9. (Optional) Generate audio with gTTS                     │
│ 10. Return translated response                              │
└─────────────────────┬───────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────┐
│                      REACT FRONTEND                          │
│ 11. Display answer in user's language                       │
│ 12. (Optional) Play audio response                          │
│ 13. Show sources/references                                 │
└─────────────────────────────────────────────────────────────┘
```

---

## 🎨 Frontend Implementation

### 1. Language Selection Component

```jsx
import React, { useState, useEffect } from 'react';

const LanguageSelector = ({ onLanguageChange }) => {
  const [languages, setLanguages] = useState({});
  const [selectedLang, setSelectedLang] = useState('en');

  useEffect(() => {
    // Fetch available languages from backend
    fetch('http://localhost:8000/languages')
      .then(res => res.json())
      .then(data => setLanguages(data.languages));
  }, []);

  const handleChange = (e) => {
    const lang = e.target.value;
    setSelectedLang(lang);
    onLanguageChange(lang);
  };

  return (
    <select value={selectedLang} onChange={handleChange}>
      {Object.entries(languages).map(([code, name]) => (
        <option key={code} value={code}>
          {name}
        </option>
      ))}
    </select>
  );
};
```

### 2. Voice Input Component (Speech-to-Text)

```jsx
import React, { useState } from 'react';

const VoiceInput = ({ language, onTranscript }) => {
  const [isListening, setIsListening] = useState(false);

  const startListening = () => {
    if (!('webkitSpeechRecognition' in window)) {
      alert('Speech recognition not supported');
      return;
    }

    const recognition = new webkitSpeechRecognition();
    
    // Map language codes to speech recognition locales
    const langMap = {
      'en': 'en-IN',
      'hi': 'hi-IN',
      'te': 'te-IN',
      'ta': 'ta-IN',
      'ml': 'ml-IN',
      'kn': 'kn-IN',
      'bn': 'bn-IN',
      'mr': 'mr-IN',
      'gu': 'gu-IN',
      'pa': 'pa-IN',
    };

    recognition.lang = langMap[language] || 'en-IN';
    recognition.continuous = false;
    recognition.interimResults = false;

    recognition.onstart = () => {
      setIsListening(true);
    };

    recognition.onresult = (event) => {
      const transcript = event.results[0][0].transcript;
      onTranscript(transcript);
      setIsListening(false);
    };

    recognition.onerror = (event) => {
      console.error('Speech recognition error:', event.error);
      setIsListening(false);
    };

    recognition.onend = () => {
      setIsListening(false);
    };

    recognition.start();
  };

  return (
    <button 
      onClick={startListening} 
      disabled={isListening}
      className={isListening ? 'listening' : ''}
    >
      {isListening ? '🎤 Listening...' : '🎤 Speak'}
    </button>
  );
};
```

### 3. Query Component

```jsx
import React, { useState } from 'react';

const QueryComponent = ({ language, state }) => {
  const [question, setQuestion] = useState('');
  const [answer, setAnswer] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const handleQuery = async () => {
    if (!question.trim()) {
      alert('Please enter a question');
      return;
    }

    setLoading(true);
    setError(null);

    try {
      const response = await fetch('http://localhost:8000/query', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          question: question,
          state: state || null,
          language: language // Important: Send language code
        })
      });

      if (!response.ok) {
        throw new Error('Query failed');
      }

      const data = await response.json();
      setAnswer(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="query-container">
      <textarea
        value={question}
        onChange={(e) => setQuestion(e.target.value)}
        placeholder="Ask your question in your language..."
        rows={4}
      />
      
      <button onClick={handleQuery} disabled={loading}>
        {loading ? 'Processing...' : 'Ask Question'}
      </button>

      {error && <div className="error">{error}</div>}
      
      {answer && (
        <div className="answer">
          <h3>Answer:</h3>
          <p>{answer.answer}</p>
          
          {answer.sources && answer.sources.length > 0 && (
            <div className="sources">
              <h4>Sources:</h4>
              <ul>
                {answer.sources.map((source, idx) => (
                  <li key={idx}>{source}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
```

### 4. Voice Output Component (Text-to-Speech)

```jsx
import React from 'react';

const VoiceOutput = ({ text, language, audioBase64 }) => {
  // Option 1: Use backend-generated audio
  const playBackendAudio = () => {
    if (!audioBase64) {
      alert('No audio available');
      return;
    }
    
    const audio = new Audio(`data:audio/mp3;base64,${audioBase64}`);
    audio.play();
  };

  // Option 2: Use browser's built-in TTS
  const playBrowserTTS = () => {
    if (!text) return;

    const utterance = new SpeechSynthesisUtterance(text);
    
    // Map language codes to browser TTS codes
    const langMap = {
      'en': 'en-IN',
      'hi': 'hi-IN',
      'te': 'te-IN',
      'ta': 'ta-IN',
      'ml': 'ml-IN',
      'kn': 'kn-IN',
      'bn': 'bn-IN',
      'mr': 'mr-IN',
      'gu': 'gu-IN',
    };

    utterance.lang = langMap[language] || 'en-IN';
    window.speechSynthesis.speak(utterance);
  };

  return (
    <div className="voice-output">
      {audioBase64 ? (
        <button onClick={playBackendAudio}>
          🔊 Play Audio (Backend)
        </button>
      ) : (
        <button onClick={playBrowserTTS}>
          🔊 Play Audio (Browser)
        </button>
      )}
    </div>
  );
};
```

### 5. Complete Integration Example

```jsx
import React, { useState } from 'react';
import LanguageSelector from './LanguageSelector';
import VoiceInput from './VoiceInput';
import QueryComponent from './QueryComponent';
import VoiceOutput from './VoiceOutput';

const App = () => {
  const [language, setLanguage] = useState('en');
  const [state, setState] = useState(null);
  const [question, setQuestion] = useState('');
  const [answer, setAnswer] = useState(null);

  return (
    <div className="app">
      <header>
        <h1>Government Schemes Assistant</h1>
        <LanguageSelector onLanguageChange={setLanguage} />
      </header>

      <main>
        <div className="input-section">
          <input
            type="text"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Type your question..."
          />
          
          <VoiceInput 
            language={language}
            onTranscript={setQuestion}
          />
        </div>

        <QueryComponent
          language={language}
          state={state}
          question={question}
          onAnswer={setAnswer}
        />

        {answer && (
          <div className="output-section">
            <div className="answer-text">
              {answer.answer}
            </div>
            
            <VoiceOutput
              text={answer.answer}
              language={language}
              audioBase64={answer.audio}
            />
          </div>
        )}
      </main>
    </div>
  );
};

export default App;
```

---

## 🔌 API Endpoints Reference

### 1. Get Available Languages
```http
GET http://localhost:8000/languages
```

**Response:**
```json
{
  "languages": {
    "en": "English",
    "hi": "Hindi",
    "te": "Telugu",
    "ta": "Tamil",
    "ml": "Malayalam",
    "kn": "Kannada",
    "bn": "Bengali",
    "mr": "Marathi",
    "gu": "Gujarati",
    "pa": "Punjabi",
    "ur": "Urdu",
    "or": "Odia",
    "as": "Assamese"
  }
}
```

### 2. Query with Translation
```http
POST http://localhost:8000/query
Content-Type: application/json

{
  "question": "మాకు స్కాలర్‌షిప్ కావాలి",
  "state": "Telangana",
  "language": "te"
}
```

**Response:**
```json
{
  "answer": "మీకు అందుబాటులో ఉన్న స్కాలర్‌షిప్‌లు...",
  "sources": [
    "Source 1...",
    "Source 2...",
    "Source 3..."
  ],
  "audio": "base64_encoded_audio_data_or_null"
}
```

### 3. Get Indian States
```http
GET http://localhost:8000/states
```

---

## 🎯 Important Points for Frontend Team

### ✅ What You SHOULD Do:

1. **Always send language code** with every query
2. **Let backend handle translation** - don't translate on frontend
3. **Use Web Speech API** for voice input (browser native)
4. **Use Speech Synthesis API** for voice output (browser native)
5. **Display loading states** during translation/query
6. **Handle errors gracefully** (network errors, unsupported languages)
7. **Cache language preferences** in localStorage

### ❌ What You SHOULD NOT Do:

1. **Don't translate on frontend** - backend does this efficiently
2. **Don't worry about RAG internals** - it's handled
3. **Don't send English queries** when user selects another language
4. **Don't modify the translated response** from backend

---

## 🎨 UI Language Localization

For UI elements (buttons, labels, etc.), use i18next or react-i18next:

```jsx
import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';

i18n
  .use(initReactI18next)
  .init({
    resources: {
      en: {
        translation: {
          "ask_question": "Ask Question",
          "select_language": "Select Language",
          "select_state": "Select State"
        }
      },
      hi: {
        translation: {
          "ask_question": "प्रश्न पूछें",
          "select_language": "भाषा चुनें",
          "select_state": "राज्य चुनें"
        }
      },
      te: {
        translation: {
          "ask_question": "ప్రశ్న అడగండి",
          "select_language": "భాష ఎంచుకోండి",
          "select_state": "రాష్ట్రం ఎంచుకోండి"
        }
      }
    },
    lng: "en",
    fallbackLng: "en"
  });

// Usage in component
import { useTranslation } from 'react-i18next';

function MyComponent() {
  const { t } = useTranslation();
  return <button>{t('ask_question')}</button>;
}
```

---

## 🧪 Testing

### Test Different Languages:

```javascript
// Test data
const testQueries = [
  { language: 'en', question: 'What scholarships are available?' },
  { language: 'hi', question: 'छात्रवृत्ति के बारे में बताएं' },
  { language: 'te', question: 'స్కాలర్‌షిప్ గురించి చెప్పండి' },
  { language: 'ta', question: 'உதவித்தொகை பற்றி கூறுங்கள்' }
];

testQueries.forEach(async (test) => {
  const response = await fetch('http://localhost:8000/query', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      question: test.question,
      language: test.language
    })
  });
  const data = await response.json();
  console.log(`${test.language}:`, data.answer);
});
```

---

## 🚀 Performance Tips

1. **Debounce voice input** to avoid multiple requests
2. **Show loading indicators** during translation
3. **Cache responses** for identical queries
4. **Lazy load audio** - only generate when user clicks "Play"
5. **Compress audio** if using backend TTS
6. **Use connection pooling** for API calls

---

## 📞 Support & Questions

- Backend API runs on: `http://localhost:8000`
- API Docs: `http://localhost:8000/docs`
- Alternative Docs: `http://localhost:8000/redoc`

**Important:** Make sure backend is running before testing frontend!

```bash
# Start backend
python app.py
```

---

## 🎉 Summary

**Your React app workflow:**

1. User selects language → Store in state
2. User types/speaks → Send to backend with language code
3. Backend translates → Queries RAG → Translates back
4. Display response → Optionally play audio
5. UI elements → Use i18next for localization

**Backend handles:** Translation, RAG processing, Audio generation  
**Frontend handles:** UI, language selection, display, browser TTS/STT

This separation ensures clean architecture and easy maintenance!
