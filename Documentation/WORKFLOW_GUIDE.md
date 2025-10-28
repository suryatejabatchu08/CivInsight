# Government Schemes RAG API - Workflow Guide

## 📋 Project Structure

```
likhitha new/
├── setup_db.py          # ONE-TIME: Create vector database
├── app.py               # MAIN: FastAPI server (run every time)
├── test_api.py          # TEST: Test the API endpoints
├── updated_data.csv     # DATA: 3400+ government schemes
├── chroma_db/           # DATABASE: Vector database (auto-generated)
├── .env                 # CONFIG: API keys
└── requirements.txt     # DEPENDENCIES
```

## 🔄 Complete Workflow

### FIRST TIME SETUP (Do Once)

1. **Install dependencies:**
   ```bash
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. **Set up environment:**
   - Ensure `.env` has your `GROQ_API_KEY`

3. **Create vector database:**
   ```bash
   python setup_db.py
   ```
   ⏱️ Takes 2-5 minutes
   📦 Creates `./chroma_db/` folder with all embeddings

---

### DAILY USAGE (Every Time)

1. **Start the API server:**
   ```bash
   python app.py
   ```
   ⚡ Starts in **seconds** (loads pre-built database)

2. **Test the API:**
   - Browser: http://127.0.0.1:8000/docs
   - Script: `python test_api.py`

---

### UPDATING DATA (When Needed)

If you get new scheme data:

1. **Replace the CSV:**
   - Update `updated_data.csv` with new data

2. **Rebuild database:**
   ```bash
   # Delete old database
   rm -r chroma_db/
   
   # Create new database
   python setup_db.py
   ```

3. **Restart API:**
   ```bash
   python app.py
   ```

---

## 🎯 Two-File System Explained

### Why Separate Files?

| File | Purpose | When to Run | Time |
|------|---------|-------------|------|
| `setup_db.py` | Create vector DB | Once / when data updates | 2-5 min |
| `app.py` | Run API server | Every time you test | 5-10 sec |

### Old vs New Approach

**❌ OLD (Single File):**
```
Run app.py → Load CSV → Chunk data → Create embeddings → Start API
⏱️ Takes 2-5 minutes EVERY TIME
```

**✅ NEW (Two Files):**
```
SETUP (once):
Run setup_db.py → Load CSV → Chunk data → Create embeddings → Save to disk
⏱️ Takes 2-5 minutes ONE TIME

DAILY (every time):
Run app.py → Load pre-built database → Start API
⚡ Takes 5-10 seconds
```

---

## 📊 File Purposes

### setup_db.py
- Reads `updated_data.csv`
- Converts 3400 schemes into text documents
- Splits into chunks (~12,000-15,000 pieces)
- Creates embeddings using HuggingFace model
- Saves to `./chroma_db/` (persisted to disk)

### app.py
- Loads existing database from `./chroma_db/`
- Initializes Groq LLM
- Sets up FastAPI endpoints
- Handles queries by searching vector DB + generating answers

### test_api.py
- Tests all API endpoints
- Shows example usage
- Validates the system works

---

## 🚨 Common Scenarios

### Scenario 1: Fresh Start
```bash
python setup_db.py    # Create database
python app.py         # Start server
```

### Scenario 2: Server Restart
```bash
# Ctrl+C to stop
python app.py         # Just restart (database already exists)
```

### Scenario 3: Data Update
```bash
rm -r chroma_db/      # Delete old database
python setup_db.py    # Rebuild with new data
python app.py         # Start server
```

### Scenario 4: Code Changes (app.py only)
```bash
# Ctrl+C to stop
python app.py         # Restart (no need to rebuild database)
```

### Scenario 5: Missing Database
```bash
# If you see "Vector database not found" error:
python setup_db.py    # Create database
python app.py         # Start server
```

---

## ✅ Advantages

1. **Faster Development** - Don't wait 5 minutes every time you restart
2. **Separate Concerns** - Data setup vs API logic
3. **Flexible Updates** - Update data independently of code
4. **Better Testing** - Quick restarts for testing API changes
5. **Production Ready** - Setup once, deploy, serve many requests

---

## 🎓 For Hackathon Presentation

**Highlight this optimization:**

> "We optimized our system by separating data ingestion from API serving. 
> The setup script creates the vector database once (2-5 minutes), 
> then the API server starts instantly (5 seconds), 
> making development faster and the system more production-ready."

---

## 📝 Quick Reference

```bash
# First time
python setup_db.py && python app.py

# Normal usage
python app.py

# After data update
rm -r chroma_db && python setup_db.py && python app.py

# Test
python test_api.py
```
