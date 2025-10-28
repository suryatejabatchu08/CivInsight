import requests
from bs4 import BeautifulSoup
import fitz  # PyMuPDF
import io
import json
import os

# Groq API setup (free tier available - ultra fast!)
GROQ_API_KEY = os.getenv("GROQ_API_KEY")  # Get free key from https://console.groq.com/keys
GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"

# Rotate between multiple models to avoid rate limits
GROQ_MODELS = [
    "llama-3.3-70b-versatile",
    "llama-3.1-8b-instant",
    "mixtral-8x7b-32768",
    "gemma2-9b-it"
]
model_index = 0  # Track which model to use

def get_pdf_urls(repo_url):
    response = requests.get(repo_url)
    soup = BeautifulSoup(response.text, 'html.parser')
    pdf_files = []
    seen_files = set()  # Track unique filenames to avoid duplicates
    
    for link in soup.find_all('a'):
        href = link.get('href')
        if href and href.endswith('.pdf'):
            # Extract filename to check for duplicates (ignore "copy" versions)
            filename = href.split('/')[-1].lower()
            
            # Skip if it's a "copy" version or if we've seen a similar file
            if 'copy' in filename or '%20copy' in filename:
                continue
            
            # Create a normalized version to detect duplicates
            normalized = filename.replace('%20', ' ')
            
            if normalized not in seen_files:
                seen_files.add(normalized)
                base = "https://huggingface.co"
                # Fix: replace both /tree/ and /blob/ with /resolve/main/
                pdf_url = base + href.replace('/tree/', '/resolve/').replace('/blob/', '/resolve/')
                pdf_files.append(pdf_url)
    
    return pdf_files

def extract_text_from_pdf(pdf_url):
    try:
        pdf_resp = requests.get(pdf_url, timeout=30)
        pdf_resp.raise_for_status()
        pdf_bytes = io.BytesIO(pdf_resp.content)
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        text = ""
        for page in doc:
            text += page.get_text()
        doc.close()
        return text
    except Exception as e:
        print(f"  ⚠️ Error extracting PDF: {e}")
        return ""

def extract_fields_with_groq(text, model_idx):
    """Extract scheme fields using Groq's ultra-fast LLM API"""
    
    # Select model based on index
    current_model = GROQ_MODELS[model_idx % len(GROQ_MODELS)]
    
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": current_model,
        "messages": [
            {
                "role": "system",
                "content": "You are a helpful assistant that extracts information from government scheme descriptions. Return only valid JSON objects, no other text."
            },
            {
                "role": "user",
                "content": f"""Extract information from the following government scheme description and return ONLY a valid JSON object with these fields: scheme_name, description, state, ministry, eligibility, benefits, category, age_group, class_level.

Text:
{text[:4000]}

Return only the JSON object:"""
            }
        ],
        "temperature": 0.1,
        "max_tokens": 800,
        "response_format": {"type": "json_object"}  # Force JSON output
    }
    
    try:
        response = requests.post(GROQ_API_URL, headers=headers, json=payload, timeout=30)
        response.raise_for_status()
        result = response.json()
        
        # Extract the generated text from Groq's response
        if "choices" in result and len(result["choices"]) > 0:
            generated_text = result["choices"][0]["message"]["content"]
            
            # Try to validate and clean the JSON
            try:
                # Parse to ensure it's valid JSON
                parsed = json.loads(generated_text)
                return json.dumps(parsed, ensure_ascii=False), True
            except json.JSONDecodeError:
                # Try to extract JSON if there's extra text
                start_idx = generated_text.find('{')
                end_idx = generated_text.rfind('}') + 1
                if start_idx != -1 and end_idx > start_idx:
                    json_str = generated_text[start_idx:end_idx]
                    try:
                        parsed = json.loads(json_str)
                        return json.dumps(parsed, ensure_ascii=False), True
                    except:
                        pass
                print(f"  ⚠️ Could not parse response as JSON")
                return None, False
        
        print(f"  ⚠️ No valid response from API")
        return None, False
        
    except requests.exceptions.Timeout:
        print(f"  ⚠️ Request timeout - skipping this PDF")
        return None, False
    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 429:
            print(f"  ⚠️ Rate limit hit - waiting 5 seconds...")
            import time
            time.sleep(20)
            return None, False
        else:
            print(f"  ⚠️ HTTP Error {e.response.status_code}: {e}")
            return None, False
    except Exception as e:
        print(f"  ⚠️ Error calling Groq API: {e}")
        return None, False

def main():
    repo_url = "https://huggingface.co/datasets/shrijayan/gov_myscheme/tree/main/text_data"
    pdf_urls = get_pdf_urls(repo_url)
    all_schemes = []
    
    total_pdfs = len(pdf_urls)
    print(f"📚 Found {total_pdfs} unique PDFs to process")
    
    # Switch model every 50 PDFs to avoid rate limits
    SWITCH_EVERY = 50
    failed_count = 0

    for idx, pdf_url in enumerate(pdf_urls):  # Process all PDFs
        try:
            # Determine which model to use (rotate every SWITCH_EVERY PDFs)
            model_idx = (idx // SWITCH_EVERY) % len(GROQ_MODELS)
            current_model = GROQ_MODELS[model_idx]
            
            print(f"\nProcessing {idx+1}/{total_pdfs} [Model: {current_model}]: {pdf_url}")
            scheme_text = extract_text_from_pdf(pdf_url)
            
            if not scheme_text:
                print(f"  ⚠️ Skipping - no text extracted")
                failed_count += 1
                continue
                
            # Optionally chunk long texts
            chunk = scheme_text[:4000]   # Groq can handle larger context
            scheme_struct, success = extract_fields_with_groq(chunk, model_idx)
            
            if not success or not scheme_struct:
                print(f"  ⚠️ Failed to extract scheme data")
                failed_count += 1
                continue
            
            # Parse JSON string to object for proper JSON array
            try:
                scheme_obj = json.loads(scheme_struct)
                # Validate that it's not an empty object
                if scheme_obj and len(scheme_obj) > 0:
                    all_schemes.append(scheme_obj)
                    print(f"  ✓ Extracted: {json.dumps(scheme_obj, ensure_ascii=False)[:100]}...")
                else:
                    print(f"  ⚠️ Empty scheme data, skipping")
                    failed_count += 1
            except json.JSONDecodeError as e:
                print(f"  ⚠️ Failed to parse JSON: {e}")
                failed_count += 1
                continue
            
            # Save progress every 10 PDFs
            if (idx + 1) % 10 == 0:
                print(f"\n💾 Auto-saving progress... ({len(all_schemes)} schemes, {failed_count} failed)")
                with open("schemes_extracted.json", "w", encoding='utf-8') as f:
                    json.dump(all_schemes, f, ensure_ascii=False, indent=2)
            
            # Notify model switch
            if (idx + 1) % SWITCH_EVERY == 0:
                print(f"   🔄 Switching to next model for rate limit avoidance...")
                
        except KeyboardInterrupt:
            print(f"\n\n⚠️ Interrupted by user. Saving progress...")
            with open("schemes_extracted.json", "w", encoding='utf-8') as f:
                json.dump(all_schemes, f, ensure_ascii=False, indent=2)
            print(f"✅ Saved {len(all_schemes)} schemes before exit")
            break
        except Exception as e:
            print(f"  ⚠️ Unexpected error: {e}")
            failed_count += 1
            continue

    # Final save
    with open("schemes_extracted.json", "w", encoding='utf-8') as f:
        json.dump(all_schemes, f, ensure_ascii=False, indent=2)

    print(f"\n🎉 Done! Extracted {len(all_schemes)} schemes to schemes_extracted.json")
    print(f"📊 Success: {len(all_schemes)}, Failed: {failed_count}, Total: {total_pdfs}")

if __name__ == "__main__":
    main()
