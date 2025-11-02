# Conversation Memory Guide

## Overview
The chatbot now includes **conversation memory** that allows it to remember previous interactions within a session. This enables context-aware, multi-turn conversations.

---

## How It Works

### Session-Based Memory
- Each conversation has a unique `session_id`
- The bot remembers all questions and answers within that session
- Multiple users can have independent conversations simultaneously
- Default session: `"default"`

### Memory Retention
- Memory persists for the lifetime of the server
- When server restarts, all memory is cleared
- Each session maintains its own independent history

---

## API Usage

### 1. Query with Memory (Default)

**Endpoint:** `POST /query`

**Request:**
```json
{
  "question": "What schemes are available for students?",
  "language": "en",
  "state": null,
  "session_id": "user123"
}
```

**Response:**
```json
{
  "answer": "There are several schemes...",
  "sources": [...],
  "session_id": "user123"
}
```

### 2. Follow-up Questions

The bot will remember previous context:

**First Question:**
```json
{
  "question": "What schemes are available for girl students in 9th class?",
  "session_id": "user123"
}
```

**Follow-up Question:**
```json
{
  "question": "What documents do I need for these?",
  "session_id": "user123"
}
```

The bot will understand "these" refers to the schemes mentioned earlier!

### 3. Clear Memory

**Endpoint:** `POST /clear-memory?session_id=user123`

Clears conversation history for a specific session to start fresh.

**Response:**
```json
{
  "message": "Conversation memory cleared for session: user123",
  "session_id": "user123"
}
```

---

## Use Cases

### Example 1: Multi-Turn Conversation

```python
import requests

BASE_URL = "http://127.0.0.1:7860"
session_id = "user_alice"

# Question 1
response1 = requests.post(f"{BASE_URL}/query", json={
    "question": "What scholarships are available for SC students?",
    "session_id": session_id
})
print(response1.json()["answer"])

# Question 2 (bot remembers context)
response2 = requests.post(f"{BASE_URL}/query", json={
    "question": "What are the eligibility criteria?",
    "session_id": session_id
})
print(response2.json()["answer"])

# Question 3 (bot remembers all previous context)
response3 = requests.post(f"{BASE_URL}/query", json={
    "question": "How do I apply for the first one?",
    "session_id": session_id
})
print(response3.json()["answer"])
```

### Example 2: Multiple Users

```python
# User 1
requests.post(f"{BASE_URL}/query", json={
    "question": "Tell me about Beti Bachao Beti Padhao",
    "session_id": "user1"
})

# User 2 (independent conversation)
requests.post(f"{BASE_URL}/query", json={
    "question": "What are schemes for farmers?",
    "session_id": "user2"
})

# User 1 follow-up (remembers their context)
requests.post(f"{BASE_URL}/query", json={
    "question": "What are the benefits?",
    "session_id": "user1"
})
```

### Example 3: Clear and Restart

```python
# Clear memory
requests.post(f"{BASE_URL}/clear-memory?session_id=user1")

# Start fresh conversation
requests.post(f"{BASE_URL}/query", json={
    "question": "What schemes are for women entrepreneurs?",
    "session_id": "user1"
})
```

---

## Frontend Integration

### React Example

```javascript
import { useState } from 'react';

function ChatBot() {
  const [sessionId] = useState(() => `session_${Date.now()}`);
  const [messages, setMessages] = useState([]);

  const sendMessage = async (question) => {
    const response = await fetch('http://127.0.0.1:7860/query', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        question,
        session_id: sessionId,
        language: 'en'
      })
    });

    const data = await response.json();
    setMessages([...messages, {
      question,
      answer: data.answer
    }]);
  };

  const clearMemory = async () => {
    await fetch(`http://127.0.0.1:7860/clear-memory?session_id=${sessionId}`, {
      method: 'POST'
    });
    setMessages([]);
  };

  return (
    <div>
      {/* Chat UI */}
      <button onClick={clearMemory}>Clear Chat</button>
    </div>
  );
}
```

### Session ID Strategies

**Option 1: User-based (Logged in)**
```javascript
const sessionId = `user_${userId}`;
```

**Option 2: Browser-based (Anonymous)**
```javascript
const sessionId = localStorage.getItem('sessionId') || 
  `session_${Date.now()}`;
localStorage.setItem('sessionId', sessionId);
```

**Option 3: Tab-based (Multiple tabs)**
```javascript
const sessionId = `tab_${Date.now()}_${Math.random()}`;
```

---

## Benefits of Conversation Memory

✅ **Context-Aware Responses**
- Bot understands follow-up questions
- No need to repeat information
- More natural conversations

✅ **Better User Experience**
- Ask "What documents?" instead of "What documents for Pre-Matric Scholarship?"
- Say "Tell me more" and bot knows what you're referring to

✅ **Efficient Queries**
- Shorter follow-up questions
- Less typing for users
- Faster interactions

---

## Examples of Context-Aware Conversations

### Example 1: Clarification Flow

**User:** "I'm a student in 11th class from SC category"
**Bot:** "Great! There are several schemes for SC students in 11th class..."

**User:** "Which one has the highest benefit?"
**Bot:** *(remembers the schemes mentioned)* "Among those, the Post-Matric Scholarship offers..."

**User:** "What documents do I need?"
**Bot:** *(knows which scheme)* "For the Post-Matric Scholarship, you need..."

### Example 2: Comparison Flow

**User:** "Compare schemes for girl child education"
**Bot:** "Here are three major schemes: Beti Bachao Beti Padhao, Sukanya Samriddhi Yojana..."

**User:** "Which is better for a 10-year-old?"
**Bot:** *(remembers the schemes)* "For a 10-year-old, Sukanya Samriddhi Yojana would be ideal..."

**User:** "How to apply?"
**Bot:** *(knows context)* "To apply for Sukanya Samriddhi Yojana..."

### Example 3: Multilingual Context

**User (Hindi):** "छात्रवृत्ति के बारे में बताएं"
**Bot (Hindi):** "यहाँ कई छात्रवृत्ति योजनाएं हैं..."

**User (Hindi):** "पहली योजना के लिए पात्रता क्या है?"
**Bot (Hindi):** *(remembers schemes in Hindi)* "पहली योजना Pre-Matric Scholarship के लिए..."

---

## Important Notes

⚠️ **Session Management**
- Use unique session IDs for each user
- Don't share session IDs between users
- Clear memory when user logs out or closes chat

⚠️ **Memory Limitations**
- Very long conversations may slow down
- Consider clearing memory after 20-30 exchanges
- Memory is stored in RAM (cleared on server restart)

⚠️ **Privacy**
- Session memory is temporary
- No conversation data is permanently stored
- Clear sensitive conversations promptly

---

## Testing Memory

Run the test script:

```bash
python test_memory.py
```

Or test manually:

```bash
# Query 1
curl -X POST http://127.0.0.1:7860/query \
  -H "Content-Type: application/json" \
  -d '{
    "question": "What schemes are for students?",
    "session_id": "test123"
  }'

# Query 2 (follow-up)
curl -X POST http://127.0.0.1:7860/query \
  -H "Content-Type: application/json" \
  -d '{
    "question": "What are the eligibility criteria?",
    "session_id": "test123"
  }'

# Clear memory
curl -X POST "http://127.0.0.1:7860/clear-memory?session_id=test123"
```

---

## Troubleshooting

**Problem:** Bot doesn't remember previous context
**Solution:** Ensure you're using the same `session_id` for all queries in a conversation

**Problem:** Responses are too slow
**Solution:** Clear memory periodically or use shorter conversations

**Problem:** Getting answers from other users' conversations
**Solution:** Use unique session IDs for each user/conversation

---

## Best Practices

1. **Generate unique session IDs** - Use timestamps, user IDs, or UUIDs
2. **Clear memory when done** - Call `/clear-memory` when user finishes conversation
3. **Show conversation history** - Display previous Q&A to users
4. **Limit conversation length** - Clear after 15-20 exchanges
5. **Handle errors gracefully** - Retry with new session if memory errors occur

---

## Advanced: Session ID Patterns

```javascript
// Pattern 1: User ID based
const sessionId = `user_${userId}`;

// Pattern 2: Date-based
const sessionId = `${userId}_${new Date().toISOString().split('T')[0]}`;

// Pattern 3: UUID
import { v4 as uuidv4 } from 'uuid';
const sessionId = uuidv4();

// Pattern 4: Tab/Window based
const sessionId = sessionStorage.getItem('sessionId') || 
  `tab_${Date.now()}`;
sessionStorage.setItem('sessionId', sessionId);
```

---

## Summary

✅ Conversation memory is **automatically enabled**
✅ Use **session_id** to maintain context
✅ Call **/clear-memory** to start fresh
✅ Each user gets **independent conversations**
✅ Memory makes the chatbot **smarter and more natural**

Happy chatting! 🎉
