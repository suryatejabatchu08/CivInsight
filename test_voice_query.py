"""
Test Voice Query Functionality
This script tests the voice query endpoints
"""

import requests
import os

# Base URL
BASE_URL = "http://localhost:7860"

def test_voice_query_with_file(audio_file_path, language='en', state=None):
    """
    Test voice query with an audio file
    
    Args:
        audio_file_path: Path to WAV audio file
        language: Language code (e.g., 'hi', 'te', 'en')
        state: Optional state filter
    """
    print("=" * 60)
    print(f"Testing Voice Query with {language.upper()}")
    print("=" * 60)
    
    if not os.path.exists(audio_file_path):
        print(f"❌ Audio file not found: {audio_file_path}")
        return
    
    try:
        # Prepare files and data
        files = {
            'audio': ('recording.wav', open(audio_file_path, 'rb'), 'audio/wav')
        }
        
        data = {
            'language': language
        }
        
        if state:
            data['state'] = state
        
        # Send request
        print(f"\n📤 Sending audio file to /voice-query...")
        response = requests.post(
            f"{BASE_URL}/voice-query",
            files=files,
            data=data
        )
        
        if response.status_code == 200:
            result = response.json()
            
            print("\n✅ Success!")
            print("\n" + "=" * 60)
            print("📝 TRANSCRIBED TEXT (What you said):")
            print("-" * 60)
            print(result['transcribed_text'])
            
            print("\n" + "=" * 60)
            print("🔤 ENGLISH TRANSLATION:")
            print("-" * 60)
            print(result['english_translation'])
            
            print("\n" + "=" * 60)
            print("💡 ANSWER (In your language):")
            print("-" * 60)
            print(result['answer'])
            
            if result['sources']:
                print("\n" + "=" * 60)
                print("📚 SOURCES:")
                print("-" * 60)
                for i, source in enumerate(result['sources'], 1):
                    print(f"{i}. {source[:150]}...")
            
            print("\n" + "=" * 60)
            
        else:
            print(f"\n❌ Failed: {response.status_code}")
            print(f"Error: {response.text}")
    
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")
    
    finally:
        files['audio'][1].close()


def test_voice_to_text(audio_file_path, language='en'):
    """
    Test voice-to-text conversion only
    """
    print("=" * 60)
    print(f"Testing Voice-to-Text with {language.upper()}")
    print("=" * 60)
    
    if not os.path.exists(audio_file_path):
        print(f"❌ Audio file not found: {audio_file_path}")
        return
    
    try:
        files = {
            'audio': ('recording.wav', open(audio_file_path, 'rb'), 'audio/wav')
        }
        
        data = {
            'language': language
        }
        
        print(f"\n📤 Sending audio file to /voice-to-text...")
        response = requests.post(
            f"{BASE_URL}/voice-to-text",
            files=files,
            data=data
        )
        
        if response.status_code == 200:
            result = response.json()
            
            print("\n✅ Success!")
            print("\n" + "=" * 60)
            print(f"📝 TRANSCRIBED TEXT ({result['language_name']}):")
            print("-" * 60)
            print(result['transcribed_text'])
            print("=" * 60)
            
        else:
            print(f"\n❌ Failed: {response.status_code}")
            print(f"Error: {response.text}")
    
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")
    
    finally:
        files['audio'][1].close()


def create_sample_instructions():
    """
    Print instructions for creating test audio files
    """
    print("\n" + "=" * 60)
    print("📝 HOW TO CREATE TEST AUDIO FILES")
    print("=" * 60)
    
    print("\n1. Using Windows Sound Recorder:")
    print("   - Open 'Voice Recorder' app")
    print("   - Click record and speak")
    print("   - Save as WAV file")
    
    print("\n2. Using Online Tools:")
    print("   - Go to https://online-voice-recorder.com/")
    print("   - Record your voice")
    print("   - Download as WAV")
    
    print("\n3. Using Python (if you have a microphone):")
    print("   - Run the record_audio.py script")
    
    print("\n4. Sample Questions to Record:")
    
    print("\n   English:")
    print("   - 'What scholarships are available for students?'")
    print("   - 'Tell me about education schemes'")
    
    print("\n   Hindi:")
    print("   - 'छात्रवृत्ति के बारे में बताएं'")
    print("   - 'शिक्षा योजनाओं की जानकारी दें'")
    
    print("\n   Telugu:")
    print("   - 'స్కాలర్‌షిప్ల గురించి చెప్పండి'")
    print("   - 'విద్యా పథకాల గురించి తెలియజేయండి'")
    
    print("\n" + "=" * 60)


def main():
    print("\n🎤 VOICE QUERY TEST SUITE")
    print("Make sure the FastAPI server is running (python app.py)")
    print("\n")
    
    # Check if server is running
    try:
        response = requests.get(f"{BASE_URL}/health")
        if response.status_code == 200:
            print("✅ Server is running!")
        else:
            print("⚠️  Server responded but may not be healthy")
    except:
        print("❌ Server is not running. Please start it with 'python app.py'")
        return
    
    # Example usage - you need to provide your own audio files
    audio_file = "test_audio.wav"  # Replace with your audio file path
    
    if os.path.exists(audio_file):
        # Test voice-to-text
        print("\n" + "=" * 60)
        print("TEST 1: Voice-to-Text Conversion")
        print("=" * 60)
        test_voice_to_text(audio_file, language='en')
        
        # Test complete voice query
        print("\n" + "=" * 60)
        print("TEST 2: Complete Voice Query Flow")
        print("=" * 60)
        test_voice_query_with_file(audio_file, language='en', state='Karnataka')
    else:
        print(f"\n⚠️  No test audio file found at: {audio_file}")
        print("Please create a test audio file or update the path.")
        create_sample_instructions()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  Tests interrupted by user")
    except Exception as e:
        print(f"\n\n❌ Unexpected error: {str(e)}")
