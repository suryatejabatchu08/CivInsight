"""
Advanced Integration Script for data.gov.in APIs

This script helps you integrate real government schemes from data.gov.in
Follow the instructions to add actual API endpoints
"""

import requests
import json
import time
from typing import List, Dict
import pandas as pd

class DataGovAPIClient:
    """
    Client to interact with data.gov.in APIs
    """
    
    def __init__(self, api_key: str = None):
        """
        Initialize with your data.gov.in API key
        Get it from: https://data.gov.in/
        """
        self.api_key = api_key
        self.base_url = "https://api.data.gov.in/resource"
        
    def fetch_resource(self, resource_id: str, limit: int = 1000, offset: int = 0) -> Dict:
        """
        Fetch data from a specific resource
        
        Args:
            resource_id: The resource ID from data.gov.in
            limit: Number of records to fetch
            offset: Starting position
        """
        url = f"{self.base_url}/{resource_id}"
        
        params = {
            'api-key': self.api_key,
            'format': 'json',
            'limit': limit,
            'offset': offset
        }
        
        try:
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"Error fetching resource {resource_id}: {e}")
            return None
    
    def search_resources(self, query: str) -> List[Dict]:
        """
        Search for resources on data.gov.in
        
        Note: You might need to use the web interface to find resource IDs
        """
        # This would require scraping or using data.gov.in's catalog API
        # For now, we'll provide a manual list approach
        pass


# ============================================================================
# STEP 1: Find API Resources
# ============================================================================
# Visit https://www.data.gov.in/apis
# Search for keywords like:
# - "scholarship"
# - "education scheme"
# - "welfare scheme"
# - "student benefit"
# 
# Click on the API and note the Resource ID from the URL or API endpoint
# ============================================================================

# Example Resource IDs (you need to find actual ones from data.gov.in)
SCHEME_API_RESOURCES = [
    # Format: (resource_id, description, state)
    # Example: ("9ef84268-d588-465a-a308-a864a43d0070", "National Scholarship Portal", "National")
    
    # Add your resource IDs here after finding them on data.gov.in
    # ("resource_id_1", "Description 1", "State 1"),
    # ("resource_id_2", "Description 2", "State 2"),
]


def process_scholarship_data(raw_data: Dict) -> List[Dict]:
    """
    Process raw API data into standardized scheme format
    
    Customize this based on the actual API response structure
    """
    schemes = []
    
    if not raw_data or 'records' not in raw_data:
        return schemes
    
    for record in raw_data['records']:
        # Adapt these field mappings based on actual API response
        scheme = {
            'scheme_name': record.get('scheme_name', 'Unknown'),
            'description': record.get('description', ''),
            'state': record.get('state', 'National'),
            'ministry': record.get('ministry', ''),
            'eligibility': record.get('eligibility', ''),
            'benefits': record.get('benefits', ''),
            'category': record.get('category', 'General'),
            'age_group': record.get('age_group', ''),
            'class_level': record.get('class_level', ''),
            'application_url': record.get('url', ''),
            'last_updated': record.get('updated_date', '')
        }
        schemes.append(scheme)
    
    return schemes


def fetch_all_schemes(api_key: str = None) -> List[Dict]:
    """
    Fetch all schemes from configured API resources
    """
    client = DataGovAPIClient(api_key)
    all_schemes = []
    
    print("Fetching schemes from data.gov.in APIs...")
    
    for resource_id, description, state in SCHEME_API_RESOURCES:
        print(f"Fetching: {description} ({state})...")
        
        try:
            data = client.fetch_resource(resource_id)
            schemes = process_scholarship_data(data)
            all_schemes.extend(schemes)
            print(f"  ✓ Fetched {len(schemes)} schemes")
            
            # Be respectful to the API - add delay
            time.sleep(1)
            
        except Exception as e:
            print(f"  ✗ Error: {e}")
    
    return all_schemes


# ============================================================================
# Alternative: Web Scraping from myscheme.gov.in
# ============================================================================

def scrape_myscheme_portal():
    """
    Alternative approach: Scrape from myscheme.gov.in
    
    Note: Always check robots.txt and terms of service before scraping
    """
    from bs4 import BeautifulSoup
    
    # Example implementation (customize based on actual website structure)
    """
    url = "https://www.myscheme.gov.in/search"
    response = requests.get(url)
    soup = BeautifulSoup(response.content, 'html.parser')
    
    # Parse scheme cards/listings
    # Extract: name, description, eligibility, benefits, etc.
    """
    
    print("Web scraping approach - implement based on target website structure")
    return []


# ============================================================================
# Manual Data Entry Template
# ============================================================================

def get_manual_schemes_template() -> List[Dict]:
    """
    Template for manually adding schemes
    Use this if API access is limited
    """
    manual_schemes = [
        {
            "scheme_name": "",
            "description": "",
            "state": "National",  # or specific state
            "ministry": "",
            "eligibility": "",
            "benefits": "",
            "category": "",
            "age_group": "",
            "class_level": "",
            "application_url": "",
            "last_updated": "2024"
        }
    ]
    return manual_schemes


# ============================================================================
# Integration with Main App
# ============================================================================

def integrate_with_rag_system(schemes: List[Dict], output_file: str = "schemes_database.json"):
    """
    Save schemes in format compatible with RAG system
    """
    # Save to JSON
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(schemes, f, indent=2, ensure_ascii=False)
    
    print(f"\n✓ Saved {len(schemes)} schemes to {output_file}")
    
    # Create summary
    df = pd.DataFrame(schemes)
    
    print("\n" + "="*60)
    print("SCHEMES DATABASE SUMMARY")
    print("="*60)
    print(f"Total Schemes: {len(schemes)}")
    print(f"\nBy State:")
    print(df['state'].value_counts())
    print(f"\nBy Category:")
    if 'category' in df.columns:
        print(df['category'].value_counts())
    
    return output_file


# ============================================================================
# Main Execution
# ============================================================================

if __name__ == "__main__":
    print("""
    ╔════════════════════════════════════════════════════════════╗
    ║  Government Schemes Data Integration Tool                 ║
    ╚════════════════════════════════════════════════════════════╝
    
    This tool helps you fetch and integrate government schemes data.
    
    STEPS TO USE:
    
    1. Get API Key:
       - Visit: https://data.gov.in/
       - Register and get free API key
    
    2. Find Resources:
       - Browse: https://www.data.gov.in/apis
       - Search for scheme-related APIs
       - Note the Resource IDs
    
    3. Configure:
       - Add Resource IDs to SCHEME_API_RESOURCES in this file
       - Update the data processing function for your API structure
    
    4. Run:
       - python integrate_data_gov_api.py
    
    ────────────────────────────────────────────────────────────
    """)
    
    # Check if API key is provided
    API_KEY = None  # Set your data.gov.in API key here
    
    if not API_KEY:
        print("⚠️  No API key provided!")
        print("    For now, using sample/manual data...\n")
        
        # Load sample schemes from fetch_schemes.py
        from fetch_schemes import load_sample_schemes
        schemes = load_sample_schemes()
        
    else:
        print("✓ API key found. Fetching from data.gov.in...\n")
        
        if not SCHEME_API_RESOURCES:
            print("⚠️  No API resources configured!")
            print("    Please add Resource IDs to SCHEME_API_RESOURCES\n")
            from fetch_schemes import load_sample_schemes
            schemes = load_sample_schemes()
        else:
            # Fetch from APIs
            schemes = fetch_all_schemes(API_KEY)
            
            # Merge with sample data
            from fetch_schemes import load_sample_schemes
            sample_schemes = load_sample_schemes()
            schemes.extend(sample_schemes)
    
    # Integrate with RAG system
    if schemes:
        output_file = integrate_with_rag_system(schemes)
        print(f"\n✅ Done! Use '{output_file}' in your RAG system\n")
    else:
        print("\n❌ No schemes fetched. Please check configuration.\n")
    
    print("""
    ────────────────────────────────────────────────────────────
    NEXT STEPS:
    
    1. Review the generated schemes_database.json
    2. Update app.py to load from this file
    3. Test the RAG system with new data
    
    TIP: Start with sample data, demo your system, then gradually
         add real API data for the actual implementation.
    ────────────────────────────────────────────────────────────
    """)
