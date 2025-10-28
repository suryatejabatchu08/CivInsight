# 🔊 Audio On-Demand Implementation Guide

## Important Update: Audio Generation

**Audio is NO LONGER generated automatically with every query.**

Instead, audio is generated **ONLY when the user clicks the "Play Audio" / Speaker button** on the UI.

---

## 🎯 Why This Change?

### Benefits:
1. ✅ **Faster Response Times** - Query endpoint responds immediately
2. ✅ **Reduced Server Load** - Audio only generated when needed
3. ✅ **Better User Experience** - User controls when to hear audio
4. ✅ **Bandwidth Savings** - No unnecessary audio data transfer
5. ✅ **User Choice** - Some users prefer reading, others prefer listening

---

## 🔄 Updated API Flow

### Old Flow (Automatic Audio):
```
User Query → Backend → Translation → RAG → Translation → Audio Generation → Response
                                                          (Always happens, slow)
```

### New Flow (On-Demand Audio):
```
User Query → Backend → Translation → RAG → Translation → Response (Fast!)
                                                         
User Clicks Speaker → Backend → Audio Generation → Response (Only when needed)
```

---

## 📡 API Endpoints

### 1. Query Endpoint (No Audio)

**POST /query**

Returns translated answer WITHOUT audio.

```javascript
const response = await fetch('http://localhost:8000/query', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    question: "స్కాలర్‌షిప్ గురించి చెప్పండి",
    language: "te",
    state: "Telangana"
  })
});

const data = await response.json();
// {
//   "answer": "తెలుగు లో సమాధానం...",
//   "sources": [...]
// }
// No audio field!
```

### 2. Generate Audio Endpoint (On-Demand)

**POST /generate-audio**

Generates audio ONLY when called (user clicks speaker button).

```javascript
const generateAudio = async (text, language) => {
  const response = await fetch('http://localhost:8000/generate-audio', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      text: text,
      language: language
    })
  });
  
  const data = await response.json();
  // {
  //   "audio": "base64_encoded_mp3_data"
  // }
  
  return data.audio;
};
```

---

## 🎨 Frontend Implementation

### Complete React Component Example

```jsx
import React, { useState } from 'react';

function SchemeQueryWithAudio() {
  const [language, setLanguage] = useState('en');
  const [question, setQuestion] = useState('');
  const [answer, setAnswer] = useState('');
  const [sources, setSources] = useState([]);
  const [loading, setLoading] = useState(false);
  const [audioLoading, setAudioLoading] = useState(false);

  // Step 1: Query for answer (fast, no audio)
  const handleQuery = async () => {
    setLoading(true);
    try {
      const response = await fetch('http://localhost:8000/query', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          question: question,
          language: language
        })
      });
      
      const data = await response.json();
      setAnswer(data.answer);
      setSources(data.sources);
    } catch (error) {
      console.error('Query failed:', error);
    } finally {
      setLoading(false);
    }
  };

  // Step 2: Generate and play audio (only when user clicks)
  const handlePlayAudio = async () => {
    if (!answer) return;
    
    setAudioLoading(true);
    try {
      const response = await fetch('http://localhost:8000/generate-audio', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          text: answer,
          language: language
        })
      });
      
      const data = await response.json();
      
      // Play the audio
      const audio = new Audio(`data:audio/mp3;base64,${data.audio}`);
      audio.play();
      
    } catch (error) {
      console.error('Audio generation failed:', error);
      alert('Failed to generate audio');
    } finally {
      setAudioLoading(false);
    }
  };

  // Alternative: Use browser TTS (faster, no backend call)
  const handlePlayBrowserTTS = () => {
    if (!answer) return;
    
    const utterance = new SpeechSynthesisUtterance(answer);
    utterance.lang = `${language}-IN`;
    window.speechSynthesis.speak(utterance);
  };

  return (
    <div className="scheme-query">
      {/* Language Selector */}
      <select value={language} onChange={(e) => setLanguage(e.target.value)}>
        <option value="en">English</option>
        <option value="hi">Hindi</option>
        <option value="te">Telugu</option>
        <option value="ta">Tamil</option>
      </select>

      {/* Question Input */}
      <textarea
        value={question}
        onChange={(e) => setQuestion(e.target.value)}
        placeholder="Ask your question..."
      />

      {/* Submit Button */}
      <button onClick={handleQuery} disabled={loading}>
        {loading ? 'Loading...' : 'Ask Question'}
      </button>

      {/* Answer Display */}
      {answer && (
        <div className="answer-section">
          <h3>Answer:</h3>
          <p>{answer}</p>

          {/* Audio Buttons - Only shown when answer exists */}
          <div className="audio-controls">
            {/* Option 1: Backend TTS (Better quality) */}
            <button 
              onClick={handlePlayAudio} 
              disabled={audioLoading}
              className="audio-btn"
            >
              {audioLoading ? '⏳ Generating...' : '🔊 Play Audio (Backend)'}
            </button>

            {/* Option 2: Browser TTS (Faster) */}
            <button 
              onClick={handlePlayBrowserTTS}
              className="audio-btn"
            >
              🔊 Play Audio (Browser)
            </button>
          </div>

          {/* Sources */}
          {sources.length > 0 && (
            <div className="sources">
              <h4>Sources:</h4>
              <ul>
                {sources.map((source, idx) => (
                  <li key={idx}>{source}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export default SchemeQueryWithAudio;
```

---

## 🎛️ Two Audio Options

### Option 1: Backend TTS (gTTS)

**Pros:**
- ✅ Better quality, more natural
- ✅ Consistent across all browsers
- ✅ Works offline after generation

**Cons:**
- ❌ Slower (needs backend call)
- ❌ Uses bandwidth
- ❌ Requires internet for generation

**When to use:** Production apps where quality matters

```javascript
const playBackendAudio = async (text, language) => {
  const response = await fetch('http://localhost:8000/generate-audio', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text, language })
  });
  
  const { audio } = await response.json();
  new Audio(`data:audio/mp3;base64,${audio}`).play();
};
```

### Option 2: Browser TTS (Web Speech API)

**Pros:**
- ✅ Instant (no network call)
- ✅ No bandwidth usage
- ✅ No backend processing

**Cons:**
- ❌ Quality varies by browser
- ❌ Some browsers don't support all languages
- ❌ Requires online for some browsers

**When to use:** Quick demos, prototypes, or as fallback

```javascript
const playBrowserTTS = (text, language) => {
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = `${language}-IN`;
  window.speechSynthesis.speak(utterance);
};
```

---

## 🎨 UI Design Examples

### Minimal Design
```jsx
{answer && (
  <div>
    <p>{answer}</p>
    <button onClick={playAudio}>🔊 Listen</button>
  </div>
)}
```

### With Loading State
```jsx
{answer && (
  <div>
    <p>{answer}</p>
    <button onClick={playAudio} disabled={audioLoading}>
      {audioLoading ? '⏳ Generating audio...' : '🔊 Play Audio'}
    </button>
  </div>
)}
```

### Both Options
```jsx
{answer && (
  <div>
    <p>{answer}</p>
    <div className="audio-options">
      <button onClick={playBackendAudio}>
        🔊 High Quality
      </button>
      <button onClick={playBrowserTTS}>
        ⚡ Quick Play
      </button>
    </div>
  </div>
)}
```

### With Icons and Tooltips
```jsx
{answer && (
  <div>
    <p>{answer}</p>
    <Tooltip title="Generate audio from server">
      <IconButton onClick={playBackendAudio}>
        <VolumeUpIcon />
      </IconButton>
    </Tooltip>
    <Tooltip title="Quick browser voice">
      <IconButton onClick={playBrowserTTS}>
        <RecordVoiceOverIcon />
      </IconButton>
    </Tooltip>
  </div>
)}
```

---

## 📊 Performance Comparison

| Method | Response Time | Quality | Bandwidth | Offline |
|--------|---------------|---------|-----------|---------|
| Backend TTS | ~2-3 seconds | ⭐⭐⭐⭐⭐ | ~50-200 KB | ❌ |
| Browser TTS | Instant | ⭐⭐⭐ | 0 KB | ✅ (varies) |

---

## 🧪 Testing

### Test Backend Audio
```bash
curl -X POST http://localhost:8000/generate-audio \
  -H "Content-Type: application/json" \
  -d '{
    "text": "यह एक परीक्षण है",
    "language": "hi"
  }'
```

### Test in Browser Console
```javascript
// Test backend audio
fetch('http://localhost:8000/generate-audio', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    text: 'This is a test',
    language: 'en'
  })
})
.then(r => r.json())
.then(data => {
  const audio = new Audio(`data:audio/mp3;base64,${data.audio}`);
  audio.play();
});

// Test browser TTS
const utterance = new SpeechSynthesisUtterance('This is a test');
utterance.lang = 'en-IN';
speechSynthesis.speak(utterance);
```

---

## 🚀 Best Practices

### 1. Show Loading States
```jsx
<button disabled={audioLoading}>
  {audioLoading ? 'Generating...' : 'Play Audio'}
</button>
```

### 2. Error Handling
```javascript
try {
  const audio = await generateAudio(text, language);
  playAudio(audio);
} catch (error) {
  alert('Audio generation failed. Try browser voice instead.');
  playBrowserTTS(text, language);
}
```

### 3. Cache Audio
```javascript
const audioCache = {};

const getCachedAudio = async (text, language) => {
  const key = `${language}:${text.substring(0, 50)}`;
  
  if (audioCache[key]) {
    return audioCache[key];
  }
  
  const audio = await generateAudio(text, language);
  audioCache[key] = audio;
  return audio;
};
```

### 4. Provide Both Options
```jsx
// Let users choose their preference
const [audioMethod, setAudioMethod] = useState('browser'); // or 'backend'

<select value={audioMethod} onChange={e => setAudioMethod(e.target.value)}>
  <option value="browser">Quick Play (Browser)</option>
  <option value="backend">High Quality (Server)</option>
</select>
```

---

## ✅ Summary

### What Changed:
- ❌ **Old:** Audio generated automatically with every query
- ✅ **New:** Audio generated only when user clicks speaker button

### Benefits:
1. Faster query responses
2. Reduced server load
3. Better user control
4. Bandwidth savings

### Implementation:
1. Query endpoint returns answer (no audio)
2. Separate endpoint generates audio on-demand
3. User clicks speaker button to hear audio
4. Choose between backend TTS or browser TTS

### For React Team:
- Display answer immediately
- Add speaker button next to answer
- Call `/generate-audio` when button clicked
- Play audio or use browser TTS

**This gives users complete control over when they want to hear the audio!** 🎉
