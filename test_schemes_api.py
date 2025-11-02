"""
Script to test the Schemes Search API
Tests all filtering, pagination, and search endpoints
"""

import requests
import json
from typing import Dict, Any

# API Base URL
BASE_URL = "http://127.0.0.1:8000"

def print_header(text: str):
    """Print a formatted header"""
    print("\n" + "="*80)
    print(f"  {text}")
    print("="*80)

def print_result(success: bool, test_name: str, details: str = ""):
    """Print test result"""
    status = "✓ PASS" if success else "✗ FAIL"
    print(f"{status} - {test_name}")
    if details:
        print(f"    {details}")

def test_get_all_schemes_basic():
    """Test 1: Get all schemes without filters"""
    print_header("TEST 1: Get All Schemes (Basic)")
    
    try:
        response = requests.get(f"{BASE_URL}/schemes/all")
        data = response.json()
        
        success = (
            response.status_code == 200 and
            'schemes' in data and
            'total' in data and
            len(data['schemes']) > 0
        )
        
        print_result(
            success,
            "Basic fetch",
            f"Total: {data.get('total', 0)}, Retrieved: {len(data.get('schemes', []))}"
        )
        
        if success and len(data['schemes']) > 0:
            print(f"    First scheme: {data['schemes'][0]['scheme_name']}")
        
        return success
    except Exception as e:
        print_result(False, "Basic fetch", f"Error: {str(e)}")
        return False

def test_pagination():
    """Test 2: Test pagination"""
    print_header("TEST 2: Pagination")
    
    try:
        # Test page 1
        response1 = requests.get(f"{BASE_URL}/schemes/all?page=1&page_size=5")
        data1 = response1.json()
        
        # Test page 2
        response2 = requests.get(f"{BASE_URL}/schemes/all?page=2&page_size=5")
        data2 = response2.json()
        
        success = (
            response1.status_code == 200 and
            response2.status_code == 200 and
            len(data1['schemes']) == 5 and
            len(data2['schemes']) == 5 and
            data1['schemes'][0]['slug'] != data2['schemes'][0]['slug']
        )
        
        print_result(
            success,
            "Pagination test",
            f"Page 1: {len(data1['schemes'])} schemes, Page 2: {len(data2['schemes'])} schemes"
        )
        
        print(f"    Page 1 first: {data1['schemes'][0]['scheme_name'][:50]}...")
        print(f"    Page 2 first: {data2['schemes'][0]['scheme_name'][:50]}...")
        
        return success
    except Exception as e:
        print_result(False, "Pagination test", f"Error: {str(e)}")
        return False

def test_state_filter():
    """Test 3: Filter by state"""
    print_header("TEST 3: State Filter")
    
    states_to_test = ["Karnataka", "Tamil Nadu", "Maharashtra"]
    all_passed = True
    
    for state in states_to_test:
        try:
            response = requests.get(
                f"{BASE_URL}/schemes/all",
                params={"state": state, "page_size": 5}
            )
            data = response.json()
            
            success = (
                response.status_code == 200 and
                'schemes' in data and
                data['total'] > 0
            )
            
            print_result(
                success,
                f"Filter by {state}",
                f"Found {data.get('total', 0)} schemes"
            )
            
            if success and len(data['schemes']) > 0:
                print(f"    Example: {data['schemes'][0]['scheme_name'][:60]}...")
            
            all_passed = all_passed and success
        except Exception as e:
            print_result(False, f"Filter by {state}", f"Error: {str(e)}")
            all_passed = False
    
    return all_passed

def test_category_filter():
    """Test 4: Filter by category"""
    print_header("TEST 4: Category Filter")
    
    categories_to_test = ["Education", "Agriculture", "Health"]
    all_passed = True
    
    for category in categories_to_test:
        try:
            response = requests.get(
                f"{BASE_URL}/schemes/all",
                params={"category": category, "page_size": 5}
            )
            data = response.json()
            
            success = (
                response.status_code == 200 and
                'schemes' in data and
                data['total'] > 0
            )
            
            print_result(
                success,
                f"Filter by {category}",
                f"Found {data.get('total', 0)} schemes"
            )
            
            if success and len(data['schemes']) > 0:
                print(f"    Example: {data['schemes'][0]['scheme_name'][:60]}...")
            
            all_passed = all_passed and success
        except Exception as e:
            print_result(False, f"Filter by {category}", f"Error: {str(e)}")
            all_passed = False
    
    return all_passed

def test_level_filter():
    """Test 5: Filter by level (Central/State)"""
    print_header("TEST 5: Level Filter")
    
    levels = ["Central", "State"]
    all_passed = True
    
    for level in levels:
        try:
            response = requests.get(
                f"{BASE_URL}/schemes/all",
                params={"level": level, "page_size": 5}
            )
            data = response.json()
            
            success = (
                response.status_code == 200 and
                'schemes' in data and
                data['total'] > 0
            )
            
            print_result(
                success,
                f"Filter by {level}",
                f"Found {data.get('total', 0)} schemes"
            )
            
            if success and len(data['schemes']) > 0:
                print(f"    Example: {data['schemes'][0]['scheme_name'][:60]}...")
            
            all_passed = all_passed and success
        except Exception as e:
            print_result(False, f"Filter by {level}", f"Error: {str(e)}")
            all_passed = False
    
    return all_passed

def test_search_functionality():
    """Test 6: Search functionality"""
    print_header("TEST 6: Search Functionality")
    
    search_terms = [
        "farmer",
        "women",
        "student",
        "pension",
        "health",
        "education"
    ]
    all_passed = True
    
    for term in search_terms:
        try:
            response = requests.get(
                f"{BASE_URL}/schemes/all",
                params={"search": term, "page_size": 5}
            )
            data = response.json()
            
            success = (
                response.status_code == 200 and
                'schemes' in data
            )
            
            print_result(
                success,
                f"Search '{term}'",
                f"Found {data.get('total', 0)} schemes"
            )
            
            if success and len(data['schemes']) > 0:
                print(f"    Example: {data['schemes'][0]['scheme_name'][:60]}...")
            
            all_passed = all_passed and success
        except Exception as e:
            print_result(False, f"Search '{term}'", f"Error: {str(e)}")
            all_passed = False
    
    return all_passed

def test_combined_filters():
    """Test 7: Combined filters"""
    print_header("TEST 7: Combined Filters")
    
    test_cases = [
        {
            "name": "Karnataka + Education",
            "params": {"state": "Karnataka", "category": "Education", "page_size": 5}
        },
        {
            "name": "Central + Agriculture",
            "params": {"level": "Central", "category": "Agriculture", "page_size": 5}
        },
        {
            "name": "State + Search 'women'",
            "params": {"state": "Tamil Nadu", "search": "women", "page_size": 5}
        }
    ]
    
    all_passed = True
    
    for test_case in test_cases:
        try:
            response = requests.get(
                f"{BASE_URL}/schemes/all",
                params=test_case["params"]
            )
            data = response.json()
            
            success = (
                response.status_code == 200 and
                'schemes' in data
            )
            
            print_result(
                success,
                test_case["name"],
                f"Found {data.get('total', 0)} schemes"
            )
            
            if success and len(data['schemes']) > 0:
                print(f"    Example: {data['schemes'][0]['scheme_name'][:60]}...")
            
            all_passed = all_passed and success
        except Exception as e:
            print_result(False, test_case["name"], f"Error: {str(e)}")
            all_passed = False
    
    return all_passed

def test_get_scheme_by_slug():
    """Test 8: Get scheme by slug"""
    print_header("TEST 8: Get Scheme by Slug")
    
    # First get a scheme to get its slug
    try:
        response = requests.get(f"{BASE_URL}/schemes/all?page_size=1")
        data = response.json()
        
        if len(data['schemes']) > 0:
            slug = data['schemes'][0]['slug']
            
            # Now get the specific scheme
            response = requests.get(f"{BASE_URL}/schemes/{slug}")
            scheme_data = response.json()
            
            success = (
                response.status_code == 200 and
                'scheme_name' in scheme_data and
                'details' in scheme_data
            )
            
            print_result(
                success,
                f"Get scheme by slug '{slug}'",
                f"Name: {scheme_data.get('scheme_name', 'N/A')[:60]}..."
            )
            
            return success
        else:
            print_result(False, "Get scheme by slug", "No schemes available")
            return False
            
    except Exception as e:
        print_result(False, "Get scheme by slug", f"Error: {str(e)}")
        return False

def test_get_categories():
    """Test 9: Get all categories"""
    print_header("TEST 9: Get All Categories")
    
    try:
        response = requests.get(f"{BASE_URL}/schemes/categories")
        data = response.json()
        
        success = (
            response.status_code == 200 and
            'categories' in data and
            len(data['categories']) > 0
        )
        
        print_result(
            success,
            "Get categories",
            f"Found {len(data.get('categories', []))} categories"
        )
        
        if success:
            print(f"    Categories: {', '.join(data['categories'][:5])}...")
        
        return success
    except Exception as e:
        print_result(False, "Get categories", f"Error: {str(e)}")
        return False

def test_get_statistics():
    """Test 10: Get statistics"""
    print_header("TEST 10: Get Statistics")
    
    try:
        response = requests.get(f"{BASE_URL}/schemes/stats")
        data = response.json()
        
        success = (
            response.status_code == 200 and
            'total_schemes' in data and
            'by_level' in data
        )
        
        print_result(
            success,
            "Get statistics",
            f"Total: {data.get('total_schemes', 0)}"
        )
        
        if success:
            print(f"    By Level: {data.get('by_level', {})}")
            print(f"    Total Categories: {data.get('total_categories', 0)}")
        
        return success
    except Exception as e:
        print_result(False, "Get statistics", f"Error: {str(e)}")
        return False

def test_rag_query_endpoint():
    """Test 11: RAG Query endpoint with search"""
    print_header("TEST 11: RAG Query Endpoint")
    
    test_queries = [
        {
            "question": "What schemes are available for farmers in Karnataka?",
            "state": "Karnataka",
            "language": "en"
        },
        {
            "question": "Show me education scholarships for students",
            "state": None,
            "language": "en"
        },
        {
            "question": "What are the schemes for women entrepreneurs?",
            "state": None,
            "language": "en"
        }
    ]
    
    all_passed = True
    
    for query in test_queries:
        try:
            response = requests.post(
                f"{BASE_URL}/query",
                json=query,
                headers={"Content-Type": "application/json"}
            )
            data = response.json()
            
            success = (
                response.status_code == 200 and
                'answer' in data
            )
            
            print_result(
                success,
                f"Query: '{query['question'][:50]}...'",
                f"Got answer: {len(data.get('answer', ''))} chars"
            )
            
            if success:
                print(f"    Answer preview: {data['answer'][:100]}...")
            
            all_passed = all_passed and success
        except Exception as e:
            print_result(False, f"Query test", f"Error: {str(e)}")
            all_passed = False
    
    return all_passed

def run_all_tests():
    """Run all tests"""
    print("\n")
    print("╔" + "="*78 + "╗")
    print("║" + " "*20 + "SCHEMES API TEST SUITE" + " "*36 + "║")
    print("╚" + "="*78 + "╝")
    print(f"\nBase URL: {BASE_URL}")
    print(f"Testing all search and filter endpoints...\n")
    
    results = []
    
    # Run all tests
    results.append(("Get All Schemes (Basic)", test_get_all_schemes_basic()))
    results.append(("Pagination", test_pagination()))
    results.append(("State Filter", test_state_filter()))
    results.append(("Category Filter", test_category_filter()))
    results.append(("Level Filter", test_level_filter()))
    results.append(("Search Functionality", test_search_functionality()))
    results.append(("Combined Filters", test_combined_filters()))
    results.append(("Get Scheme by Slug", test_get_scheme_by_slug()))
    results.append(("Get Categories", test_get_categories()))
    results.append(("Get Statistics", test_get_statistics()))
    results.append(("RAG Query Endpoint", test_rag_query_endpoint()))
    
    # Print summary
    print_header("TEST SUMMARY")
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    print(f"\nTotal Tests: {total}")
    print(f"Passed: {passed}")
    print(f"Failed: {total - passed}")
    print(f"Success Rate: {(passed/total)*100:.1f}%\n")
    
    for test_name, result in results:
        status = "✓" if result else "✗"
        print(f"  {status} {test_name}")
    
    print("\n" + "="*80)
    
    if passed == total:
        print("🎉 ALL TESTS PASSED! 🎉")
    else:
        print(f"⚠️  {total - passed} test(s) failed. Please check the output above.")
    print("="*80 + "\n")
    
    return passed == total

if __name__ == "__main__":
    try:
        success = run_all_tests()
        exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\nTest interrupted by user.")
        exit(1)
    except Exception as e:
        print(f"\n\nFATAL ERROR: {str(e)}")
        exit(1)
