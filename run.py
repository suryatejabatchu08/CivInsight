# Run this script to start the Government Schemes Chatbot
# Usage: python run.py

import os
import sys

print("""
╔═══════════════════════════════════════════════════════════════╗
║                                                               ║
║   🇮🇳 Government Schemes RAG Chatbot                         ║
║   National Level Hackathon Project                           ║
║                                                               ║
╚═══════════════════════════════════════════════════════════════╝
""")

# Check if .env file exists
if not os.path.exists('.env'):
    print("❌ Error: .env file not found!")
    print("Please create a .env file with your GROQ_API_KEY")
    sys.exit(1)

# Check if GROQ_API_KEY is set
from dotenv import load_dotenv
load_dotenv()

groq_key = os.getenv("GROQ_API_KEY")
if not groq_key or groq_key == "your_groq_api_key_here":
    print("❌ Error: GROQ_API_KEY not configured!")
    print("Please set your API key in the .env file")
    print("Get a free key from: https://console.groq.com/")
    sys.exit(1)

print("✅ Environment configured")
print("✅ API key found")
print()
print("Starting the chatbot...")
print("Please wait while we:")
print("  1. Load the embedding model (first time: ~30 seconds)")
print("  2. Fetch government schemes data")
print("  3. Build the vector database")
print("  4. Initialize the RAG system")
print("  5. Launch the web interface")
print()
print("-" * 60)
print()

# Import and run the main app
try:
    import app
except KeyboardInterrupt:
    print("\n\n✋ Stopped by user")
    sys.exit(0)
except Exception as e:
    print(f"\n❌ Error: {e}")
    print("\nTroubleshooting:")
    print("1. Make sure all packages are installed: pip install -r requirements.txt")
    print("2. Check your internet connection (needed for API)")
    print("3. Verify GROQ_API_KEY is correct in .env file")
    sys.exit(1)
