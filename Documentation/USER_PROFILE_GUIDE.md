# User Profile & Personalized Recommendations Guide

## Overview

This guide explains how to implement and use the user profile system for personalized government scheme recommendations.

## Architecture

```
Frontend (React) → FastAPI Backend → SQLite Database → RAG System → Personalized Schemes
```

## Setup Instructions

### 1. Install Dependencies

```bash
pip install sqlalchemy
```

### 2. Initialize Database

The database will be automatically created when you first run the app. It will create a file `user_profiles.db` in your project root.

```bash
python database.py
```

### 3. Add Routes to Main App

Add the following to your `app.py`:

```python
# At the top with other imports
from profile_api import router as profile_router

# After creating the FastAPI app
app.include_router(profile_router)
```

## Database Schema

### UserProfile Table

| Field | Type | Description |
|-------|------|-------------|
| id | Integer | Primary key (auto-increment) |
| name | String | User's full name |
| age | Integer | Age in years |
| gender | String | Male/Female/Other |
| state | String | State of residence |
| district | String | District of residence |
| occupation | String | Current occupation |
| annual_income | Float | Annual income in ₹ |
| education_level | String | Highest education |
| caste_category | String | General/OBC/SC/ST |
| family_size | Integer | Number of family members |
| has_bpl_card | Boolean | BPL card status |
| has_disability | Boolean | Disability status |
| user_email | String | Optional email (unique) |
| created_at | DateTime | Profile creation time |
| updated_at | DateTime | Last update time |

## API Endpoints

### 1. Create Profile

**POST** `/profile/create`

```json
{
  "name": "John Doe",
  "age": 25,
  "gender": "Male",
  "state": "Telangana",
  "district": "Hyderabad",
  "occupation": "Student",
  "annual_income": 50000,
  "education_level": "Undergraduate",
  "caste_category": "General",
  "family_size": 4,
  "has_bpl_card": false,
  "has_disability": false,
  "user_email": "john@example.com"
}
```

**Response:**
```json
{
  "id": 1,
  "name": "John Doe",
  "age": 25,
  ...
}
```

### 2. Get Profile by ID

**GET** `/profile/get/{user_id}`

**Example:** `/profile/get/1`

### 3. Get Profile by Email

**GET** `/profile/get-by-email/{email}`

**Example:** `/profile/get-by-email/john@example.com`

### 4. Update Profile

**PUT** `/profile/update/{user_id}`

Send the same JSON structure as create (all fields required)

### 5. Delete Profile

**DELETE** `/profile/delete/{user_id}`

### 6. Get Personalized Recommendations

**POST** `/profile/recommendations`

```json
{
  "user_id": 1,
  "language": "en",
  "limit": 10
}
```

**Response:**
```json
{
  "user_id": 1,
  "user_name": "John Doe",
  "recommendations": "Based on your profile, here are relevant schemes...",
  "sources": ["Scheme 1 details...", "Scheme 2 details..."],
  "profile_summary": "User Profile: Age: 25...",
  "language": "en"
}
```

**Simplified GET:** `/profile/recommendations-simple/{user_id}?language=en`

## Frontend Integration

### Update CreateProfile.js

```javascript
const handleSubmit = async (e) => {
  e.preventDefault();
  
  try {
    const response = await fetch('http://localhost:7860/profile/create', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        name: formData.name,
        age: parseInt(formData.age),
        gender: formData.gender,
        state: formData.state,
        district: formData.district,
        occupation: formData.occupation,
        annual_income: parseFloat(formData.annualIncome),
        education_level: formData.educationLevel,
        caste_category: formData.casteCategory,
        family_size: parseInt(formData.familySize),
        has_bpl_card: formData.hasBPLCard,
        has_disability: formData.hasDisability,
        user_email: formData.email || null
      })
    });
    
    if (!response.ok) throw new Error('Failed to create profile');
    
    const data = await response.json();
    console.log('Profile created:', data);
    
    // Store user ID in localStorage for later use
    localStorage.setItem('userId', data.id);
    
    alert('Profile saved successfully!');
    
    // Navigate to recommendations page or show recommendations
    fetchRecommendations(data.id);
    
  } catch (error) {
    console.error('Error:', error);
    alert('Failed to save profile. Please try again.');
  }
};
```

### Fetch Personalized Recommendations

```javascript
const fetchRecommendations = async (userId) => {
  try {
    const response = await fetch(
      `http://localhost:7860/profile/recommendations-simple/${userId}?language=${language}`
    );
    
    if (!response.ok) throw new Error('Failed to fetch recommendations');
    
    const data = await response.json();
    console.log('Recommendations:', data);
    
    // Display recommendations in UI
    setRecommendations(data.recommendations);
    
  } catch (error) {
    console.error('Error:', error);
  }
};
```

### Create Recommendations Component

```javascript
'use client';
import { useState, useEffect } from 'react';
import ReactMarkdown from 'react-markdown';

export default function RecommendationsView({ userId, language }) {
  const [recommendations, setRecommendations] = useState(null);
  const [loading, setLoading] = useState(true);
  
  useEffect(() => {
    fetchRecommendations();
  }, [userId, language]);
  
  const fetchRecommendations = async () => {
    try {
      const res = await fetch(
        `http://localhost:7860/profile/recommendations-simple/${userId}?language=${language}`
      );
      const data = await res.json();
      setRecommendations(data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };
  
  if (loading) return <div>Loading recommendations...</div>;
  
  return (
    <div className="recommendations-container">
      <h2>Personalized Recommendations for {recommendations.user_name}</h2>
      
      <div className="profile-summary">
        <h3>Your Profile</h3>
        <pre>{recommendations.profile_summary}</pre>
      </div>
      
      <div className="schemes">
        <h3>Recommended Schemes</h3>
        <ReactMarkdown>{recommendations.recommendations}</ReactMarkdown>
      </div>
    </div>
  );
}
```

## How It Works

### 1. Profile Creation Flow

```
User fills form → Frontend sends POST to /profile/create → 
Backend saves to SQLite → Returns user ID → 
Frontend stores user ID in localStorage
```

### 2. Recommendation Generation Flow

```
User requests recommendations → 
Frontend sends user_id → 
Backend fetches profile from DB → 
Generates eligibility query → 
RAG system finds matching schemes → 
Returns personalized results
```

### 3. Eligibility Matching

The system automatically considers:
- ✅ User's state (prioritizes state schemes)
- ✅ Age group
- ✅ Gender
- ✅ Income level
- ✅ Education qualification
- ✅ Caste category
- ✅ BPL card status
- ✅ Disability status
- ✅ Occupation type
- ✅ Family size

## Best Practices

### 1. User Identification

**Option A: Email-based (Recommended)**
```javascript
// Save email when creating profile
user_email: "user@example.com"

// Retrieve profile later
fetch(`/profile/get-by-email/user@example.com`)
```

**Option B: ID-based**
```javascript
// Store user ID in localStorage
localStorage.setItem('userId', data.id);

// Retrieve profile later
const userId = localStorage.getItem('userId');
fetch(`/profile/get/${userId}`)
```

### 2. Update vs Create

Always check if profile exists before creating:

```javascript
const saveProfile = async () => {
  const userId = localStorage.getItem('userId');
  
  if (userId) {
    // Update existing
    await fetch(`/profile/update/${userId}`, {
      method: 'PUT',
      body: JSON.stringify(formData)
    });
  } else {
    // Create new
    const response = await fetch('/profile/create', {
      method: 'POST',
      body: JSON.stringify(formData)
    });
    const data = await response.json();
    localStorage.setItem('userId', data.id);
  }
};
```

### 3. Multilingual Support

Recommendations automatically translate based on language parameter:

```javascript
// Get recommendations in Telugu
fetch(`/profile/recommendations-simple/1?language=te`)

// Get recommendations in Hindi
fetch(`/profile/recommendations-simple/1?language=hi`)
```

## Database Management

### View All Profiles (SQL)

```python
from database import SessionLocal, get_all_profiles

db = SessionLocal()
profiles = get_all_profiles(db)
for profile in profiles:
    print(profile.to_dict())
```

### Backup Database

```bash
# SQLite database is a single file
cp user_profiles.db user_profiles_backup.db
```

### Reset Database

```bash
# Delete database file
rm user_profiles.db

# Recreate
python database.py
```

## Security Considerations

### For Production:

1. **Add Authentication**
   - Use JWT tokens
   - Implement user login system
   - Associate profiles with authenticated users

2. **Data Validation**
   - Validate all input fields
   - Sanitize user input
   - Add rate limiting

3. **Database Security**
   - Use PostgreSQL instead of SQLite
   - Encrypt sensitive data
   - Regular backups

4. **Privacy**
   - GDPR compliance
   - Data retention policies
   - User consent management

## Testing

### Test Profile Creation

```bash
curl -X POST http://localhost:7860/profile/create \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Test User",
    "age": 30,
    "gender": "Male",
    "state": "Karnataka",
    "district": "Bangalore",
    "occupation": "Employed",
    "annual_income": 500000,
    "education_level": "Postgraduate",
    "caste_category": "General",
    "family_size": 3,
    "has_bpl_card": false,
    "has_disability": false
  }'
```

### Test Recommendations

```bash
curl http://localhost:7860/profile/recommendations-simple/1?language=en
```

## Troubleshooting

### Issue: Database not found
**Solution:** Run `python database.py` to create database

### Issue: Profile already exists
**Solution:** Use update endpoint or delete existing profile first

### Issue: No recommendations
**Solution:** Check if RAG system is initialized and CSV data is loaded

### Issue: Import errors
**Solution:** Ensure `database.py` and `profile_api.py` are in same directory as `app.py`

## Next Steps

1. ✅ Install SQLAlchemy
2. ✅ Run database.py to create DB
3. ✅ Add profile routes to app.py
4. ✅ Update frontend CreateProfile.js
5. ✅ Create recommendations view component
6. ✅ Test profile creation
7. ✅ Test personalized recommendations

## Support

For issues or questions, check:
- Database models in `database.py`
- API routes in `profile_api.py`
- Integration guide in this document
