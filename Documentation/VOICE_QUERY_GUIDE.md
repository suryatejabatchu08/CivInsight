# 🎤 Voice Query Implementation Guide

## Complete Voice-to-Answer Flow

This guide explains how to implement voice input functionality that works seamlessly with the backend translation and RAG system.

---

## 🔄 Complete Flow

```
User speaks in their language (Hindi/Telugu/Tamil/etc.)
              ↓
    [Browser captures audio]
              ↓
    [Send audio to backend]
              ↓
[Backend: Speech-to-Text] - Converts to text in user's language
              ↓
[Backend: Translate to English]
              ↓
[Backend: RAG Processing] - Query schemes in English
              ↓
[Backend: Translate to User's Language]
              ↓
    [Return translated answer]
              ↓
[Frontend: Display answer in user's language]
              ↓
[Optional: User clicks speaker → Play audio]
```

---

## 🎯 Two Implementation Options

### **Option 1: Complete Backend Processing (Recommended)**
Uses the `/voice-query` endpoint which handles everything in one call.

### **Option 2: Separate Steps**
1. Use browser's Web Speech API for speech-to-text
2. Send text to `/query` endpoint
3. Display result

---

## 📡 API Endpoints

### 1. `/voice-query` - Complete Flow (RECOMMENDED)

**Purpose:** Handle everything from voice audio to translated answer in one call.

**Request:**
```javascript
const formData = new FormData();
formData.append('audio', audioBlob, 'recording.wav');
formData.append('language', 'te'); // Telugu
formData.append('state', 'Telangana'); // Optional

const response = await fetch('http://localhost:7860/voice-query', {
  method: 'POST',
  body: formData
});

const data = await response.json();
```

**Response:**
```json
{
  "transcribed_text": "స్కాలర్‌షిప్ గురించి చెప్పండి",
  "english_translation": "Tell me about scholarships",
  "answer": "తెలంగాణలో అందుబాటులో ఉన్న స్కాలర్‌షిప్‌లు...",
  "sources": ["Source 1...", "Source 2...", "Source 3..."]
}
```

### 2. `/voice-to-text` - Speech-to-Text Only

**Purpose:** Just convert voice to text (if you want more control).

**Request:**
```javascript
const formData = new FormData();
formData.append('audio', audioBlob, 'recording.wav');
formData.append('language', 'hi'); // Hindi

const response = await fetch('http://localhost:7860/voice-to-text', {
  method: 'POST',
  body: formData
});

const data = await response.json();
// { "transcribed_text": "मुझे छात्रवृत्ति चाहिए", "language": "hi", ... }
```

---

## 🎨 React Frontend Implementation

### Complete Component with Voice Input

```jsx
import React, { useState, useRef } from 'react';

function VoiceSchemeQuery() {
  const [language, setLanguage] = useState('en');
  const [state, setState] = useState(null);
  const [isRecording, setIsRecording] = useState(false);
  const [transcribedText, setTranscribedText] = useState('');
  const [answer, setAnswer] = useState('');
  const [sources, setSources] = useState([]);
  const [loading, setLoading] = useState(false);
  const [audioLoading, setAudioLoading] = useState(false);
  
  const mediaRecorderRef = useRef(null);
  const audioChunksRef = useRef([]);

  // Start recording
  const startRecording = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      
      mediaRecorderRef.current = new MediaRecorder(stream);
      audioChunksRef.current = [];

      mediaRecorderRef.current.ondataavailable = (event) => {
        audioChunksRef.current.push(event.data);
      };

      mediaRecorderRef.current.onstop = async () => {
        const audioBlob = new Blob(audioChunksRef.current, { type: 'audio/wav' });
        await processVoiceQuery(audioBlob);
        
        // Stop all tracks
        stream.getTracks().forEach(track => track.stop());
      };

      mediaRecorderRef.current.start();
      setIsRecording(true);
      console.log('Recording started...');
    } catch (error) {
      console.error('Error accessing microphone:', error);
      alert('Could not access microphone. Please check permissions.');
    }
  };

  // Stop recording
  const stopRecording = () => {
    if (mediaRecorderRef.current && isRecording) {
      mediaRecorderRef.current.stop();
      setIsRecording(false);
      console.log('Recording stopped...');
    }
  };

  // Process voice query
  const processVoiceQuery = async (audioBlob) => {
    setLoading(true);
    
    try {
      // Create FormData
      const formData = new FormData();
      formData.append('audio', audioBlob, 'recording.wav');
      formData.append('language', language);
      if (state) {
        formData.append('state', state);
      }

      // Send to backend
      const response = await fetch('http://localhost:7860/voice-query', {
        method: 'POST',
        body: formData
      });

      if (!response.ok) {
        throw new Error('Voice query failed');
      }

      const data = await response.json();
      
      // Update UI
      setTranscribedText(data.transcribed_text);
      setAnswer(data.answer);
      setSources(data.sources);
      
      console.log('You said:', data.transcribed_text);
      console.log('English:', data.english_translation);
      console.log('Answer:', data.answer);
      
    } catch (error) {
      console.error('Error processing voice query:', error);
      alert('Failed to process voice query. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  // Play audio response
  const playAudioResponse = async () => {
    if (!answer) return;
    
    setAudioLoading(true);
    
    try {
      const response = await fetch('http://localhost:7860/generate-audio', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          text: answer,
          language: language
        })
      });

      const data = await response.json();
      const audio = new Audio(`data:audio/mp3;base64,${data.audio}`);
      audio.play();
    } catch (error) {
      console.error('Error playing audio:', error);
    } finally {
      setAudioLoading(false);
    }
  };

  return (
    <div className="voice-scheme-query">
      <h2>🎤 Voice Query for Government Schemes</h2>

      {/* Language Selector */}
      <div className="language-selector">
        <label>Select Language:</label>
        <select value={language} onChange={(e) => setLanguage(e.target.value)}>
          <option value="en">English</option>
          <option value="hi">Hindi (हिंदी)</option>
          <option value="te">Telugu (తెలుగు)</option>
          <option value="ta">Tamil (தமிழ்)</option>
          <option value="ml">Malayalam (മലയാളം)</option>
          <option value="kn">Kannada (ಕನ್ನಡ)</option>
          <option value="bn">Bengali (বাংলা)</option>
          <option value="mr">Marathi (मराठी)</option>
          <option value="gu">Gujarati (ગુજરાતી)</option>
        </select>
      </div>

      {/* State Selector */}
      <div className="state-selector">
        <label>Select State (Optional):</label>
        <select value={state || ''} onChange={(e) => setState(e.target.value || null)}>
          <option value="">All States</option>
          <option value="Telangana">Telangana</option>
          <option value="Andhra Pradesh">Andhra Pradesh</option>
          <option value="Karnataka">Karnataka</option>
          <option value="Tamil Nadu">Tamil Nadu</option>
          {/* Add more states */}
        </select>
      </div>

      {/* Voice Recording Button */}
      <div className="voice-controls">
        {!isRecording ? (
          <button 
            onClick={startRecording}
            className="record-btn"
            disabled={loading}
          >
            🎤 Start Recording
          </button>
        ) : (
          <button 
            onClick={stopRecording}
            className="stop-btn recording-animation"
          >
            ⏹️ Stop Recording
          </button>
        )}
        
        {loading && <p>Processing your query...</p>}
      </div>

      {/* Transcribed Text */}
      {transcribedText && (
        <div className="transcribed-section">
          <h3>You said:</h3>
          <p className="transcribed-text">{transcribedText}</p>
        </div>
      )}

      {/* Answer Section */}
      {answer && (
        <div className="answer-section">
          <h3>Answer:</h3>
          <div className="answer-text">{answer}</div>
          
          {/* Audio Playback Button */}
          <button 
            onClick={playAudioResponse}
            disabled={audioLoading}
            className="audio-btn"
          >
            {audioLoading ? '⏳ Generating...' : '🔊 Listen to Answer'}
          </button>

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

export default VoiceSchemeQuery;
```

---

## 🎨 CSS Styling

```css
.voice-scheme-query {
  max-width: 800px;
  margin: 0 auto;
  padding: 20px;
}

.language-selector,
.state-selector {
  margin: 15px 0;
}

.language-selector select,
.state-selector select {
  width: 100%;
  padding: 10px;
  font-size: 16px;
  border: 1px solid #ddd;
  border-radius: 5px;
}

.voice-controls {
  text-align: center;
  margin: 30px 0;
}

.record-btn,
.stop-btn {
  padding: 15px 30px;
  font-size: 18px;
  border: none;
  border-radius: 50px;
  cursor: pointer;
  transition: all 0.3s;
}

.record-btn {
  background: #4CAF50;
  color: white;
}

.record-btn:hover {
  background: #45a049;
}

.stop-btn {
  background: #f44336;
  color: white;
  animation: pulse 1s infinite;
}

@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.7; }
}

.transcribed-section {
  background: #f0f0f0;
  padding: 15px;
  border-radius: 10px;
  margin: 20px 0;
}

.transcribed-text {
  font-size: 18px;
  font-weight: 500;
  color: #333;
}

.answer-section {
  background: #e3f2fd;
  padding: 20px;
  border-radius: 10px;
  margin: 20px 0;
}

.answer-text {
  font-size: 16px;
  line-height: 1.6;
  margin: 15px 0;
  white-space: pre-wrap;
}

.audio-btn {
  padding: 10px 20px;
  font-size: 16px;
  background: #2196F3;
  color: white;
  border: none;
  border-radius: 5px;
  cursor: pointer;
  margin: 10px 0;
}

.audio-btn:hover {
  background: #0b7dda;
}

.sources {
  margin-top: 20px;
  padding-top: 15px;
  border-top: 1px solid #ddd;
}

.sources ul {
  list-style-type: none;
  padding: 0;
}

.sources li {
  padding: 8px;
  margin: 5px 0;
  background: white;
  border-radius: 5px;
  font-size: 14px;
}
```

---

## 🧪 Testing the Voice Feature

### Using cURL (for testing backend)

```bash
# Test with an audio file
curl -X POST http://localhost:7860/voice-query \
  -F "audio=@test_audio.wav" \
  -F "language=hi" \
  -F "state=Maharashtra"
```

### Browser Console Test

```javascript
// Test voice recording in browser console
navigator.mediaDevices.getUserMedia({ audio: true })
  .then(stream => {
    const mediaRecorder = new MediaRecorder(stream);
    const chunks = [];
    
    mediaRecorder.ondataavailable = e => chunks.push(e.data);
    
    mediaRecorder.onstop = async () => {
      const blob = new Blob(chunks, { type: 'audio/wav' });
      
      const formData = new FormData();
      formData.append('audio', blob, 'test.wav');
      formData.append('language', 'en');
      
      const response = await fetch('http://localhost:7860/voice-query', {
        method: 'POST',
        body: formData
      });
      
      const data = await response.json();
      console.log('Result:', data);
      
      stream.getTracks().forEach(track => track.stop());
    };
    
    mediaRecorder.start();
    console.log('Recording... Speak now!');
    
    setTimeout(() => {
      mediaRecorder.stop();
      console.log('Recording stopped');
    }, 5000); // Record for 5 seconds
  });
```

---

## 📱 Mobile Considerations

### iOS Safari
- Requires user interaction to start recording
- May need `playsinline` attribute for audio playback

### Android Chrome
- Works well with MediaRecorder API
- May need microphone permissions

### Example Mobile-Friendly Button

```jsx
<button 
  onClick={isRecording ? stopRecording : startRecording}
  className={`voice-btn ${isRecording ? 'recording' : ''}`}
>
  {isRecording ? (
    <>
      <span className="pulse-icon">🔴</span>
      <span>Stop Recording</span>
    </>
  ) : (
    <>
      <span>🎤</span>
      <span>Tap to Speak</span>
    </>
  )}
</button>
```

---

## ⚡ Performance Tips

### 1. Audio Format
```javascript
// Use WAV for better compatibility
const mediaRecorder = new MediaRecorder(stream, {
  mimeType: 'audio/webm' // or 'audio/wav' if supported
});
```

### 2. Error Handling
```javascript
try {
  const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
  // ... recording logic
} catch (error) {
  if (error.name === 'NotAllowedError') {
    alert('Microphone access denied. Please allow microphone in browser settings.');
  } else if (error.name === 'NotFoundError') {
    alert('No microphone found. Please connect a microphone.');
  } else {
    alert('Error accessing microphone: ' + error.message);
  }
}
```

### 3. Loading States
```jsx
{loading && (
  <div className="loading-indicator">
    <div className="spinner"></div>
    <p>Processing your voice query...</p>
    <p className="sub-text">
      Converting speech → Translating → Searching schemes...
    </p>
  </div>
)}
```

---

## 🔧 Troubleshooting

### Issue: "Could not understand the audio"
**Solution:**
- Speak clearly and closer to the microphone
- Reduce background noise
- Check if correct language is selected
- Try recording in a quieter environment

### Issue: Microphone not working
**Solution:**
- Check browser permissions (chrome://settings/content/microphone)
- Ensure HTTPS (or localhost) - required for getUserMedia
- Try different browser
- Check if microphone is working in other apps

### Issue: Audio quality poor
**Solution:**
- Use external microphone instead of built-in
- Adjust recording settings
- Ensure stable internet connection
- Try different audio format

---

## ✅ Complete Flow Summary

```
1. User selects language (e.g., Telugu)
2. User clicks "Start Recording" button
3. Browser requests microphone permission
4. User speaks: "స్కాలర్‌షిప్ గురించి చెప్పండి"
5. User clicks "Stop Recording"
6. Frontend sends audio to /voice-query
7. Backend:
   - Converts speech to text: "స్కాలర్‌షిప్ గురించి చెప్పండి"
   - Translates to English: "Tell me about scholarships"
   - Queries RAG system
   - Gets English answer
   - Translates back to Telugu
8. Frontend receives:
   - Transcribed text (Telugu)
   - English translation
   - Answer (Telugu)
   - Sources
9. Frontend displays answer
10. User can click speaker button to hear answer
```

---

## 🎯 Key Advantages

1. ✅ **User speaks in native language** - No English needed
2. ✅ **Automatic translation** - Backend handles everything
3. ✅ **RAG remains English-only** - Optimal performance
4. ✅ **Answer in user's language** - Seamless experience
5. ✅ **Optional audio playback** - User controls when to listen
6. ✅ **Works on mobile** - Responsive design
7. ✅ **No typing required** - Accessibility friendly

---

## 📚 Related Documentation

- **AUDIO_ON_DEMAND_GUIDE.md** - Audio generation details
- **MULTILINGUAL_INTEGRATION_GUIDE.md** - Translation architecture
- **API_DOCUMENTATION.md** - API reference

---

**Voice feature is now fully integrated! Users can speak in their language and get answers without typing!** 🎉
