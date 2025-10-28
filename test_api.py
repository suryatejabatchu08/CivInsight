"""
Test script for Government Schemes RAG API
This demonstrates how to use the FastAPI endpoints
"""

import requests
import json

# Base URL of the API
BASE_URL = "http://127.0.0.1:8000"

def test_root():
    """Test the root endpoint"""
    print("Testing root endpoint...")
    response = requests.get(f"{BASE_URL}/")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}\n")

def test_health():
    """Test the health check endpoint"""
    print("Testing health check endpoint...")
    response = requests.get(f"{BASE_URL}/health")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}\n")

def test_get_states():
    """Test the get states endpoint"""
    print("Testing get states endpoint...")
    response = requests.get(f"{BASE_URL}/states")
    print(f"Status: {response.status_code}")
    print(f"Number of states: {len(response.json()['states'])}\n")

def test_query(question, state=None):
    """Test the query endpoint"""
    print(f"Testing query endpoint with question: '{question}'")
    
    payload = {
        "question": question,
        "state": state
    }
    
    response = requests.post(f"{BASE_URL}/query", json=payload)
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"\nAnswer:\n{data['answer']}\n")
        print(f"Sources ({len(data['sources'])}):")
        for i, source in enumerate(data['sources'], 1):
            print(f"{i}. {source[:100]}...")
    else:
        print(f"Error: {response.text}")
    print("\n" + "="*80 + "\n")

if __name__ == "__main__":
    print("🚀 Government Schemes RAG API - Test Script\n")
    print("="*80 + "\n")
    
    # Test basic endpoints
    test_root()
    test_health()
    test_get_states()
    
    # Test query endpoint with different questions
    test_query("My daughter is studying in 9th standard. What schemes are applicable to her?")
    
    test_query("What scholarships are available for SC/ST students?")
    
    test_query("What are the schemes for construction workers?", state="Karnataka")
    
    test_query("Tell me about Beti Bachao Beti Padhao scheme")
