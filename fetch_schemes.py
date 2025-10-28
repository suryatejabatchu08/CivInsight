"""
Script to fetch government schemes from data.gov.in API
You can expand this to fetch from multiple API endpoints
"""

import requests
import json
import pandas as pd
from tqdm import tqdm

def fetch_from_datagov_api(api_key=None):
    """
    Fetch schemes from data.gov.in APIs
    
    Steps to use:
    1. Visit https://data.gov.in/
    2. Register for a free API key
    3. Browse APIs at https://www.data.gov.in/apis
    4. Find relevant scheme APIs and add them below
    """
    
    schemes = []
    
    # Example API endpoints (you'll need to find actual ones from data.gov.in)
    # Format: https://api.data.gov.in/resource/{resource_id}
    
    # Add your API key here if required
    headers = {}
    if api_key:
        headers['api-key'] = api_key
    
    # TODO: Add actual API endpoints from data.gov.in
    # Example structure:
    """
    api_endpoints = [
        {
            'url': 'https://api.data.gov.in/resource/xxxxx',
            'format': 'json',
            'limit': 1000
        }
    ]
    
    for endpoint in tqdm(api_endpoints, desc="Fetching schemes"):
        try:
            response = requests.get(endpoint['url'], headers=headers, timeout=30)
            if response.status_code == 200:
                data = response.json()
                # Process and add to schemes list
                schemes.extend(process_api_response(data))
        except Exception as e:
            print(f"Error fetching from {endpoint['url']}: {e}")
    """
    
    return schemes

def process_api_response(data):
    """
    Process API response and convert to standardized format
    """
    processed_schemes = []
    
    # This will depend on the API response structure
    # Adapt based on actual API responses
    
    return processed_schemes

def load_sample_schemes():
    """
    Load comprehensive sample schemes for demonstration
    """
    schemes = [
        # Education Schemes
        {
            "scheme_name": "Beti Bachao Beti Padhao",
            "description": "Scheme for the welfare and education of girl child. Provides financial assistance for education from primary to higher secondary level.",
            "state": "National",
            "ministry": "Ministry of Women and Child Development",
            "eligibility": "Girl child studying from class 1 to 12",
            "benefits": "Financial assistance, scholarships, and educational support",
            "category": "Education, Girl Child Welfare",
            "age_group": "6-18 years",
            "class_level": "1-12"
        },
        {
            "scheme_name": "National Scholarship Portal",
            "description": "Central government scholarship for meritorious students from economically weaker sections.",
            "state": "National",
            "ministry": "Ministry of Education",
            "eligibility": "Students from class 9 to post-graduation with family income below 8 lakhs",
            "benefits": "Scholarship ranging from 3000 to 20000 per year based on class",
            "category": "Education, Scholarship",
            "age_group": "14-25 years",
            "class_level": "9-Post Graduation"
        },
        {
            "scheme_name": "Mid Day Meal Scheme",
            "description": "Free meals provided to students in government and government-aided schools",
            "state": "National",
            "ministry": "Ministry of Education",
            "eligibility": "Students from class 1 to 8 in government schools",
            "benefits": "Free nutritious meals during school days",
            "category": "Education, Nutrition",
            "age_group": "6-14 years",
            "class_level": "1-8"
        },
        {
            "scheme_name": "Pre-Matric Scholarship for Minorities",
            "description": "Scholarship for minority community students studying in classes 1-10",
            "state": "National",
            "ministry": "Ministry of Minority Affairs",
            "eligibility": "Students from minority communities in class 1-10 with family income below 1 lakh",
            "benefits": "Financial assistance for education expenses",
            "category": "Education, Minority Welfare",
            "age_group": "6-16 years",
            "class_level": "1-10"
        },
        {
            "scheme_name": "Post-Matric Scholarship for SC Students",
            "description": "Financial assistance for SC students for post-matric education",
            "state": "National",
            "ministry": "Ministry of Social Justice and Empowerment",
            "eligibility": "SC students studying in class 11 and above with family income below 2.5 lakhs",
            "benefits": "Tuition fee and maintenance allowance",
            "category": "Education, SC Welfare",
            "age_group": "16-25 years",
            "class_level": "11-Post Graduation"
        },
        {
            "scheme_name": "Post-Matric Scholarship for ST Students",
            "description": "Financial assistance for ST students for post-matric education",
            "state": "National",
            "ministry": "Ministry of Tribal Affairs",
            "eligibility": "ST students studying in class 11 and above with family income below 2.5 lakhs",
            "benefits": "Tuition fee and maintenance allowance",
            "category": "Education, ST Welfare",
            "age_group": "16-25 years",
            "class_level": "11-Post Graduation"
        },
        {
            "scheme_name": "Post-Matric Scholarship for OBC Students",
            "description": "Financial assistance for OBC students for post-matric education",
            "state": "National",
            "ministry": "Ministry of Social Justice and Empowerment",
            "eligibility": "OBC students studying in class 11 and above with family income below 1 lakh",
            "benefits": "Tuition fee and maintenance allowance",
            "category": "Education, OBC Welfare",
            "age_group": "16-25 years",
            "class_level": "11-Post Graduation"
        },
        {
            "scheme_name": "Kasturba Gandhi Balika Vidyalaya",
            "description": "Residential schools for girls from disadvantaged groups",
            "state": "National",
            "ministry": "Ministry of Education",
            "eligibility": "Girls from class 6 to 12 from SC, ST, OBC, and minority communities",
            "benefits": "Free education, boarding, and lodging",
            "category": "Education, Girl Child Welfare",
            "age_group": "11-18 years",
            "class_level": "6-12"
        },
        {
            "scheme_name": "National Means cum Merit Scholarship",
            "description": "Scholarship for meritorious students from economically weaker sections to prevent dropout",
            "state": "National",
            "ministry": "Ministry of Education",
            "eligibility": "Students in class 9-12 with family income below 1.5 lakhs and minimum 55% marks",
            "benefits": "Rs. 12,000 per year",
            "category": "Education, Merit Scholarship",
            "age_group": "14-18 years",
            "class_level": "9-12"
        },
        {
            "scheme_name": "Prime Minister's Scholarship Scheme",
            "description": "Scholarship for wards of police personnel, railway employees, and armed forces",
            "state": "National",
            "ministry": "Ministry of Home Affairs",
            "eligibility": "Children of police personnel/ex-personnel studying in class 12 and above",
            "benefits": "Rs. 2000-3000 per month for professional courses",
            "category": "Education, Special Category",
            "age_group": "17-25 years",
            "class_level": "12-Post Graduation"
        },
        {
            "scheme_name": "Sukanya Samriddhi Yojana",
            "description": "Savings scheme for girl child with attractive interest rates and tax benefits",
            "state": "National",
            "ministry": "Ministry of Finance",
            "eligibility": "Girl child below 10 years",
            "benefits": "High interest rate, tax benefits, financial security",
            "category": "Financial, Girl Child Welfare",
            "age_group": "0-10 years",
            "class_level": "N/A"
        },
        {
            "scheme_name": "Pragati Scholarship for Girls",
            "description": "AICTE scholarship for girl students pursuing technical education",
            "state": "National",
            "ministry": "AICTE",
            "eligibility": "Girl students in technical degree/diploma courses with family income below 8 lakhs",
            "benefits": "Rs. 30,000 per year for degree, Rs. 20,000 for diploma",
            "category": "Education, Girl Child Welfare, Technical Education",
            "age_group": "17-25 years",
            "class_level": "Technical Degree/Diploma"
        },
        {
            "scheme_name": "Saksham Scholarship",
            "description": "AICTE scholarship for differently-abled students",
            "state": "National",
            "ministry": "AICTE",
            "eligibility": "Differently-abled students in technical courses with family income below 8 lakhs",
            "benefits": "Rs. 50,000 per year",
            "category": "Education, Differently-abled Welfare",
            "age_group": "17-25 years",
            "class_level": "Technical Degree/Diploma"
        },
        {
            "scheme_name": "Central Sector Scholarship Scheme",
            "description": "Scholarship for students from class 12 onwards based on marks",
            "state": "National",
            "ministry": "Ministry of Education",
            "eligibility": "Students securing 80th percentile in class 12 with family income below 4.5 lakhs",
            "benefits": "Rs. 10,000-20,000 per year",
            "category": "Education, Merit Scholarship",
            "age_group": "17-25 years",
            "class_level": "12-Post Graduation"
        },
        {
            "scheme_name": "Free Coaching Scheme for SC/ST Students",
            "description": "Free coaching for competitive exams for SC/ST students",
            "state": "National",
            "ministry": "Ministry of Social Justice and Empowerment",
            "eligibility": "SC/ST students preparing for competitive exams with family income below 6 lakhs",
            "benefits": "Free coaching for UPSC, banking, and other competitive exams",
            "category": "Education, SC/ST Welfare",
            "age_group": "18-35 years",
            "class_level": "Graduation and above"
        },
        # State-specific schemes (examples)
        {
            "scheme_name": "Maharashtra EBC Scholarship",
            "description": "Scholarship for Economically Backward Class students in Maharashtra",
            "state": "Maharashtra",
            "ministry": "Department of Social Justice, Maharashtra",
            "eligibility": "EBC students in Maharashtra with family income below 1 lakh",
            "benefits": "Financial assistance for education",
            "category": "Education, EBC Welfare",
            "age_group": "6-25 years",
            "class_level": "1-Post Graduation"
        },
        {
            "scheme_name": "Karnataka Vidyasiri Scholarship",
            "description": "Scholarship for students from economically weaker sections in Karnataka",
            "state": "Karnataka",
            "ministry": "Department of Social Welfare, Karnataka",
            "eligibility": "Students in Karnataka with family income below 1 lakh",
            "benefits": "Financial assistance for education expenses",
            "category": "Education, Social Welfare",
            "age_group": "6-25 years",
            "class_level": "1-Post Graduation"
        },
        {
            "scheme_name": "Tamil Nadu Dr. Ambedkar Pre-Matric Scholarship",
            "description": "Scholarship for SC students in Tamil Nadu",
            "state": "Tamil Nadu",
            "ministry": "Adi Dravidar and Tribal Welfare Department",
            "eligibility": "SC students in Tamil Nadu studying in classes 1-10",
            "benefits": "Financial assistance for education",
            "category": "Education, SC Welfare",
            "age_group": "6-16 years",
            "class_level": "1-10"
        },
        {
            "scheme_name": "West Bengal Kanyashree Prakalpa",
            "description": "Scheme to improve status and wellbeing of girls in West Bengal",
            "state": "West Bengal",
            "ministry": "Department of Women Development & Social Welfare, West Bengal",
            "eligibility": "Girls aged 13-18 in West Bengal from families with annual income below 1.2 lakhs",
            "benefits": "Annual scholarship and one-time grant at age 18",
            "category": "Education, Girl Child Welfare",
            "age_group": "13-18 years",
            "class_level": "8-12"
        },
        {
            "scheme_name": "Telangana Minority Welfare Scholarship",
            "description": "Scholarship for minority students in Telangana",
            "state": "Telangana",
            "ministry": "Minority Welfare Department, Telangana",
            "eligibility": "Minority students in Telangana with family income below 2 lakhs",
            "benefits": "Financial assistance for education",
            "category": "Education, Minority Welfare",
            "age_group": "6-25 years",
            "class_level": "1-Post Graduation"
        }
    ]
    
    return schemes

def save_schemes_to_json(schemes, filename="schemes_data.json"):
    """
    Save schemes to JSON file
    """
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(schemes, f, indent=2, ensure_ascii=False)
    print(f"Saved {len(schemes)} schemes to {filename}")

if __name__ == "__main__":
    # Load sample schemes
    schemes = load_sample_schemes()
    
    # You can add API fetching here
    # api_schemes = fetch_from_datagov_api(api_key="YOUR_API_KEY")
    # schemes.extend(api_schemes)
    
    # Save to JSON
    save_schemes_to_json(schemes)
    
    # Display summary
    df = pd.DataFrame(schemes)
    print(f"\nTotal schemes: {len(schemes)}")
    print(f"\nSchemes by state:")
    print(df['state'].value_counts())
    print(f"\nSchemes by category:")
    print(df['category'].value_counts())
