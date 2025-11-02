# Scheme Summary Endpoint Documentation

## Overview
The `/scheme-summary` endpoint provides a concise 2-3 line summary of government schemes, designed for UI quick view buttons.

## Endpoint Details

**URL:** `POST /scheme-summary`

**Purpose:** Generate brief summaries for users who want quick information without detailed responses.

---

## Request Format

```json
{
  "question": "What schemes are available for students?",
  "state": "Karnataka",  // Optional
  "language": "en"       // Optional, default: "en"
}
```

### Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `question` | string | Yes | The question about government schemes |
| `state` | string | No | Filter by Indian state |
| `language` | string | No | Language code (default: "en") |

---

## Response Format

```json
{
  "summary": "There are several scholarship schemes available for students in 9th class including Pre-Matric Scholarships for SC/ST/OBC students and National Means-cum-Merit Scholarship. These schemes provide financial assistance ranging from ₹20-40 per month based on gender and class.",
  "language": "en"
}
```

### Response Fields

| Field | Type | Description |
|-------|------|-------------|
| `summary` | string | Concise 2-3 line summary |
| `language` | string | Language code of the response |

---

## Key Features

1. **Concise Output:** Limited to 2-3 sentences maximum
2. **Quick Overview:** Focuses on:
   - Number of relevant schemes
   - Main categories/types
   - Quick eligibility overview
3. **Multilingual:** Supports all 13+ languages
4. **Fast Response:** Optimized for quick UI interactions

---

## Usage Examples

### Example 1: Basic Query (English)

```python
import requests

response = requests.post(
    "http://127.0.0.1:8000/scheme-summary",
    json={
        "question": "What schemes are available for girl child education?"
    }
)

print(response.json()["summary"])
```

**Response:**
```
There are multiple schemes for girl child education including Beti Bachao Beti Padhao and various scholarship programs. These schemes provide financial assistance, scholarships, and educational support for girls from class 1 to 12.
```

---

### Example 2: State-Specific (English)

```python
response = requests.post(
    "http://127.0.0.1:8000/scheme-summary",
    json={
        "question": "Construction worker benefits",
        "state": "Karnataka"
    }
)

print(response.json()["summary"])
```

**Response:**
```
Construction workers in Karnataka can access several welfare schemes including tool assistance, education support, and health insurance. Eligibility requires registration with the Building and Construction Workers Welfare Board.
```

---

### Example 3: Multilingual (Hindi)

```python
response = requests.post(
    "http://127.0.0.1:8000/scheme-summary",
    json={
        "question": "महिला उद्यमियों के लिए योजनाएं",
        "language": "hi"
    }
)

print(response.json()["summary"])
```

**Response (in Hindi):**
```
महिला उद्यमियों के लिए कई योजनाएं उपलब्ध हैं जिनमें ऋण सहायता, प्रशिक्षण और सब्सिडी शामिल है। ये योजनाएं छोटे और मध्यम व्यवसाय शुरू करने में मदद करती हैं।
```

---

### Example 4: Using cURL

```bash
curl -X POST http://127.0.0.1:8000/scheme-summary \
  -H "Content-Type: application/json" \
  -d '{
    "question": "What are the schemes for students?",
    "language": "en"
  }'
```

---

### Example 5: JavaScript/React

```javascript
const getSchemeSummary = async (question) => {
  const response = await fetch('http://127.0.0.1:8000/scheme-summary', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      question: question,
      language: 'en'
    })
  });

  const data = await response.json();
  return data.summary;
};

// Usage
const summary = await getSchemeSummary("What schemes are available for students?");
console.log(summary);
```

---

## UI Integration Example

### Scenario: Quick View Button

When a user clicks a "Quick Summary" button in your UI:

```javascript
// React Component Example
const QuickSummaryButton = ({ question }) => {
  const [summary, setSummary] = useState('');
  const [loading, setLoading] = useState(false);

  const handleClick = async () => {
    setLoading(true);
    
    const response = await fetch('http://127.0.0.1:8000/scheme-summary', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question })
    });
    
    const data = await response.json();
    setSummary(data.summary);
    setLoading(false);
  };

  return (
    <div>
      <button onClick={handleClick} disabled={loading}>
        {loading ? 'Loading...' : '📋 Quick Summary'}
      </button>
      {summary && (
        <div className="summary-box">
          <p>{summary}</p>
        </div>
      )}
    </div>
  );
};
```

---

## Comparison: `/query` vs `/scheme-summary`

| Feature | `/query` | `/scheme-summary` |
|---------|----------|-------------------|
| Response Length | Detailed (5-10+ sentences) | Brief (2-3 sentences) |
| Include Sources | Yes | No |
| Include Details | Full details, eligibility, benefits, how to apply | High-level overview only |
| Use Case | Full information request | Quick preview/overview |
| Response Time | Slower (~2-3 sec) | Faster (~1-2 sec) |
| UI Element | Main answer section | Tooltip, quick view, card preview |

---

## Error Handling

### Empty Question
```json
// Request
{
  "question": "",
  "language": "en"
}

// Response (400 Bad Request)
{
  "detail": "Question cannot be empty"
}
```

### Unsupported Language
```json
// Request
{
  "question": "What schemes are available?",
  "language": "xyz"
}

// Response (400 Bad Request)
{
  "detail": "Unsupported language. Supported: ['en', 'hi', 'te', 'ta', ...]"
}
```

### Server Error
```json
// Response (500 Internal Server Error)
{
  "detail": "Error generating summary: [error details]"
}
```

---

## Performance Notes

- **Response Time:** 1-2 seconds (faster than full query)
- **Token Usage:** Lower than full query (saves API costs)
- **Caching:** Consider implementing client-side caching for frequently asked questions

---

## Best Practices

1. **Use for Previews:** Perfect for card previews, tooltips, or quick view modals
2. **Combine with Full Query:** Show summary first, allow users to click for details
3. **Cache Results:** Cache summaries for common questions to reduce API calls
4. **Fallback:** If summary endpoint fails, fall back to full query
5. **Loading States:** Always show loading indicator while fetching

---

## Testing

Run the test script:
```bash
python test_api.py
```

The script includes tests for the scheme-summary endpoint with various questions and languages.

---

## Supported Languages

Same as the main `/query` endpoint:
- English (en)
- Hindi (hi)
- Telugu (te)
- Tamil (ta)
- Kannada (kn)
- Malayalam (ml)
- Bengali (bn)
- Marathi (mr)
- Gujarati (gu)
- Punjabi (pa)
- Odia (or)
- Urdu (ur)
- Assamese (as)

---

## Future Enhancements

Potential improvements for the summary endpoint:
- Add response caching
- Include scheme count in response
- Add confidence score
- Support for batch summary requests
- Include top 1-2 scheme names in summary
