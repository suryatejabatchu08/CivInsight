import os
import requests
import json
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain.chains import RetrievalQA
from langchain.prompts import PromptTemplate
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List
from tqdm import tqdm
import pandas as pd
import uvicorn
from deep_translator import GoogleTranslator
from gtts import gTTS
import base64
from io import BytesIO

# Load environment variables
load_dotenv()

# Supported Indian Languages
SUPPORTED_LANGUAGES = {
    'en': 'English',
    'hi': 'Hindi',
    'te': 'Telugu',
    'ta': 'Tamil',
    'ml': 'Malayalam',
    'kn': 'Kannada',
    'bn': 'Bengali',
    'mr': 'Marathi',
    'gu': 'Gujarati',
    'pa': 'Punjabi',
    'ur': 'Urdu',
    'or': 'Odia',
    'as': 'Assamese'
}

class TranslationService:
    """Service for translating text between languages"""
    
    @staticmethod
    def translate_text(text: str, source_lang: str, target_lang: str) -> str:
        """
        Translate text from source language to target language
        
        Args:
            text: Text to translate
            source_lang: Source language code (e.g., 'hi', 'te')
            target_lang: Target language code (e.g., 'en')
            
        Returns:
            Translated text
        """
        if source_lang == target_lang:
            return text
            
        try:
            translator = GoogleTranslator(source=source_lang, target=target_lang)
            translated = translator.translate(text)
            return translated
        except Exception as e:
            print(f"Translation error ({source_lang} -> {target_lang}): {e}")
            return text  # Return original text if translation fails
    
    @staticmethod
    def text_to_speech(text: str, lang_code: str) -> str:
        """
        Convert text to speech and return base64 encoded audio
        
        Args:
            text: Text to convert to speech
            lang_code: Language code for TTS
            
        Returns:
            Base64 encoded MP3 audio
        """
        try:
            # Create TTS
            tts = gTTS(text=text, lang=lang_code, slow=False)
            
            # Save to BytesIO buffer
            audio_buffer = BytesIO()
            tts.write_to_fp(audio_buffer)
            audio_buffer.seek(0)
            
            # Encode to base64
            audio_base64 = base64.b64encode(audio_buffer.read()).decode('utf-8')
            return audio_base64
            
        except Exception as e:
            print(f"TTS error for language {lang_code}: {e}")
            return ""

class GovernmentSchemesRAG:
    def __init__(self):
        self.groq_api_key = os.getenv("GROQ_API_KEY")
        if not self.groq_api_key or self.groq_api_key == "your_groq_api_key_here":
            raise ValueError("Please set your GROQ_API_KEY in the .env file. Get it from https://console.groq.com/")
        
        # Initialize embeddings (free HuggingFace model)
        print("Loading embedding model...")
        self.embeddings = HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-MiniLM-L6-v2",
            model_kwargs={'device': 'cpu'}
        )
        
        # Initialize LLM (free Groq API)
        self.llm = ChatGroq(
            temperature=0.3,
            model_name="llama-3.3-70b-versatile",  # Latest free tier model
            groq_api_key=self.groq_api_key
        )
        
        self.vectorstore = None
        self.qa_chain = None
    
    def load_vectorstore(self):
        """
        Load existing vector database from disk
        """
        print("Loading vector database from ./chroma_db/...")
        
        if not os.path.exists("./chroma_db"):
            raise FileNotFoundError(
                "Vector database not found! Please run 'python setup_db.py' first to create the database."
            )
        
        self.vectorstore = Chroma(
            persist_directory="./chroma_db",
            embedding_function=self.embeddings
        )
        
        print("✅ Vector database loaded successfully!")
        return self.vectorstore
    
    def setup_qa_chain(self):
        """
        Setup the QA chain with custom prompt
        """
        # Custom prompt template for government schemes
        prompt_template = """You are a helpful assistant that provides information about Indian government schemes. 
Use the following pieces of context to answer the question at the end. 
If you don't find the exact answer in the context, provide the most relevant schemes based on the available information.

Context: {context}

Question: {question}

Instructions:
1. Identify the key requirements from the question (age group, education level, state, category, etc.)
2. List all relevant schemes that match the criteria
3. For each scheme, provide:
   - Scheme name
   - Eligibility criteria
   - Benefits
   - How to apply (if mentioned)
4. If the user mentions a state, prioritize schemes for that state, but also include national schemes
5. Be specific and helpful in your response

Answer:"""

        PROMPT = PromptTemplate(
            template=prompt_template,
            input_variables=["context", "question"]
        )
        
        self.qa_chain = RetrievalQA.from_chain_type(
            llm=self.llm,
            chain_type="stuff",
            retriever=self.vectorstore.as_retriever(
                search_kwargs={"k": 5}  # Retrieve top 5 relevant documents
            ),
            chain_type_kwargs={"prompt": PROMPT},
            return_source_documents=True
        )
        
        print("QA Chain setup complete!")
    
    def initialize(self):
        """
        Initialize the RAG system by loading existing vector database
        """
        # Load existing vectorstore from disk
        self.load_vectorstore()
        
        # Setup QA chain
        self.setup_qa_chain()
        
        print("\n✅ RAG System initialized successfully!")
    
    def query(self, question, state=None):
        """
        Query the RAG system
        """
        if state and state != "All States":
            question = f"{question} (User is from {state})"
        
        result = self.qa_chain.invoke({"query": question})
        
        # Format response
        response = result['result']
        
        # Add source information
        source_info = "\n\n📚 Sources:\n"
        for i, doc in enumerate(result['source_documents'][:3], 1):
            source_info += f"{i}. {doc.page_content[:150]}...\n"
        
        return response + source_info


# Initialize the RAG system
print("🚀 Initializing Government Schemes RAG System...")

try:
    rag_system = GovernmentSchemesRAG()
    rag_system.initialize()
except FileNotFoundError as e:
    print("\n" + "="*80)
    print("❌ ERROR: Vector database not found!")
    print("="*80)
    print("\n📋 Please run the setup script first:")
    print("   python setup_db.py")
    print("\nThis will create the vector database from updated_data.csv")
    print("="*80)
    exit(1)
except Exception as e:
    print(f"\n❌ Error initializing RAG system: {e}")
    exit(1)

# Initialize FastAPI app
app = FastAPI(
    title="Government Schemes RAG API",
    description="API for querying Indian Government Schemes using RAG",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, replace with specific origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request models
class QueryRequest(BaseModel):
    question: str
    state: Optional[str] = None
    language: Optional[str] = "en"  # User's selected language (default: English)

class QueryResponse(BaseModel):
    answer: str
    sources: List[str]

class AudioRequest(BaseModel):
    text: str
    language: Optional[str] = "en"

class AudioResponse(BaseModel):
    audio: str  # Base64 encoded audio

# Indian states list
INDIAN_STATES = [
    "All States",
    "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh",
    "Goa", "Gujarat", "Haryana", "Himachal Pradesh", "Jharkhand", "Karnataka",
    "Kerala", "Madhya Pradesh", "Maharashtra", "Manipur", "Meghalaya", "Mizoram",
    "Nagaland", "Odisha", "Punjab", "Rajasthan", "Sikkim", "Tamil Nadu",
    "Telangana", "Tripura", "Uttar Pradesh", "Uttarakhand", "West Bengal",
    "Andaman and Nicobar Islands", "Chandigarh", "Dadra and Nagar Haveli and Daman and Diu",
    "Delhi", "Jammu and Kashmir", "Ladakh", "Lakshadweep", "Puducherry"
]

# API Endpoints
@app.get("/")
async def root():
    """Root endpoint - API information"""
    return {
        "message": "Government Schemes RAG API with Multilingual Support",
        "version": "2.0.0",
        "supported_languages": SUPPORTED_LANGUAGES,
        "endpoints": {
            "POST /query": "Query government schemes with translation support",
            "POST /generate-audio": "Generate audio from text (on-demand)",
            "GET /states": "Get list of Indian states",
            "GET /languages": "Get list of supported languages",
            "GET /health": "Health check"
        }
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "rag_system": "initialized" if rag_system.qa_chain is not None else "not initialized"
    }

@app.get("/languages")
async def get_languages():
    """Get list of supported languages"""
    return {
        "languages": SUPPORTED_LANGUAGES
    }

@app.get("/states")
async def get_states():
    """Get list of Indian states"""
    return {
        "states": INDIAN_STATES
    }

@app.post("/query", response_model=QueryResponse)
async def query_schemes(request: QueryRequest):
    """
    Query government schemes with multilingual support
    
    - **question**: The question about government schemes (in any supported language)
    - **state**: Optional state filter (default: None)
    - **language**: Language code for input/output (default: 'en')
    
    Flow:
    1. Translate user question from selected language to English
    2. Query RAG system (in English)
    3. Translate answer back to user's selected language
    4. Optionally generate audio response
    """
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty")
    
    # Validate language code
    if request.language not in SUPPORTED_LANGUAGES:
        raise HTTPException(
            status_code=400, 
            detail=f"Unsupported language. Supported: {list(SUPPORTED_LANGUAGES.keys())}"
        )
    
    try:
        # Step 1: Translate input question to English (if not already in English)
        if request.language != 'en':
            print(f"Translating question from {SUPPORTED_LANGUAGES[request.language]} to English...")
            english_question = TranslationService.translate_text(
                request.question, 
                source_lang=request.language, 
                target_lang='en'
            )
            print(f"Original: {request.question}")
            print(f"English: {english_question}")
        else:
            english_question = request.question
        
        # Step 2: Query the RAG system (in English)
        print(f"Querying RAG system with: {english_question}")
        result = rag_system.qa_chain.invoke({"query": english_question})
        
        # Extract English answer
        answer_english = result['result']
        
        # Step 3: Translate answer back to user's language (if not English)
        if request.language != 'en':
            print(f"Translating answer to {SUPPORTED_LANGUAGES[request.language]}...")
            final_answer = TranslationService.translate_text(
                answer_english,
                source_lang='en',
                target_lang=request.language
            )
        else:
            final_answer = answer_english
        
        # Step 4: Extract sources
        sources = []
        for doc in result['source_documents'][:3]:
            sources.append(doc.page_content[:200] + "...")
        
        # Note: Audio is NOT generated automatically
        # User must call /generate-audio endpoint when they click the speaker button
        
        return QueryResponse(
            answer=final_answer,
            sources=sources
        )
    
    except Exception as e:
        print(f"Error processing query: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error processing query: {str(e)}")

@app.post("/generate-audio", response_model=AudioResponse)
async def generate_audio(request: AudioRequest):
    """
    Generate audio from text (called when user clicks speaker button)
    
    - **text**: The text to convert to speech
    - **language**: Language code for TTS (default: 'en')
    
    This endpoint should be called ONLY when user explicitly clicks
    the "Play Audio" or speaker button on the UI.
    """
    if not request.text.strip():
        raise HTTPException(status_code=400, detail="Text cannot be empty")
    
    # Validate language code
    if request.language not in SUPPORTED_LANGUAGES:
        raise HTTPException(
            status_code=400, 
            detail=f"Unsupported language. Supported: {list(SUPPORTED_LANGUAGES.keys())}"
        )
    
    try:
        print(f"Generating audio for language: {SUPPORTED_LANGUAGES[request.language]}")
        
        # Generate audio
        audio_base64 = TranslationService.text_to_speech(request.text, request.language)
        
        if not audio_base64:
            raise HTTPException(status_code=500, detail="Failed to generate audio")
        
        return AudioResponse(audio=audio_base64)
    
    except Exception as e:
        print(f"Error generating audio: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error generating audio: {str(e)}")

# Launch the app
if __name__ == "__main__":
    print("\n🌐 Starting FastAPI server...")
    print("📖 API Documentation: http://127.0.0.1:8000/docs")
    print("📊 Alternative docs: http://127.0.0.1:8000/redoc")
    uvicorn.run(app, host="0.0.0.0", port=8000)
