import os
import requests
import json
from dataclasses import dataclass
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain.chains import RetrievalQA
from langchain.prompts import PromptTemplate
from langchain.memory import ConversationBufferMemory
from langchain.chains import ConversationalRetrievalChain
from langchain_core.callbacks import Callbacks
from langchain_core.documents import Document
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
import speech_recognition as sr
import tempfile
from fastapi import File, UploadFile, Form
from pydub import AudioSegment
from cryptography.fernet import Fernet
from fastapi.responses import StreamingResponse
import io
import mimetypes
import aiofiles
from hashlib import sha256
import random

# Import profile API router
from profile_api import router as profile_router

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

# Language codes for Google Speech Recognition (BCP-47 format)
SPEECH_RECOGNITION_CODES = {
    'en': 'en-US',
    'hi': 'hi-IN',
    'te': 'te-IN',
    'ta': 'ta-IN',
    'ml': 'ml-IN',
    'kn': 'kn-IN',
    'bn': 'bn-IN',
    'mr': 'mr-IN',
    'gu': 'gu-IN',
    'pa': 'pa-IN',
    'ur': 'ur-IN',
    'or': 'or-IN',
    'as': 'as-IN'
}

# ==================== BLOCKCHAIN CLASSES ====================

class Block:
    """Blockchain block containing file transaction data"""
    
    def __init__(self, index, transactions, prev_hash):
        self.index = index
        self.transactions = transactions
        self.prev_hash = prev_hash
        self.nonce = 0
        self.hash = None

    def generate_hash(self):
        """Generate SHA-256 hash for the block"""
        all_data_combined = str(self.index) + str(self.nonce) + self.prev_hash + str(self.transactions)
        return sha256(all_data_combined.encode()).hexdigest()


class Blockchain:
    """Blockchain for storing encrypted file transactions"""
    
    difficulty = 3  # Proof of work difficulty
    
    def __init__(self):
        self.pending = []  # Pending transactions
        self.chain = []  # Blockchain
        # Create genesis block
        genesis_block = Block(0, [], "0")
        genesis_block.hash = genesis_block.generate_hash()
        self.chain.append(genesis_block)
    
    def add_block(self, block, hashl):
        """Add a verified block to the chain"""
        prev_hash = self.last_block().hash
        if prev_hash == block.prev_hash and self.is_valid(block, hashl):
            block.hash = hashl
            self.chain.append(block)
            return True
        return False
    
    def mine(self):
        """Mine pending transactions into a new block"""
        if len(self.pending) > 0:
            last_block = self.last_block()
            new_block = Block(last_block.index + 1, self.pending, last_block.hash)
            print(f"Mining block {new_block.index} with {len(self.pending)} pending tx")
            hashl = self.proof_of_work(new_block)
            print(f"Proof-of-work found hash {hashl} (nonce={new_block.nonce})")
            added = self.add_block(new_block, hashl)
            if added:
                print(f"Block {new_block.index} added to chain")
            else:
                print(f"Block {new_block.index} was NOT added to chain")
            self.pending = []
            return new_block.index
        return False
    
    def proof_of_work(self, block):
        """Generate proof of work with random nonce"""
        block.nonce = 0
        get_hash = block.generate_hash()
        while not get_hash.startswith("0" * Blockchain.difficulty):
            block.nonce = random.randint(0, 99999999)
            get_hash = block.generate_hash()
        return get_hash
    
    def add_pending(self, transaction):
        """Add a new transaction to pending list"""
        self.pending.append(transaction)
    
    def is_valid(self, block, block_hash):
        """Check if block hash is valid"""
        if block_hash.startswith("0" * Blockchain.difficulty):
            if block.generate_hash() == block_hash:
                return True
        return False
    
    def last_block(self):
        """Get the last block in the chain"""
        return self.chain[-1]

# ==================== END BLOCKCHAIN CLASSES ====================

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
            # Clean text for better speech output
            cleaned_text = TranslationService._clean_text_for_speech(text)
            
            # Limit text length to avoid timeouts
            max_length = 5000
            if len(cleaned_text) > max_length:
                cleaned_text = cleaned_text[:max_length] + "..."
            
            # Create TTS with timeout and retry
            tts = gTTS(text=cleaned_text, lang=lang_code, slow=False, timeout=10)
            
            # Save to BytesIO buffer
            audio_buffer = BytesIO()
            tts.write_to_fp(audio_buffer)
            audio_buffer.seek(0)
            
            # Encode to base64
            audio_base64 = base64.b64encode(audio_buffer.read()).decode('utf-8')
            
            if not audio_base64:
                raise Exception("Generated audio is empty")
            
            print(f"✅ Audio generated successfully for {lang_code}")
            return audio_base64
            
        except Exception as e:
            print(f"TTS error for language {lang_code}: {e}")
            raise Exception(f"Failed to generate audio: {str(e)}")
    
    @staticmethod
    def _clean_text_for_speech(text: str) -> str:
        """
        Clean text by removing markdown symbols and special characters for better TTS output
        
        Args:
            text: Raw text with markdown/symbols
            
        Returns:
            Cleaned text suitable for speech
        """
        import re
        
        # Remove markdown headers (##, ###, etc.)
        text = re.sub(r'^#{1,6}\s+', '', text, flags=re.MULTILINE)
        
        # Remove bold/italic markers (**text**, *text*, __text__, _text_)
        text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
        text = re.sub(r'\*(.+?)\*', r'\1', text)
        text = re.sub(r'__(.+?)__', r'\1', text)
        text = re.sub(r'_(.+?)_', r'\1', text)
        
        # Remove inline code markers (`code`)
        text = re.sub(r'`(.+?)`', r'\1', text)
        
        # Remove code blocks (```code```)
        text = re.sub(r'```[\s\S]*?```', '', text)
        
        # Convert markdown links [text](url) to just text
        text = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', text)
        
        # Remove bullet points and list markers
        text = re.sub(r'^\s*[-*+]\s+', '', text, flags=re.MULTILINE)
        text = re.sub(r'^\s*\d+\.\s+', '', text, flags=re.MULTILINE)
        
        # Remove blockquote markers (>)
        text = re.sub(r'^\s*>\s+', '', text, flags=re.MULTILINE)
        
        # Remove horizontal rules (---, ***, ___)
        text = re.sub(r'^[-*_]{3,}$', '', text, flags=re.MULTILINE)
        
        # Remove HTML tags if any
        text = re.sub(r'<[^>]+>', '', text)
        
        # Remove extra emojis and symbols that sound bad in speech
        text = re.sub(r'[📚📋✅❌🎯🔧💡⚡🚀📖📊🌐🎤🔊📥⛓️⛏️📦]', '', text)
        
        # Replace multiple newlines with single space
        text = re.sub(r'\n+', '. ', text)
        
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Clean up multiple periods
        text = re.sub(r'\.{2,}', '.', text)
        
        # Remove "Sources:" section if present
        text = re.sub(r'Sources:.*$', '', text, flags=re.DOTALL)
        
        return text.strip()
    
    @staticmethod
    def speech_to_text(audio_data: bytes, language: str) -> str:
        """
        Convert speech audio to text
        
        Args:
            audio_data: Audio file bytes (supports WAV, WebM, MP3, etc.)
            language: Language code for speech recognition (e.g., 'hi', 'te', 'ml')
            
        Returns:
            Transcribed text
        """
        try:
            recognizer = sr.Recognizer()
            
            # Get the proper BCP-47 language code for Google Speech Recognition
            speech_lang = SPEECH_RECOGNITION_CODES.get(language, 'en-US')
            
            # Save original audio data to temporary file
            with tempfile.NamedTemporaryFile(delete=False, suffix='.webm') as temp_input:
                temp_input.write(audio_data)
                temp_input_path = temp_input.name
            
            # Create temporary WAV file path
            temp_wav_path = temp_input_path.replace('.webm', '.wav')
            
            try:
                # Try to convert to WAV format using pydub (handles webm, mp3, etc.)
                try:
                    audio_segment = AudioSegment.from_file(temp_input_path)
                    audio_segment.export(temp_wav_path, format='wav')
                    audio_file_path = temp_wav_path
                except Exception as convert_error:
                    print(f"Could not convert audio format, trying original: {convert_error}")
                    # If conversion fails, try using the original file directly
                    audio_file_path = temp_input_path
                
                # Load audio file and recognize speech
                with sr.AudioFile(audio_file_path) as source:
                    # Adjust for ambient noise
                    recognizer.adjust_for_ambient_noise(source, duration=0.5)
                    audio = recognizer.record(source)
                
                # Recognize speech using Google Speech Recognition with proper language code
                text = recognizer.recognize_google(audio, language=speech_lang)
                return text
                
            finally:
                # Clean up temporary files
                for path in [temp_input_path, temp_wav_path]:
                    if os.path.exists(path):
                        try:
                            os.remove(path)
                        except:
                            pass
                    
        except sr.UnknownValueError:
            raise HTTPException(status_code=400, detail="Could not understand the audio. Please speak clearly and try again.")
        except sr.RequestError as e:
            raise HTTPException(status_code=500, detail=f"Speech recognition service error: {e}")
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Error processing audio: {str(e)}")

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
        
        # Initialize conversation memory for each session (dictionary of session_id -> memory)
        self.session_memories = {}
    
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
    
    def get_or_create_memory(self, session_id: str = "default"):
        """
        Get or create conversation memory for a session
        """
        if session_id not in self.session_memories:
            self.session_memories[session_id] = ConversationBufferMemory(
                memory_key="chat_history",
                return_messages=True,
                output_key="answer"
            )
        return self.session_memories[session_id]
    
    def clear_memory(self, session_id: str = "default"):
        """
        Clear conversation memory for a session
        """
        if session_id in self.session_memories:
            self.session_memories[session_id].clear()
            print(f"✅ Memory cleared for session: {session_id}")
            return True
        return False
    
    def setup_qa_chain(self):
        """
        Setup the QA chain with custom prompt (without memory - memory added per query)
        """
        # Custom prompt template for government schemes
        self.prompt_template = """You are a helpful assistant that provides information about Indian government schemes. 
Use the following pieces of context to answer the question at the end. 
If you don't find the exact answer in the context, provide the most relevant schemes based on the available information.
**If the question is not related to Indian government schemes, politely inform the user that you can only assist with queries about Indian government schemes.**

Context: {context}

Question: {question}

Instructions:
1. Identify the key requirements from the question (age group, education level, state, category, etc.)
2. List all relevant schemes that match the criteria
3. For each scheme, provide:
   - Scheme name
   - Why you're eligible (explain eligibility criteria clearly)
   - Key benefits summary (concise list of main benefits)
   - Documents needed (required documents for application)
   - Direct official link to apply (if available in the context)
4. If the user mentions a state, prioritize schemes for that state, but also include national schemes
5. Be specific and helpful in your response
6. If this is a follow-up question, use the conversation history to provide context-aware answers

Answer:"""
        
        print("QA Chain setup complete!")
    
    def query_with_memory(
        self,
        question: str,
        session_id: str = "default",
        state: Optional[str] = None,
        callbacks: Callbacks = None,
    ):
        """
        Query the RAG system with conversation memory
        
        Args:
            question: User's question
            session_id: Session identifier for maintaining conversation history
            state: Optional state filter
            
        Returns:
            Dictionary with answer and sources
        """
        if state and state != "All States":
            question = f"{question} (User is from {state})"
        
        # Get or create memory for this session
        memory = self.get_or_create_memory(session_id)
        
        # Create conversational chain with memory
        qa_chain = ConversationalRetrievalChain.from_llm(
            llm=self.llm,
            retriever=self.vectorstore.as_retriever(search_kwargs={"k": 5}),
            memory=memory,
            return_source_documents=True,
            verbose=False
        )
        
        # Query with conversation history
        result = qa_chain({"question": question}, callbacks=callbacks)
        
        return result
    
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

# Include profile API router
app.include_router(profile_router)

# Initialize Blockchain for file storage
blockchain = Blockchain()

# File storage configuration
STORAGE_DIR = os.getenv("CIVINSIGHT_STORAGE_DIR") or os.path.dirname(__file__)
UPLOAD_FOLDER = os.path.join(STORAGE_DIR, "encrypted_uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Mapping of original filename -> encrypted file path
files_storage = {}

def get_encryption_key_path():
    """Get path to encryption key file"""
    return os.path.join(STORAGE_DIR, "file_encryption.key")

# Request models
class QueryRequest(BaseModel):
    question: str
    state: Optional[str] = None
    language: Optional[str] = "en"  # User's selected language (default: English)
    session_id: Optional[str] = "default"  # Session ID for conversation memory

class QueryResponse(BaseModel):
    answer: str
    sources: List[str]
    session_id: str


@dataclass
class TextQueryRun:
    response: QueryResponse
    english_question: str
    english_answer: str
    passages: List[Document]


class AudioRequest(BaseModel):
    text: str
    language: Optional[str] = "en"

class AudioResponse(BaseModel):
    audio: str  # Base64 encoded audio

class VoiceQueryRequest(BaseModel):
    transcribed_text: str
    language: str
    state: Optional[str] = None

class VoiceQueryResponse(BaseModel):
    transcribed_text: str  # What user said (in their language)
    english_translation: str  # Translated to English
    answer: str  # Answer in user's language
    sources: List[str]

class FileUploadResponse(BaseModel):
    message: str
    filename: str
    encrypted_path: str
    file_size: int
    transaction_id: int

class BlockchainInfo(BaseModel):
    length: int
    chain: List[dict]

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
        "message": "Government Schemes RAG API with Multilingual Support & Blockchain File Storage",
        "version": "2.0.0",
        "supported_languages": SUPPORTED_LANGUAGES,
        "endpoints": {
            "POST /query": "Query government schemes with translation support and conversation memory",
            "POST /scheme-summary": "Get brief 2-3 line summary of schemes (for UI quick view)",
            "POST /clear-memory": "Clear conversation memory for a session",
            "POST /voice-to-text": "Convert voice audio to text",
            "POST /voice-query": "Complete voice query flow (audio → text → translation → query → response)",
            "POST /generate-audio": "Generate audio from text (on-demand)",
            "GET /languages": "Get list of supported languages",
            "GET /states": "Get list of Indian states",
            "GET /statistics": "Get scheme statistics",
            "POST /profile/create": "Create new user profile",
            "GET /profile/get/{user_id}": "Get user profile by ID",
            "GET /profile/get-by-email/{email}": "Get user profile by email",
            "PUT /profile/update/{user_id}": "Update user profile",
            "DELETE /profile/delete/{user_id}": "Delete user profile",
            "POST /profile/recommendations": "Get personalized scheme recommendations",
            "GET /profile/recommendations-simple/{user_id}": "Get simplified personalized recommendations",
            "POST /upload-file": "Upload and encrypt file (stored on blockchain)",
            "GET /download-file/{filename}": "Download and decrypt file",
            "GET /blockchain": "Get blockchain information",
            "POST /mine-block": "Mine pending transactions into blockchain",
            "GET /pending-transactions": "Get pending file transactions"
        },
        "features": [
            "Multilingual RAG (13+ Indian languages)",
            "Conversation memory (context-aware responses)",
            "Voice input & output",
            "Text-to-speech on demand",
            "Quick scheme summaries",
            "User profile management",
            "Personalized scheme recommendations",
            "Blockchain-based encrypted file storage",
            "Government schemes database"
        ]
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
    Query government schemes with multilingual support and conversation memory
    
    - **question**: The question about government schemes (in any supported language)
    - **state**: Optional state filter (default: None)
    - **language**: Language code for input/output (default: 'en')
    - **session_id**: Session identifier for conversation history (default: 'default')
    
    Flow:
    1. Translate user question from selected language to English
    2. Query RAG system with conversation memory (in English)
    3. Translate answer back to user's selected language
    4. Maintain conversation history per session
    """
    return run_text_query(request).response


def run_text_query(request: QueryRequest, callbacks: Callbacks = None) -> TextQueryRun:
    """Run the text query and retain the evidence used to build the public response."""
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
        
        # Step 2: Query the RAG system with memory (in English)
        print(f"Querying RAG system with memory (session: {request.session_id}): {english_question}")
        result = rag_system.query_with_memory(
            question=english_question,
            session_id=request.session_id,
            state=request.state,
            callbacks=callbacks,
        )
        
        # Extract English answer
        answer_english = result['answer']
        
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
        passages = result['source_documents']
        sources = []
        for doc in passages[:3]:
            sources.append(doc.page_content[:200] + "...")
        
        # Note: Audio is NOT generated automatically
        # User must call /generate-audio endpoint when they click the speaker button
        
        return TextQueryRun(
            response=QueryResponse(
                answer=final_answer,
                sources=sources,
                session_id=request.session_id
            ),
            english_question=english_question,
            english_answer=answer_english,
            passages=passages,
        )
    
    except Exception as e:
        print(f"Error processing query: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error processing query: {str(e)}")

@app.post("/scheme-summary")
async def get_scheme_summary(request: QueryRequest):
    """
    Get a brief summary of government schemes (for UI button)
    
    - **question**: The question about government schemes (in any supported language)
    - **state**: Optional state filter (default: None)
    - **language**: Language code for input/output (default: 'en')
    
    Returns a concise 2-3 line summary instead of detailed answer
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
            english_question = TranslationService.translate_text(
                request.question, 
                source_lang=request.language, 
                target_lang='en'
            )
        else:
            english_question = request.question
        
        # Step 2: Create a custom prompt for summary
        summary_question = f"""Provide a very brief summary (2-3 lines maximum) answering this question: {english_question}
        
Focus only on:
- Number of relevant schemes available
- Main categories/types of schemes
- Quick eligibility overview

Do NOT include detailed scheme information, application process, or sources.
Keep it concise and to the point."""
        
        # Query the RAG system with summary prompt (using a temporary session)
        summary_session_id = f"summary_{request.language or 'en'}"
        result = rag_system.query_with_memory(
            question=summary_question,
            session_id=summary_session_id,
            state=request.state
        )
        
        # Extract summary
        summary_english = result['answer']
        
        # Limit to first 3 sentences if response is too long
        sentences = summary_english.split('.')
        if len(sentences) > 3:
            summary_english = '. '.join(sentences[:3]) + '.'
        
        # Step 3: Translate summary back to user's language (if not English)
        if request.language != 'en':
            final_summary = TranslationService.translate_text(
                summary_english,
                source_lang='en',
                target_lang=request.language
            )
        else:
            final_summary = summary_english
        
        return {
            "summary": final_summary,
            "language": request.language
        }
    
    except Exception as e:
        print(f"Error generating summary: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error generating summary: {str(e)}")

@app.post("/clear-memory")
async def clear_conversation_memory(session_id: str = "default"):
    """
    Clear conversation memory for a specific session
    
    - **session_id**: Session identifier (default: 'default')
    
    Use this endpoint to start a fresh conversation without previous context.
    """
    try:
        result = rag_system.clear_memory(session_id)
        
        if result:
            return {
                "message": f"Conversation memory cleared for session: {session_id}",
                "session_id": session_id
            }
        else:
            return {
                "message": f"No memory found for session: {session_id}",
                "session_id": session_id
            }
    
    except Exception as e:
        print(f"Error clearing memory: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error clearing memory: {str(e)}")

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
            raise HTTPException(
                status_code=500, 
                detail="Failed to generate audio. Please check your internet connection and try again."
            )
        
        return AudioResponse(audio=audio_base64)
    
    except HTTPException:
        raise
    except Exception as e:
        error_msg = str(e)
        print(f"Error generating audio: {error_msg}")
        
        # Provide user-friendly error message
        if "Failed to connect" in error_msg or "timed out" in error_msg.lower():
            raise HTTPException(
                status_code=503, 
                detail="Text-to-speech service is temporarily unavailable. Please check your internet connection and try again later."
            )
        elif "Unknown" in error_msg:
            raise HTTPException(
                status_code=503,
                detail="Unable to connect to text-to-speech service. Please try again in a moment."
            )
        else:
            raise HTTPException(
                status_code=500, 
                detail=f"Error generating audio: {error_msg}"
            )

@app.post("/voice-to-text")
async def voice_to_text(
    audio: UploadFile = File(...),
    language: str = Form(...)
):
    """
    Convert voice audio to text (Speech-to-Text)
    
    - **audio**: Audio file (WAV format recommended)
    - **language**: Language code for speech recognition (e.g., 'en', 'hi', 'te')
    
    This endpoint converts uploaded audio to text in the specified language.
    """
    if language not in SUPPORTED_LANGUAGES:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported language. Supported: {list(SUPPORTED_LANGUAGES.keys())}"
        )
    
    try:
        # Read audio file
        audio_data = await audio.read()
        
        # Convert speech to text
        print(f"Converting speech to text in {SUPPORTED_LANGUAGES[language]}...")
        transcribed_text = TranslationService.speech_to_text(audio_data, language)
        
        print(f"Transcribed: {transcribed_text}")
        
        return {
            "transcribed_text": transcribed_text,
            "language": language,
            "language_name": SUPPORTED_LANGUAGES[language]
        }
    
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error in voice-to-text: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error processing voice: {str(e)}")

@app.post("/voice-query", response_model=VoiceQueryResponse)
async def voice_query(
    audio: UploadFile = File(...),
    language: str = Form(...),
    state: Optional[str] = Form(None)
):
    """
    Complete voice query flow: Voice Input → Text → Translation → RAG Query → Translated Response
    
    - **audio**: Audio file (WAV format recommended)
    - **language**: Language code (e.g., 'hi', 'te', 'ta')
    - **state**: Optional state filter
    
    This endpoint handles the entire voice query workflow:
    1. Convert voice to text (in user's language)
    2. Translate to English
    3. Query RAG system
    4. Translate answer back to user's language
    5. Return complete response
    
    Frontend can then:
    - Display the transcribed text (what user said)
    - Display the answer (in user's language)
    - Optionally call /generate-audio to play the answer
    """
    if language not in SUPPORTED_LANGUAGES:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported language. Supported: {list(SUPPORTED_LANGUAGES.keys())}"
        )
    
    try:
        # Step 1: Convert speech to text
        print(f"Step 1: Converting speech to text in {SUPPORTED_LANGUAGES[language]}...")
        audio_data = await audio.read()
        transcribed_text = TranslationService.speech_to_text(audio_data, language)
        print(f"Transcribed: {transcribed_text}")
        
        # Step 2: Translate to English (if not already English)
        if language != 'en':
            print(f"Step 2: Translating to English...")
            english_question = TranslationService.translate_text(
                transcribed_text,
                source_lang=language,
                target_lang='en'
            )
            print(f"English: {english_question}")
        else:
            english_question = transcribed_text
        
        # Step 3: Query RAG system with memory
        print(f"Step 3: Querying RAG system...")
        # Generate a session ID for voice queries (can use user identifier or create unique ID)
        voice_session_id = f"voice_{language}_{state or 'default'}"
        
        result = rag_system.query_with_memory(
            question=english_question,
            session_id=voice_session_id,
            state=state
        )
        answer_english = result['answer']
        
        # Step 4: Translate answer back to user's language
        if language != 'en':
            print(f"Step 4: Translating answer to {SUPPORTED_LANGUAGES[language]}...")
            final_answer = TranslationService.translate_text(
                answer_english,
                source_lang='en',
                target_lang=language
            )
        else:
            final_answer = answer_english
        
        # Step 5: Extract sources
        sources = []
        for doc in result.get('source_documents', [])[:3]:
            sources.append(doc.page_content[:200] + "...")
        
        print(f"✅ Voice query completed successfully")
        
        return VoiceQueryResponse(
            transcribed_text=transcribed_text,
            english_translation=english_question,
            answer=final_answer,
            sources=sources
        )
    
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error in voice query: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error processing voice query: {str(e)}")

# Request/Response models for schemes
class SchemeFilterRequest(BaseModel):
    state: Optional[str] = None
    category: Optional[str] = None
    level: Optional[str] = None  # Central, State
    search_text: Optional[str] = None
    page: Optional[int] = 1
    page_size: Optional[int] = 10

class SchemeDetail(BaseModel):
    scheme_name: str
    slug: str
    details: str
    benefits: str
    eligibility: str
    application: str
    documents: str
    level: str
    scheme_category: str
    tags: str

class SchemeListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    total_pages: int
    schemes: List[SchemeDetail]

@app.get("/schemes/all")
async def get_all_schemes(
    page: int = 1,
    page_size: int = 10,
    state: Optional[str] = None,
    category: Optional[str] = None,
    level: Optional[str] = None,
    search: Optional[str] = None
):
    """
    Get all schemes with optional filtering and pagination
    
    - **page**: Page number (default: 1)
    - **page_size**: Number of schemes per page (default: 10, max: 100)
    - **state**: Filter by state (optional)
    - **category**: Filter by category (optional)
    - **level**: Filter by level - Central/State (optional)
    - **search**: Search in scheme name, details, benefits (optional)
    
    Returns paginated list of schemes with filtering options.
    
    **Recommendation**: Use BACKEND filtering for better performance and consistency.
    """
    try:
        # Load the CSV file
        df = pd.read_csv('updated_data.csv')
        
        # Apply filters
        filtered_df = df.copy()
        
        # Filter by state (case-insensitive partial match)
        if state and state != "All States":
            filtered_df = filtered_df[
                filtered_df['details'].str.contains(state, case=False, na=False) |
                filtered_df['eligibility'].str.contains(state, case=False, na=False)
            ]
        
        # Filter by category
        if category:
            filtered_df = filtered_df[
                filtered_df['schemeCategory'].str.contains(category, case=False, na=False)
            ]
        
        # Filter by level
        if level:
            filtered_df = filtered_df[
                filtered_df['level'].str.lower() == level.lower()
            ]
        
        # Search across multiple fields
        if search:
            search_mask = (
                filtered_df['scheme_name'].str.contains(search, case=False, na=False) |
                filtered_df['details'].str.contains(search, case=False, na=False) |
                filtered_df['benefits'].str.contains(search, case=False, na=False) |
                filtered_df['tags'].str.contains(search, case=False, na=False)
            )
            filtered_df = filtered_df[search_mask]
        
        # Calculate pagination
        total_schemes = len(filtered_df)
        page_size = min(page_size, 100)  # Max 100 per page
        total_pages = (total_schemes + page_size - 1) // page_size
        
        # Get paginated data
        start_idx = (page - 1) * page_size
        end_idx = start_idx + page_size
        paginated_df = filtered_df.iloc[start_idx:end_idx]
        
        # Convert to list of dicts
        schemes = []
        for _, row in paginated_df.iterrows():
            schemes.append({
                "scheme_name": str(row.get('scheme_name', '')),
                "slug": str(row.get('slug', '')),
                "details": str(row.get('details', '')),
                "benefits": str(row.get('benefits', '')),
                "eligibility": str(row.get('eligibility', '')),
                "application": str(row.get('application', '')),
                "documents": str(row.get('documents', '')),
                "level": str(row.get('level', '')),
                "scheme_category": str(row.get('schemeCategory', '')),
                "tags": str(row.get('tags', ''))
            })
        
        return {
            "total": total_schemes,
            "page": page,
            "page_size": page_size,
            "total_pages": total_pages,
            "schemes": schemes
        }
    
    except Exception as e:
        print(f"Error fetching schemes: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error fetching schemes: {str(e)}")

@app.get("/schemes/browse")
async def browse_schemes(
    language: Optional[str] = "en",
    limit: int = 20
):
    """
    Get a list of schemes for browsing (minimal data for bubbles)
    
    - **language**: Language code for translation (default: 'en')
    - **limit**: Maximum number of results to return (default: 20, max: 50)
    
    Returns scheme bubbles with name, slug, category, and level.
    """
    # Validate language
    if language not in SUPPORTED_LANGUAGES:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported language. Supported: {list(SUPPORTED_LANGUAGES.keys())}"
        )
    
    try:
        # Load schemes data
        df = pd.read_csv('updated_data.csv')
        
        # Get random sample or first N schemes
        schemes_df = df.head(min(limit, 50))
        
        # Prepare scheme bubbles
        schemes = []
        for _, row in schemes_df.iterrows():
            scheme_name = str(row.get('scheme_name', ''))
            
            # Translate scheme name if needed
            if language != 'en':
                scheme_name = TranslationService.translate_text(scheme_name, 'en', language)
            
            schemes.append({
                "scheme_name": scheme_name,
                "slug": str(row.get('slug', '')),
                "level": str(row.get('level', '')),
                "scheme_category": str(row.get('schemeCategory', ''))
            })
        
        print(f"✅ Returning {len(schemes)} schemes for browsing")
        
        return {
            "language": language,
            "language_name": SUPPORTED_LANGUAGES[language],
            "total_results": len(schemes),
            "schemes": schemes
        }
    
    except Exception as e:
        print(f"Error browsing schemes: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error browsing schemes: {str(e)}")

@app.get("/schemes/search")
async def search_schemes(
    query: str,
    language: Optional[str] = "en",
    limit: int = 10
):
    """
    Search for schemes by name or keywords with multilingual support
    
    - **query**: Search query (scheme name or keywords)
    - **language**: Language code for translation (default: 'en')
    - **limit**: Maximum number of results to return (default: 10, max: 50)
    
    Returns matching schemes in the requested language.
    """
    if not query.strip():
        raise HTTPException(status_code=400, detail="Search query cannot be empty")
    
    # Validate language
    if language not in SUPPORTED_LANGUAGES:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported language. Supported: {list(SUPPORTED_LANGUAGES.keys())}"
        )
    
    try:
        # Translate query to English if needed (for better search in English database)
        if language != 'en':
            english_query = TranslationService.translate_text(query, language, 'en')
            print(f"Translated search query '{query}' to '{english_query}'")
        else:
            english_query = query
        
        # Load schemes data
        df = pd.read_csv('updated_data.csv')
        
        # Search in multiple fields (case-insensitive)
        search_mask = (
            df['scheme_name'].str.contains(english_query, case=False, na=False) |
            df['details'].str.contains(english_query, case=False, na=False) |
            df['benefits'].str.contains(english_query, case=False, na=False) |
            df['tags'].str.contains(english_query, case=False, na=False) |
            df['schemeCategory'].str.contains(english_query, case=False, na=False)
        )
        
        # Get matching schemes
        matching_df = df[search_mask].head(min(limit, 50))
        
        if matching_df.empty:
            return {
                "query": query,
                "language": language,
                "total_results": 0,
                "schemes": []
            }
        
        # Prepare scheme results
        schemes = []
        for _, row in matching_df.iterrows():
            scheme_data = {
                "scheme_name": str(row.get('scheme_name', '')),
                "slug": str(row.get('slug', '')),
                "details": str(row.get('details', '')),
                "benefits": str(row.get('benefits', '')),
                "eligibility": str(row.get('eligibility', '')),
                "application": str(row.get('application', '')),
                "documents": str(row.get('documents', '')),
                "level": str(row.get('level', '')),
                "scheme_category": str(row.get('schemeCategory', '')),
                "tags": str(row.get('tags', ''))
            }
            
            # Translate to target language if needed
            if language != 'en':
                scheme_data['scheme_name'] = TranslationService.translate_text(
                    scheme_data['scheme_name'], 'en', language
                )
                scheme_data['details'] = TranslationService.translate_text(
                    scheme_data['details'], 'en', language
                )
                scheme_data['benefits'] = TranslationService.translate_text(
                    scheme_data['benefits'], 'en', language
                )
                scheme_data['eligibility'] = TranslationService.translate_text(
                    scheme_data['eligibility'], 'en', language
                )
            
            schemes.append(scheme_data)
        
        print(f"✅ Found {len(schemes)} schemes for query '{query}'")
        
        return {
            "query": query,
            "language": language,
            "language_name": SUPPORTED_LANGUAGES[language],
            "total_results": len(schemes),
            "schemes": schemes
        }
    
    except Exception as e:
        print(f"Error searching schemes: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error searching schemes: {str(e)}")

@app.get("/schemes/categories")
async def get_scheme_categories():
    """
    Get all unique scheme categories available
    
    Returns list of all unique categories from the database.
    """
    try:
        df = pd.read_csv('updated_data.csv')
        
        # Get unique categories (may contain comma-separated values)
        all_categories = set()
        for cat in df['schemeCategory'].dropna():
            # Split by comma and strip whitespace
            categories = [c.strip() for c in str(cat).split(',')]
            all_categories.update(categories)
        
        return {
            "categories": sorted(list(all_categories))
        }
    
    except Exception as e:
        print(f"Error fetching categories: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error fetching categories: {str(e)}")

@app.get("/schemes/stats")
async def get_scheme_statistics():
    """
    Get statistics about schemes in the database
    
    Returns:
    - Total number of schemes
    - Count by level (Central/State)
    - Count by categories
    - Count by states
    """
    try:
        df = pd.read_csv('updated_data.csv')
        
        # Total schemes
        total = len(df)
        
        # Count by level
        level_counts = df['level'].value_counts().to_dict()
        
        # Count by category
        category_counts = {}
        for cat in df['schemeCategory'].dropna():
            categories = [c.strip() for c in str(cat).split(',')]
            for c in categories:
                category_counts[c] = category_counts.get(c, 0) + 1
        
        return {
            "total_schemes": total,
            "by_level": level_counts,
            "by_category": dict(sorted(category_counts.items(), key=lambda x: x[1], reverse=True)[:10]),
            "total_categories": len(category_counts)
        }
    
    except Exception as e:
        print(f"Error fetching statistics: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error fetching statistics: {str(e)}")

@app.get("/schemes/details/{slug}")
async def get_scheme_details(slug: str, language: Optional[str] = "en"):
    """
    Get full details of a specific scheme by slug
    
    - **slug**: The unique slug identifier of the scheme
    - **language**: Language code for translation (default: 'en')
    
    Returns complete scheme information in the requested language.
    """
    # Validate language
    if language not in SUPPORTED_LANGUAGES:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported language. Supported: {list(SUPPORTED_LANGUAGES.keys())}"
        )
    
    try:
        # Load the CSV file
        df = pd.read_csv('updated_data.csv')
        
        # Find scheme by slug
        scheme_row = df[df['slug'] == slug]
        
        if scheme_row.empty:
            raise HTTPException(status_code=404, detail="Scheme not found")
        
        scheme_row = scheme_row.iloc[0]
        
        # Prepare scheme details
        scheme_data = {
            "scheme_name": str(scheme_row.get('scheme_name', '')),
            "slug": str(scheme_row.get('slug', '')),
            "details": str(scheme_row.get('details', '')),
            "benefits": str(scheme_row.get('benefits', '')),
            "eligibility": str(scheme_row.get('eligibility', '')),
            "application": str(scheme_row.get('application', '')),
            "documents": str(scheme_row.get('documents', '')),
            "level": str(scheme_row.get('level', '')),
            "scheme_category": str(scheme_row.get('schemeCategory', '')),
            "tags": str(scheme_row.get('tags', ''))
        }
        
        # Translate if needed
        if language != 'en':
            print(f"Translating scheme details to {SUPPORTED_LANGUAGES[language]}...")
            scheme_data['scheme_name'] = TranslationService.translate_text(
                scheme_data['scheme_name'], 'en', language
            )
            scheme_data['details'] = TranslationService.translate_text(
                scheme_data['details'], 'en', language
            )
            scheme_data['benefits'] = TranslationService.translate_text(
                scheme_data['benefits'], 'en', language
            )
            scheme_data['eligibility'] = TranslationService.translate_text(
                scheme_data['eligibility'], 'en', language
            )
            scheme_data['application'] = TranslationService.translate_text(
                scheme_data['application'], 'en', language
            )
        
        print(f"✅ Returning details for scheme: {scheme_data['scheme_name']}")
        
        return scheme_data
    
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error fetching scheme details: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error fetching scheme details: {str(e)}")

@app.get("/schemes/{slug}")
async def get_scheme_by_slug(slug: str, language: Optional[str] = "en"):
    """
    Get detailed information about a specific scheme by slug
    
    - **slug**: The unique slug identifier of the scheme
    - **language**: Language code for translation (default: 'en')
    
    Returns detailed scheme information in the requested language.
    """
    try:
        # Load the CSV file
        df = pd.read_csv('updated_data.csv')
        
        # Find scheme by slug
        scheme_row = df[df['slug'] == slug]
        
        if scheme_row.empty:
            raise HTTPException(status_code=404, detail="Scheme not found")
        
        scheme_row = scheme_row.iloc[0]
        
        # Prepare scheme details
        scheme_data = {
            "scheme_name": str(scheme_row.get('scheme_name', '')),
            "slug": str(scheme_row.get('slug', '')),
            "details": str(scheme_row.get('details', '')),
            "benefits": str(scheme_row.get('benefits', '')),
            "eligibility": str(scheme_row.get('eligibility', '')),
            "application": str(scheme_row.get('application', '')),
            "documents": str(scheme_row.get('documents', '')),
            "level": str(scheme_row.get('level', '')),
            "scheme_category": str(scheme_row.get('schemeCategory', '')),
            "tags": str(scheme_row.get('tags', ''))
        }
        
        # Translate if needed
        if language != 'en' and language in SUPPORTED_LANGUAGES:
            print(f"Translating scheme details to {SUPPORTED_LANGUAGES[language]}...")
            scheme_data['scheme_name'] = TranslationService.translate_text(
                scheme_data['scheme_name'], 'en', language
            )
            scheme_data['details'] = TranslationService.translate_text(
                scheme_data['details'], 'en', language
            )
            scheme_data['benefits'] = TranslationService.translate_text(
                scheme_data['benefits'], 'en', language
            )
            scheme_data['eligibility'] = TranslationService.translate_text(
                scheme_data['eligibility'], 'en', language
            )
        
        return scheme_data
    
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error fetching scheme: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error fetching scheme: {str(e)}")

# ==================== BLOCKCHAIN FILE STORAGE ENDPOINTS ====================

@app.post("/upload-file", response_model=FileUploadResponse)
async def upload_file(
    file: UploadFile = File(...),
    user: str = Form(...),
    description: Optional[str] = Form(None)
):
    """
    Upload and encrypt a file, store transaction on blockchain
    
    - **file**: File to upload
    - **user**: Username/identifier
    - **description**: Optional file description
    
    Returns encrypted file information and transaction details
    """
    try:
        # Read file bytes
        file_bytes = await file.read()
        
        # Secure filename
        filename_secure = file.filename.replace(" ", "_").replace("..", "")
        saved_basename = filename_secure
        saved_path = os.path.join(UPLOAD_FOLDER, saved_basename)
        
        # Load or create encryption key
        key_path = get_encryption_key_path()
        if os.path.exists(key_path):
            async with aiofiles.open(key_path, "rb") as kf:
                key = await kf.read()
        else:
            key = Fernet.generate_key()
            async with aiofiles.open(key_path, "wb") as kf:
                await kf.write(key)
        
        # Encrypt file
        fernet = Fernet(key)
        encrypted_bytes = fernet.encrypt(file_bytes)
        
        # Save encrypted file
        saved_path_enc = saved_path + ".enc"
        async with aiofiles.open(saved_path_enc, "wb") as f:
            await f.write(encrypted_bytes)
        
        # Map original filename to encrypted path
        files_storage[file.filename] = saved_path_enc
        
        file_size = os.path.getsize(saved_path_enc)
        
        # Create blockchain transaction
        post_object = {
            "user": user,
            "filename": file.filename,
            "encrypted_path": saved_path_enc,
            "file_size": file_size,
            "description": description or "No description",
            "timestamp": str(pd.Timestamp.now())
        }
        
        # Add to pending transactions
        blockchain.add_pending(post_object)
        print(f"✅ File uploaded: {file.filename} by {user}")
        print(f"📦 Pending transactions: {len(blockchain.pending)}")
        
        return FileUploadResponse(
            message="File uploaded and encrypted successfully",
            filename=file.filename,
            encrypted_path=saved_path_enc,
            file_size=file_size,
            transaction_id=len(blockchain.pending)
        )
        
    except Exception as e:
        print(f"❌ Error uploading file: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error uploading file: {str(e)}")


@app.get("/download-file/{filename}")
async def download_file(filename: str, display: bool = False):
    """
    Download and decrypt a file
    
    - **filename**: Original filename
    - **display**: If True, display inline; if False, download as attachment
    
    Returns decrypted file
    """
    try:
        # Locate encrypted file
        enc_path = files_storage.get(filename)
        if not enc_path or not os.path.exists(enc_path):
            # Try to derive from secure filename
            derived = os.path.join(UPLOAD_FOLDER, filename.replace(" ", "_") + ".enc")
            if os.path.exists(derived):
                enc_path = derived
            else:
                raise HTTPException(status_code=404, detail=f"File '{filename}' not found")
        
        # Load encryption key
        key_path = get_encryption_key_path()
        if not os.path.exists(key_path):
            raise HTTPException(status_code=500, detail="Encryption key missing on server")
        
        async with aiofiles.open(key_path, "rb") as kf:
            key = await kf.read()
        fernet = Fernet(key)
        
        # Decrypt file
        async with aiofiles.open(enc_path, "rb") as ef:
            encrypted_bytes = await ef.read()
        
        decrypted = fernet.decrypt(encrypted_bytes)
        
        # Determine MIME type
        mime_type, _ = mimetypes.guess_type(filename)
        if not mime_type:
            mime_type = "application/octet-stream"
        
        # Set headers
        disposition_type = "inline" if display else "attachment"
        headers = {
            "content-disposition": f'{disposition_type}; filename="{filename}"'
        }
        
        print(f"📥 File downloaded: {filename}")
        
        return StreamingResponse(
            io.BytesIO(decrypted),
            media_type=mime_type,
            headers=headers
        )
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error downloading file: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error downloading file: {str(e)}")


@app.get("/blockchain", response_model=BlockchainInfo)
async def get_blockchain():
    """
    Get complete blockchain information
    
    Returns all blocks in the blockchain
    """
    try:
        chain = []
        for block in blockchain.chain:
            chain.append({
                "index": block.index,
                "transactions": block.transactions,
                "prev_hash": block.prev_hash,
                "hash": block.hash,
                "nonce": block.nonce
            })
        
        print(f"⛓️  Blockchain length: {len(chain)}")
        
        return BlockchainInfo(
            length=len(chain),
            chain=chain
        )
        
    except Exception as e:
        print(f"❌ Error fetching blockchain: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error fetching blockchain: {str(e)}")


@app.post("/mine-block")
async def mine_block():
    """
    Mine pending transactions into a new block
    
    Returns information about the mined block
    """
    try:
        result = blockchain.mine()
        
        if result:
            print(f"⛏️  Block #{result} mined successfully!")
            return {
                "message": f"Block #{result} mined successfully",
                "block_index": result,
                "total_blocks": len(blockchain.chain),
                "pending_transactions": len(blockchain.pending)
            }
        else:
            return {
                "message": "No pending transactions to mine",
                "total_blocks": len(blockchain.chain),
                "pending_transactions": 0
            }
            
    except Exception as e:
        print(f"❌ Error mining block: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error mining block: {str(e)}")


@app.get("/pending-transactions")
async def get_pending_transactions():
    """
    Get all pending file transactions
    
    Returns list of pending transactions waiting to be mined
    """
    try:
        print(f"📋 Pending transactions: {len(blockchain.pending)}")
        
        return {
            "count": len(blockchain.pending),
            "transactions": blockchain.pending
        }
        
    except Exception as e:
        print(f"❌ Error fetching pending transactions: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")

# ==================== END BLOCKCHAIN ENDPOINTS ====================

# Launch the app
if __name__ == "__main__":
    print("\n🌐 Starting FastAPI server...")
    print("📖 API Documentation: http://127.0.0.1:7860/docs")
    print("📊 Alternative docs: http://127.0.0.1:7860/redoc")
    uvicorn.run(app, host="0.0.0.0", port=7860)
