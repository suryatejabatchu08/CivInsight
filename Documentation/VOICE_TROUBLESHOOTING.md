# 🔧 Voice Feature Troubleshooting Guide

## Common Issues and Solutions

### ❌ Error: 500 Internal Server Error on /voice-query

#### Problem: Audio format not supported
**Symptoms:**
- Browser sends WebM audio
- Backend expects WAV format
- Server crashes with 500 error

**Solution 1: Install FFmpeg (Recommended)**

FFmpeg is required to convert audio formats (WebM → WAV).

**Windows:**
```powershell
# Using Chocolatey
choco install ffmpeg

# OR download from: https://ffmpeg.org/download.html
# Add to PATH environment variable
```

**Mac:**
```bash
brew install ffmpeg
```

**Linux:**
```bash
sudo apt-get install ffmpeg
```

**Verify installation:**
```powershell
ffmpeg -version
```

**Solution 2: Use WAV format in browser (Limited)**

Some browsers don't support WAV recording. Chrome/Edge typically use WebM.

---

### ❌ Error: "Could not understand the audio"

**Causes:**
1. Background noise
2. Unclear speech
3. Wrong language selected
4. Audio too short/long

**Solutions:**
- Speak clearly and slowly
- Use external microphone
- Reduce background noise
- Select correct language
- Speak for 2-5 seconds

---

### ❌ Error: Microphone permission denied

**Solution:**
1. Browser settings → Permissions → Microphone
2. Allow access for localhost
3. Refresh page
4. Click record button again

---

### ❌ Error: Language not recognized correctly

**Issue:** Selected Malayalam but recognized as something else

**Solutions:**
1. **Check Language Code Mapping:**
   - Ensure `SPEECH_RECOGNITION_CODES` in `app.py` has correct BCP-47 codes
   - Malayalam: `ml-IN`
   - Hindi: `hi-IN`
   - Telugu: `te-IN`

2. **Speak clearly in the selected language**
   - Avoid mixing languages
   - Use standard pronunciation
   - Avoid heavy accents/dialects

3. **Test with English first**
   - If English works, issue is language-specific
   - Check if Google Speech Recognition supports your language variant

---

## Installation Checklist

### ✅ Step 1: Install Python Dependencies
```powershell
pip install -r requirements.txt
```

**Check installed:**
```powershell
python -c "import speech_recognition; import pydub; print('All packages installed!')"
```

### ✅ Step 2: Install FFmpeg
```powershell
# Verify FFmpeg is installed
ffmpeg -version
```

**If not installed:**
- Windows: Download from https://ffmpeg.org/download.html
- Add to PATH: System → Environment Variables → Path → Add FFmpeg bin folder

### ✅ Step 3: Test Audio Conversion
```python
from pydub import AudioSegment

# This should work without errors
audio = AudioSegment.from_file("test.webm")
audio.export("test.wav", format="wav")
print("Audio conversion works!")
```

### ✅ Step 4: Start Server
```powershell
python app.py
```

**Should see:**
```
INFO:     Application startup complete.
INFO:     Uvicorn running on http://localhost:7860
```

### ✅ Step 5: Test Voice Demo
1. Open `voice_demo.html` in browser
2. Allow microphone access
3. Select language (start with English)
4. Click "Start Recording"
5. Speak: "What scholarships are available?"
6. Click "Stop Recording"
7. Wait for response

---

## Debug Steps

### 1. Check Server Logs
Look for specific error messages:

**Error: "No module named 'pydub'"**
```powershell
pip install pydub
```

**Error: "FileNotFoundError: [WinError 2] The system cannot find the file specified"**
→ FFmpeg not installed or not in PATH

**Error: "Could not understand the audio"**
→ Speech recognition failed (try speaking more clearly)

**Error: "Speech recognition service error"**
→ Internet connection issue (Google Speech API requires internet)

### 2. Test Audio File Manually
Create a test WAV file and test:

```python
import speech_recognition as sr

recognizer = sr.Recognizer()
with sr.AudioFile("test.wav") as source:
    audio = recognizer.record(source)
    text = recognizer.recognize_google(audio, language="en-US")
    print(text)
```

### 3. Test Voice-to-Text Endpoint Only
```bash
curl -X POST http://localhost:7860/voice-to-text \
  -F "audio=@test.wav" \
  -F "language=en"
```

### 4. Check Browser Audio Format
Open browser console and check:
```javascript
// Check supported formats
console.log(MediaRecorder.isTypeSupported('audio/wav')); // Usually false
console.log(MediaRecorder.isTypeSupported('audio/webm')); // Usually true
console.log(MediaRecorder.isTypeSupported('audio/mp4')); // Varies
```

---

## Performance Optimization

### Reduce Latency
1. **Use shorter recordings:** 2-5 seconds optimal
2. **Select correct language:** Avoids misrecognition
3. **Reduce background noise:** Faster recognition
4. **Use wired internet:** More stable API calls

### Handle Timeouts
```python
# In app.py, add timeout to speech recognition
recognizer = sr.Recognizer()
recognizer.operation_timeout = 10  # 10 seconds max
```

---

## Alternative: Use Different Audio Library

If FFmpeg is not available, you can modify the backend to only accept WAV files:

### Option 1: Client-side WAV conversion
Use a JavaScript library like `recorder.js` to create WAV files in browser.

### Option 2: Simpler backend (WAV only)
Remove pydub conversion, require WAV:

```python
@staticmethod
def speech_to_text(audio_data: bytes, language: str) -> str:
    try:
        recognizer = sr.Recognizer()
        speech_lang = SPEECH_RECOGNITION_CODES.get(language, 'en-US')
        
        # Save as WAV directly
        with tempfile.NamedTemporaryFile(delete=False, suffix='.wav') as temp_audio:
            temp_audio.write(audio_data)
            temp_audio_path = temp_audio.name
        
        try:
            with sr.AudioFile(temp_audio_path) as source:
                recognizer.adjust_for_ambient_noise(source, duration=0.5)
                audio = recognizer.record(source)
            
            text = recognizer.recognize_google(audio, language=speech_lang)
            return text
            
        finally:
            if os.path.exists(temp_audio_path):
                os.remove(temp_audio_path)
                
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")
```

---

## Testing Different Languages

### Test Commands for Each Language

**English:**
```
"What scholarships are available for students?"
```

**Hindi:**
```
"छात्रों के लिए कौन सी छात्रवृत्ति उपलब्ध है?"
```

**Telugu:**
```
"విద్యార్థులకు ఏ స్కాలర్‌షిప్‌లు అందుబాటులో ఉన్నాయి?"
```

**Tamil:**
```
"மாணவர்களுக்கு என்ன உதவித்தொகை கிடைக்கிறது?"
```

**Malayalam:**
```
"വിദ്യാർത്ഥികൾക്ക് എന്തെല്ലാം സ്കോളർഷിപ്പുകൾ ലഭ്യമാണ്?"
```

---

## Quick Fix Summary

**Most Common Issue: Missing FFmpeg**

```powershell
# 1. Install FFmpeg
choco install ffmpeg

# 2. Restart terminal/PowerShell

# 3. Verify
ffmpeg -version

# 4. Restart server
python app.py

# 5. Test again
```

**Still Not Working?**

1. Check server logs for exact error
2. Test with English first
3. Try different browser (Chrome recommended)
4. Check microphone settings
5. Ensure internet connection (Google Speech API needs it)

---

## Contact & Support

If issues persist:
1. Check server terminal for detailed error messages
2. Test with `test_voice_query.py`
3. Try the simplified WAV-only approach above
4. Verify all dependencies are installed correctly
