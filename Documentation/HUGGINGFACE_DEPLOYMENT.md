# 🤗 Hugging Face Deployment Guide

Complete guide for deploying the Government Schemes RAG Chatbot on Hugging Face Spaces.

## 📋 Table of Contents

- [Why Hugging Face Spaces?](#why-hugging-face-spaces)
- [Prerequisites](#prerequisites)
- [Deployment Methods](#deployment-methods)
- [Configuration](#configuration)
- [Environment Setup](#environment-setup)
- [Troubleshooting](#troubleshooting)
- [Model Selection](#model-selection)
- [Best Practices](#best-practices)

## 🎯 Why Hugging Face Spaces?

### **Advantages:**
- ✅ **Completely FREE** for public spaces
- ✅ **Easy deployment** with Git integration
- ✅ **Auto-scaling** and load balancing
- ✅ **Built-in GPU support** (with paid tier)
- ✅ **Direct model access** to HuggingFace models
- ✅ **Community visibility** for your project
- ✅ **Persistent storage** for vector database
- ✅ **Custom domains** available

### **Supported Frameworks:**
- Gradio ✅ (Recommended for this project)
- Streamlit ✅
- FastAPI ✅
- Docker ✅

## 📋 Prerequisites

1. **Hugging Face Account**
   - Sign up at https://huggingface.co/join
   - Free account is sufficient

2. **API Keys Required:**
   - Groq API Key (FREE) - https://console.groq.com/
   - Optional: HuggingFace Token (for private models)

3. **Git Installed** (for CLI deployment)
   - Download from https://git-scm.com/

## 🚀 Deployment Methods

### Method 1: Direct Upload (Easiest)

#### Step 1: Create a New Space

1. Go to https://huggingface.co/new-space
2. Fill in the details:
   - **Space name**: `government-schemes-chatbot`
   - **License**: MIT
   - **SDK**: Choose **Gradio**
   - **Python version**: 3.11
   - **Visibility**: Public (FREE) or Private (Paid)

#### Step 2: Configure Requirements

Create `requirements.txt` in your space:

```txt
langchain==0.3.7
langchain-community==0.3.7
langchain-groq==0.2.1
chromadb==0.5.20
sentence-transformers==3.3.1
fastapi==0.115.5
uvicorn==0.32.1
python-dotenv==1.0.1
requests==2.32.3
deep-translator==1.11.4
gtts==2.5.4
pydantic==2.10.3
pydantic-settings==2.6.1
gradio==4.44.0
```

#### Step 3: Create Space Configuration

Create `README.md` in your space root:

```markdown
---
title: Government Schemes RAG Chatbot
emoji: 🇮🇳
colorFrom: blue
colorTo: green
sdk: gradio
sdk_version: 4.44.0
app_file: app.py
pinned: false
license: mit
python_version: 3.11
---

# Government Schemes RAG Chatbot

A multilingual RAG chatbot to help citizens discover government schemes.
```

#### Step 4: Upload Files

Upload these files to your space:
- `app.py` (main application)
- `fetch_schemes.py` (data management)
- `requirements.txt`
- `.env` (add secrets via Space settings)

#### Step 5: Configure Secrets

In your Space settings (⚙️ Settings → Repository secrets):
- Click "New secret"
- Name: `GROQ_API_KEY`
- Value: Your Groq API key
- Save

### Method 2: Git Deployment (Recommended)

#### Step 1: Clone Your Space Repository

```powershell
# Clone your new space
git clone https://huggingface.co/spaces/YOUR_USERNAME/government-schemes-chatbot
cd government-schemes-chatbot

# Configure Git LFS (for large files)
git lfs install
```

#### Step 2: Copy Project Files

```powershell
# Copy all necessary files
cp path/to/your/app.py .
cp path/to/your/fetch_schemes.py .
cp path/to/your/requirements.txt .
```

#### Step 3: Create Space README

Create `README.md`:

```yaml
---
title: Government Schemes Chatbot
emoji: 🇮🇳
colorFrom: blue
colorTo: green
sdk: gradio
sdk_version: 4.44.0
app_file: app.py
pinned: false
license: mit
---
```

#### Step 4: Commit and Push

```powershell
git add .
git commit -m "Initial deployment"
git push
```

#### Step 5: Add Secrets

1. Go to your Space settings
2. Add `GROQ_API_KEY` as a secret
3. Space will automatically rebuild

### Method 3: FastAPI Deployment

For deploying as FastAPI (instead of Gradio):

#### Create `app_hf.py`:

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import os
from your_main_app import RAGPipeline

app = FastAPI(title="Government Schemes API")

# CORS for web access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize RAG pipeline
groq_api_key = os.getenv("GROQ_API_KEY")
rag = RAGPipeline(groq_api_key)

@app.get("/")
def read_root():
    return {"message": "Government Schemes API is running!"}

@app.post("/query")
def query_schemes(question: str, state: str = None, language: str = "en"):
    result = rag.query(question, state, language)
    return result

@app.get("/languages")
def get_languages():
    return rag.get_supported_languages()
```

#### Update Space README:

```yaml
---
title: Government Schemes API
sdk: docker
app_port: 7860
---
```

#### Create `Dockerfile`:

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 7860

CMD ["uvicorn", "app_hf:app", "--host", "0.0.0.0", "--port", "7860"]
```

## ⚙️ Configuration

### Environment Variables

Set these in your Space settings (not in code):

```bash
GROQ_API_KEY=your_groq_api_key_here
HF_TOKEN=your_huggingface_token (optional)
```

### Persistent Storage

HuggingFace Spaces provide ephemeral storage by default. For persistent ChromaDB:

```python
import os
from pathlib import Path

# Use Spaces persistent storage
PERSIST_DIR = os.getenv("HF_HOME", "./chroma_db")
Path(PERSIST_DIR).mkdir(parents=True, exist_ok=True)

# Initialize ChromaDB with persistence
vectorstore = Chroma(
    persist_directory=PERSIST_DIR,
    embedding_function=embeddings
)
```

### Memory Optimization

Free Spaces have 16GB RAM. Optimize usage:

```python
from sentence_transformers import SentenceTransformer

# Use smaller embedding model
model_name = "sentence-transformers/all-MiniLM-L6-v2"  # Faster, less memory

# Load model with device mapping
embeddings = HuggingFaceEmbeddings(
    model_name=model_name,
    model_kwargs={'device': 'cpu'},  # Use CPU on free tier
    encode_kwargs={'batch_size': 32}  # Smaller batches
)
```

## 🎨 Customizing Gradio Interface

### Enhanced Gradio UI for HuggingFace:

```python
import gradio as gr

def create_gradio_interface():
    with gr.Blocks(
        theme=gr.themes.Soft(),
        title="Government Schemes Chatbot",
        css=".gradio-container {max-width: 900px; margin: auto;}"
    ) as demo:
        gr.Markdown(
            """
            # 🇮🇳 Government Schemes RAG Chatbot
            Ask questions about government schemes in 13+ Indian languages!
            """
        )
        
        with gr.Row():
            with gr.Column(scale=2):
                language = gr.Dropdown(
                    choices=["en", "hi", "te", "ta", "ml", "kn", "bn", "mr", "gu", "pa", "ur", "or", "as"],
                    value="en",
                    label="Select Language"
                )
                state = gr.Dropdown(
                    choices=["All India", "Andhra Pradesh", "Telangana", "Maharashtra", "Tamil Nadu"],
                    value="All India",
                    label="State"
                )
            
        with gr.Row():
            question = gr.Textbox(
                label="Your Question",
                placeholder="E.g., What scholarships are available for 9th class students?",
                lines=3
            )
        
        with gr.Row():
            submit_btn = gr.Button("Search Schemes", variant="primary")
            clear_btn = gr.ClearButton([question])
        
        with gr.Row():
            answer = gr.Textbox(label="Answer", lines=10)
        
        with gr.Row():
            sources = gr.JSON(label="Sources")
        
        submit_btn.click(
            fn=query_schemes,
            inputs=[question, state, language],
            outputs=[answer, sources]
        )
        
        gr.Examples(
            examples=[
                ["What scholarships are available for SC students?", "All India", "en"],
                ["मुझे छात्रवृत्ति चाहिए", "All India", "hi"],
                ["నాకు స్కాలర్‌షిప్ కావాలి", "Telangana", "te"],
            ],
            inputs=[question, state, language],
        )
    
    return demo

# Launch
if __name__ == "__main__":
    demo = create_gradio_interface()
    demo.launch()
```

## 🐛 Troubleshooting

### Issue 1: Space Build Fails

**Error**: Dependencies not installing

**Solution**:
```powershell
# Pin exact versions in requirements.txt
langchain==0.3.7
chromadb==0.5.20
```

### Issue 2: Out of Memory

**Error**: OOM killed

**Solution**:
```python
# Use smaller models
model_name = "sentence-transformers/all-MiniLM-L6-v2"

# Reduce batch size
encode_kwargs={'batch_size': 16}

# Clear cache periodically
import gc
gc.collect()
```

### Issue 3: Slow Cold Start

**Error**: First request takes too long

**Solution**:
```python
# Warm up the model on startup
def warmup():
    dummy_text = "test query"
    embeddings.embed_query(dummy_text)
    
warmup()
```

### Issue 4: API Key Not Found

**Error**: `GROQ_API_KEY not found`

**Solution**:
1. Go to Space Settings
2. Add secret: `GROQ_API_KEY`
3. Rebuild space

## 📊 Model Selection Guide

### Embedding Models

| Model | Size | Speed | Accuracy | Use Case |
|-------|------|-------|----------|----------|
| all-MiniLM-L6-v2 | 80MB | ⚡⚡⚡ | ⭐⭐ | Free tier, fast |
| all-mpnet-base-v2 | 420MB | ⚡⚡ | ⭐⭐⭐ | Balanced |
| multilingual-e5-large | 2.2GB | ⚡ | ⭐⭐⭐⭐ | Multilingual |

### LLM Models (Groq)

| Model | Context | Speed | Quality |
|-------|---------|-------|---------|
| llama-3.3-70b-versatile | 128K | Fast | Excellent |
| mixtral-8x7b | 32K | Fastest | Good |
| gemma-7b-it | 8K | Very Fast | Moderate |

## 🎯 Best Practices

### 1. **Optimize for Free Tier**

```python
# Use efficient models
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
LLM_MODEL = "llama-3.3-70b-versatile"

# Limit retrieval
retriever = vectorstore.as_retriever(
    search_kwargs={"k": 3}  # Reduce from 5 to 3
)
```

### 2. **Add Caching**

```python
from functools import lru_cache

@lru_cache(maxsize=100)
def get_embedding(text: str):
    return embeddings.embed_query(text)
```

### 3. **Error Handling**

```python
def query_with_retry(question, max_retries=3):
    for attempt in range(max_retries):
        try:
            return rag.query(question)
        except Exception as e:
            if attempt == max_retries - 1:
                return {"error": str(e)}
            time.sleep(1)
```

### 4. **Add Analytics**

```python
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def query_schemes(question, state, language):
    logger.info(f"Query: {question[:50]}... | Lang: {language}")
    result = rag.query(question, state, language)
    logger.info(f"Response length: {len(result['answer'])}")
    return result
```

## 🔗 Useful Links

- **Your Space**: https://huggingface.co/spaces/YOUR_USERNAME/government-schemes-chatbot
- **HuggingFace Docs**: https://huggingface.co/docs/hub/spaces
- **Gradio Docs**: https://gradio.app/docs/
- **Groq API**: https://console.groq.com/docs

## 📈 Upgrading to Paid Tier

### Free Tier Limits:
- 16GB RAM
- 8 CPU cores
- No GPU
- No persistent storage

### Paid Tier Benefits ($0.60/hr):
- 32GB RAM
- 16 CPU cores
- GPU support (A10G, A100)
- Persistent storage
- Private spaces
- Custom domains

To upgrade:
1. Go to Space Settings
2. Click "Upgrade"
3. Select hardware tier
4. Enable GPU if needed

## 🎉 Post-Deployment

### Share Your Space:

1. **Get your URL**: `https://huggingface.co/spaces/USERNAME/SPACE_NAME`
2. **Embed in website**:
   ```html
   <gradio-app src="https://huggingface.co/spaces/USERNAME/SPACE_NAME"></gradio-app>
   ```
3. **Share on social media**
4. **Add to your portfolio**

### Monitor Usage:

- Check Space analytics in settings
- Monitor API calls to Groq
- Track user feedback
- Review error logs

## 🚀 Advanced: Custom Domain

1. Purchase a domain
2. In Space settings, add custom domain
3. Update DNS records:
   ```
   CNAME @ spaces.huggingface.co
   ```
4. Wait for SSL certificate provisioning

## 📝 Sample Deployment Checklist

- [ ] HuggingFace account created
- [ ] Space created with Gradio SDK
- [ ] requirements.txt uploaded
- [ ] app.py and supporting files uploaded
- [ ] GROQ_API_KEY added as secret
- [ ] Space builds successfully
- [ ] Test with sample queries
- [ ] Multilingual support verified
- [ ] Error handling tested
- [ ] Documentation updated
- [ ] Space shared with team

## 🎯 Next Steps

1. **Test thoroughly** in different languages
2. **Monitor performance** and optimize
3. **Gather user feedback**
4. **Iterate and improve**
5. **Consider upgrading** if traffic increases

---

**Happy Deploying! 🚀**

For issues, check [Troubleshooting](#troubleshooting) or visit the [HuggingFace Community Forums](https://discuss.huggingface.co/).
