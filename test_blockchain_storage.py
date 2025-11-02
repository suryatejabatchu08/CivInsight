"""
Test script for Blockchain File Storage endpoints

This script tests:
1. File upload with encryption
2. Blockchain verification
3. Mining blocks
4. File download and decryption
5. Pending transactions

Run this after starting the server: python app.py
"""

import requests
import json
import os

API_URL = "http://localhost:7860"

def print_section(title):
    """Print section header"""
    print("\n" + "="*60)
    print(f"  {title}")
    print("="*60 + "\n")

def test_file_upload():
    """Test file upload endpoint"""
    print_section("TEST 1: File Upload")
    
    # Create a test file
    test_content = "This is a test document for blockchain storage.\nIt contains sensitive information."
    test_filename = "test_document.txt"
    
    with open(test_filename, 'w') as f:
        f.write(test_content)
    
    print(f"📝 Created test file: {test_filename}")
    
    # Upload file
    with open(test_filename, 'rb') as f:
        response = requests.post(
            f"{API_URL}/upload-file",
            files={'file': f},
            data={
                'user': 'test_user_123',
                'description': 'Test document for blockchain storage'
            }
        )
    
    if response.status_code == 200:
        result = response.json()
        print("✅ File uploaded successfully!")
        print(json.dumps(result, indent=2))
        return result['filename']
    else:
        print(f"❌ Upload failed: {response.status_code}")
        print(response.text)
        return None

def test_pending_transactions():
    """Test pending transactions endpoint"""
    print_section("TEST 2: Pending Transactions")
    
    response = requests.get(f"{API_URL}/pending-transactions")
    
    if response.status_code == 200:
        result = response.json()
        print(f"✅ Found {result['count']} pending transaction(s)")
        print(json.dumps(result, indent=2))
    else:
        print(f"❌ Failed: {response.status_code}")

def test_mine_block():
    """Test mining endpoint"""
    print_section("TEST 3: Mine Block")
    
    print("⛏️  Starting mining process...")
    print("⏳ This may take 1-5 seconds (Proof of Work with difficulty 3)...")
    
    response = requests.post(f"{API_URL}/mine-block")
    
    if response.status_code == 200:
        result = response.json()
        print("✅ Mining completed!")
        print(json.dumps(result, indent=2))
    else:
        print(f"❌ Mining failed: {response.status_code}")

def test_blockchain():
    """Test blockchain endpoint"""
    print_section("TEST 4: View Blockchain")
    
    response = requests.get(f"{API_URL}/blockchain")
    
    if response.status_code == 200:
        result = response.json()
        print(f"✅ Blockchain has {result['length']} block(s)")
        
        for block in result['chain']:
            print(f"\n📦 Block #{block['index']}")
            print(f"   Hash: {block['hash'][:50]}...")
            print(f"   Previous Hash: {block['prev_hash'][:50]}...")
            print(f"   Nonce: {block['nonce']}")
            print(f"   Transactions: {len(block['transactions'])}")
            
            for tx in block['transactions']:
                print(f"      - {tx['filename']} by {tx['user']}")
                print(f"        Size: {tx['file_size']} bytes")
                print(f"        Description: {tx['description']}")
    else:
        print(f"❌ Failed: {response.status_code}")

def test_file_download(filename):
    """Test file download endpoint"""
    print_section("TEST 5: File Download & Decryption")
    
    if not filename:
        print("⚠️  Skipping download test (no file uploaded)")
        return
    
    print(f"📥 Downloading file: {filename}")
    
    response = requests.get(f"{API_URL}/download-file/{filename}")
    
    if response.status_code == 200:
        # Save downloaded file
        downloaded_filename = f"downloaded_{filename}"
        with open(downloaded_filename, 'wb') as f:
            f.write(response.content)
        
        print(f"✅ File downloaded and decrypted!")
        print(f"   Saved as: {downloaded_filename}")
        print(f"   Size: {len(response.content)} bytes")
        
        # Show content if it's text
        if filename.endswith('.txt'):
            print(f"\n📄 Content:")
            print("-" * 60)
            print(response.content.decode('utf-8'))
            print("-" * 60)
        
        # Cleanup
        if os.path.exists(downloaded_filename):
            os.remove(downloaded_filename)
            print(f"🗑️  Cleaned up: {downloaded_filename}")
    else:
        print(f"❌ Download failed: {response.status_code}")
        print(response.text)

def test_multiple_uploads():
    """Test multiple file uploads"""
    print_section("TEST 6: Multiple File Uploads")
    
    files_to_upload = [
        ("document1.txt", "This is document 1", "user_alice", "Alice's document"),
        ("document2.txt", "This is document 2", "user_bob", "Bob's document"),
        ("document3.txt", "This is document 3", "user_charlie", "Charlie's document"),
    ]
    
    uploaded_files = []
    
    for filename, content, user, description in files_to_upload:
        # Create file
        with open(filename, 'w') as f:
            f.write(content)
        
        # Upload
        with open(filename, 'rb') as f:
            response = requests.post(
                f"{API_URL}/upload-file",
                files={'file': f},
                data={'user': user, 'description': description}
            )
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Uploaded: {filename} by {user}")
            uploaded_files.append(filename)
        else:
            print(f"❌ Failed: {filename}")
        
        # Cleanup
        if os.path.exists(filename):
            os.remove(filename)
    
    print(f"\n📊 Total uploaded: {len(uploaded_files)}/3 files")
    
    # Check pending
    response = requests.get(f"{API_URL}/pending-transactions")
    if response.status_code == 200:
        result = response.json()
        print(f"📋 Pending transactions: {result['count']}")

def cleanup():
    """Cleanup test files"""
    test_files = ["test_document.txt", "downloaded_test_document.txt"]
    for f in test_files:
        if os.path.exists(f):
            os.remove(f)
            print(f"🗑️  Cleaned up: {f}")

def main():
    """Run all tests"""
    print("\n" + "🔐" * 30)
    print("  BLOCKCHAIN FILE STORAGE TEST SUITE")
    print("🔐" * 30)
    
    try:
        # Test 1: Upload single file
        uploaded_filename = test_file_upload()
        
        # Test 2: Check pending transactions
        test_pending_transactions()
        
        # Test 3: Mine the block
        test_mine_block()
        
        # Test 4: View blockchain
        test_blockchain()
        
        # Test 5: Download file
        test_file_download(uploaded_filename)
        
        # Test 6: Upload multiple files
        test_multiple_uploads()
        
        # Final blockchain check
        print_section("FINAL: Blockchain Status")
        response = requests.get(f"{API_URL}/blockchain")
        if response.status_code == 200:
            result = response.json()
            print(f"⛓️  Total blocks: {result['length']}")
            
            total_transactions = sum(len(block['transactions']) for block in result['chain'])
            print(f"📊 Total transactions: {total_transactions}")
        
        # Check pending
        response = requests.get(f"{API_URL}/pending-transactions")
        if response.status_code == 200:
            result = response.json()
            print(f"📋 Pending transactions: {result['count']}")
            
            if result['count'] > 0:
                print("\n💡 Tip: Run 'POST /mine-block' to mine pending transactions!")
        
        print("\n" + "✅" * 30)
        print("  ALL TESTS COMPLETED!")
        print("✅" * 30 + "\n")
        
    except requests.exceptions.ConnectionError:
        print("\n❌ Error: Could not connect to server")
        print("💡 Make sure the server is running: python app.py")
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")
    finally:
        cleanup()

if __name__ == "__main__":
    main()
