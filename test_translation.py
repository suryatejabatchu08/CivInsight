"""
Test script to verify translation functionality
Run this after starting the FastAPI server (python app.py)
"""

import requests
import json

# API endpoint
BASE_URL = "http://localhost:8000"

def test_languages_endpoint():
    """Test if languages endpoint works"""
    print("=" * 60)
    print("TEST 1: Fetching supported languages")
    print("=" * 60)
    
    response = requests.get(f"{BASE_URL}/languages")
    if response.status_code == 200:
        data = response.json()
        print("✅ Success! Supported languages:")
        for code, name in data['languages'].items():
            print(f"   {code}: {name}")
        return True
    else:
        print(f"❌ Failed: {response.status_code}")
        return False

def test_query_with_translation(question, language, language_name):
    """Test query with specific language"""
    print("\n" + "=" * 60)
    print(f"TEST: Query in {language_name}")
    print("=" * 60)
    print(f"Question: {question}")
    print(f"Language: {language}")
    
    payload = {
        "question": question,
        "language": language,
        "state": None
    }
    
    try:
        response = requests.post(
            f"{BASE_URL}/query",
            json=payload,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 200:
            data = response.json()
            print("\n✅ Success!")
            print(f"\nAnswer ({language_name}):")
            print("-" * 60)
            print(data['answer'])
            print("-" * 60)
            
            if data['sources']:
                print("\nSources:")
                for i, source in enumerate(data['sources'], 1):
                    print(f"{i}. {source[:100]}...")
            
            return True
        else:
            print(f"❌ Failed: {response.status_code}")
            print(f"Error: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        return False

def main():
    """Run all tests"""
    print("\n🧪 MULTILINGUAL TRANSLATION TEST SUITE")
    print("Make sure the FastAPI server is running (python app.py)")
    print("\n")
    
    # Test 1: Check languages endpoint
    if not test_languages_endpoint():
        print("\n❌ Languages endpoint failed. Is the server running?")
        return
    
    # Test 2: English query (no translation needed)
    test_query_with_translation(
        question="What scholarships are available for 9th standard students?",
        language="en",
        language_name="English"
    )
    
    # Test 3: Hindi query
    test_query_with_translation(
        question="छात्रवृत्ति के बारे में बताएं",
        language="hi",
        language_name="Hindi"
    )
    
    # Test 4: Telugu query
    test_query_with_translation(
        question="స్కాలర్‌షిప్ల గురించి చెప్పండి",
        language="te",
        language_name="Telugu"
    )
    
    # Test 5: Tamil query
    test_query_with_translation(
        question="உதவித்தொகை பற்றி சொல்லுங்கள்",
        language="ta",
        language_name="Tamil"
    )
    
    # Test 6: Malayalam query
    test_query_with_translation(
        question="സ്കോളർഷിപ്പുകളെക്കുറിച്ച് പറയൂ",
        language="ml",
        language_name="Malayalam"
    )
    
    print("\n" + "=" * 60)
    print("✅ ALL TESTS COMPLETED")
    print("=" * 60)
    print("\nNote: Verify that answers are in the correct language!")
    print("If translations look wrong, check your internet connection.")
    print("The deep-translator library uses Google Translate API.")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  Tests interrupted by user")
    except Exception as e:
        print(f"\n\n❌ Unexpected error: {str(e)}")
