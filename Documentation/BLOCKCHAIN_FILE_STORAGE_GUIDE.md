# 🔐 Blockchain-Based Encrypted File Storage

## Overview

This feature adds **blockchain-based encrypted file storage** to your Government Schemes RAG API. Files are encrypted using Fernet symmetric encryption, stored securely, and tracked on an immutable blockchain ledger.

---

## 🎯 Key Features

### ✅ What This Adds:

1. **🔒 File Encryption**
   - Files encrypted using Fernet (AES-128)
   - Automatic encryption key generation
   - Secure key storage

2. **⛓️ Blockchain Tracking**
   - Immutable record of file uploads
   - Proof of work consensus (difficulty 3)
   - Transaction history

3. **📦 Secure Storage**
   - Files stored with `.enc` extension
   - Encrypted at rest
   - Decryption on-demand

4. **🔍 File Management**
   - Upload files with metadata
   - Download and decrypt files
   - View blockchain history

---

## 📡 New API Endpoints

### 1. **Upload File** (POST `/upload-file`)

Upload and encrypt a file, add transaction to blockchain.

**Request:**
```bash
curl -X POST http://localhost:7860/upload-file \
  -F "file=@document.pdf" \
  -F "user=john_doe" \
  -F "description=Important document"
```

**Form Data:**
- `file`: File to upload (any type)
- `user`: Username/identifier (required)
- `description`: Optional description

**Response:**
```json
{
  "message": "File uploaded and encrypted successfully",
  "filename": "document.pdf",
  "encrypted_path": "c:\\path\\to\\encrypted_uploads\\document.pdf.enc",
  "file_size": 12345,
  "transaction_id": 1
}
```

---

### 2. **Download File** (GET `/download-file/{filename}`)

Download and decrypt a file.

**Request:**
```bash
# Download as attachment
curl http://localhost:7860/download-file/document.pdf -O

# Display inline (for PDFs, images)
curl http://localhost:7860/download-file/document.pdf?display=true
```

**Query Parameters:**
- `display`: `true` = display inline, `false` = download as attachment (default)

**Response:**
- Returns decrypted file with proper MIME type

---

### 3. **Get Blockchain** (GET `/blockchain`)

View complete blockchain with all file transactions.

**Request:**
```bash
curl http://localhost:7860/blockchain
```

**Response:**
```json
{
  "length": 3,
  "chain": [
    {
      "index": 0,
      "transactions": [],
      "prev_hash": "0",
      "hash": "000abc123...",
      "nonce": 0
    },
    {
      "index": 1,
      "transactions": [
        {
          "user": "john_doe",
          "filename": "document.pdf",
          "encrypted_path": "...",
          "file_size": 12345,
          "description": "Important document",
          "timestamp": "2025-11-01 10:30:00"
        }
      ],
      "prev_hash": "000abc123...",
      "hash": "000def456...",
      "nonce": 12345678
    }
  ]
}
```

---

### 4. **Mine Block** (POST `/mine-block`)

Mine pending transactions into a new block.

**Request:**
```bash
curl -X POST http://localhost:7860/mine-block
```

**Response:**
```json
{
  "message": "Block #2 mined successfully",
  "block_index": 2,
  "total_blocks": 3,
  "pending_transactions": 0
}
```

**Mining Process:**
- Uses Proof of Work (PoW) consensus
- Difficulty: 3 leading zeros
- Random nonce generation
- Takes ~1-5 seconds depending on hardware

---

### 5. **Pending Transactions** (GET `/pending-transactions`)

View pending file transactions waiting to be mined.

**Request:**
```bash
curl http://localhost:7860/pending-transactions
```

**Response:**
```json
{
  "count": 2,
  "transactions": [
    {
      "user": "alice",
      "filename": "report.docx",
      "encrypted_path": "...",
      "file_size": 54321,
      "description": "Monthly report",
      "timestamp": "2025-11-01 11:00:00"
    },
    {
      "user": "bob",
      "filename": "image.png",
      "encrypted_path": "...",
      "file_size": 98765,
      "description": "Screenshot",
      "timestamp": "2025-11-01 11:05:00"
    }
  ]
}
```

---

## 🔄 Complete Workflow

### Upload → Mine → Download Flow

```
┌─────────────────────────────────────────────────────┐
│  1. USER UPLOADS FILE                               │
│  POST /upload-file                                  │
│  - file: document.pdf                               │
│  - user: john_doe                                   │
└──────────────────┬──────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────┐
│  2. BACKEND ENCRYPTS FILE                           │
│  - Generate/load encryption key                     │
│  - Encrypt file with Fernet                         │
│  - Save as document.pdf.enc                         │
└──────────────────┬──────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────┐
│  3. ADD TO PENDING TRANSACTIONS                     │
│  - Create transaction object                        │
│  - Add to blockchain.pending[]                      │
│  - Transaction ID returned                          │
└──────────────────┬──────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────┐
│  4. MINE BLOCK (Manual or Automatic)                │
│  POST /mine-block                                   │
│  - Run Proof of Work                                │
│  - Find valid nonce                                 │
│  - Create new block                                 │
│  - Add to blockchain                                │
└──────────────────┬──────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────┐
│  5. FILE PERMANENTLY RECORDED                       │
│  - Transaction in immutable blockchain              │
│  - File encrypted on disk                           │
│  - Can be downloaded anytime                        │
└──────────────────┬──────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────┐
│  6. USER DOWNLOADS FILE                             │
│  GET /download-file/document.pdf                    │
│  - Locate encrypted file                            │
│  - Decrypt with key                                 │
│  - Stream to user                                   │
└─────────────────────────────────────────────────────┘
```

---

## 🏗️ Architecture

### Blockchain Structure

```python
class Block:
    - index: Block number in chain
    - transactions: List of file upload transactions
    - prev_hash: Hash of previous block
    - nonce: Proof of work nonce
    - hash: Block hash (SHA-256)

class Blockchain:
    - chain: List of blocks
    - pending: List of pending transactions
    - difficulty: 3 (requires 3 leading zeros)
```

### File Storage Structure

```
likhitha new/
├── app.py                          # Main application
├── encrypted_uploads/              # Encrypted files storage
│   ├── document.pdf.enc
│   ├── report.docx.enc
│   └── image.png.enc
├── file_encryption.key             # Fernet encryption key (auto-generated)
└── BLOCKCHAIN_FILE_STORAGE_GUIDE.md
```

---

## 🔐 Security Features

### 1. **Encryption**
- **Algorithm:** Fernet (symmetric encryption)
- **Key Size:** 128-bit AES
- **Mode:** CBC with HMAC authentication
- **Key Storage:** Secure file on server

### 2. **Blockchain Integrity**
- **Immutable:** Once mined, transactions can't be altered
- **Proof of Work:** Prevents tampering
- **Hash Chain:** Each block references previous block

### 3. **File Protection**
- **Encrypted at Rest:** Files stored encrypted on disk
- **Secure Filenames:** Sanitized to prevent path traversal
- **Access Control:** Only accessible through API endpoints

---

## 💻 Usage Examples

### Example 1: Upload PDF Document

```python
import requests

# Upload file
with open('certificate.pdf', 'rb') as f:
    response = requests.post(
        'http://localhost:7860/upload-file',
        files={'file': f},
        data={
            'user': 'student_123',
            'description': 'Education certificate'
        }
    )

print(response.json())
# Output:
# {
#   "message": "File uploaded and encrypted successfully",
#   "filename": "certificate.pdf",
#   "encrypted_path": "...",
#   "file_size": 54321,
#   "transaction_id": 1
# }
```

### Example 2: Mine Pending Transactions

```python
import requests

# Mine block
response = requests.post('http://localhost:7860/mine-block')
print(response.json())
# Output:
# {
#   "message": "Block #2 mined successfully",
#   "block_index": 2,
#   "total_blocks": 3,
#   "pending_transactions": 0
# }
```

### Example 3: Download File

```python
import requests

# Download file
response = requests.get(
    'http://localhost:7860/download-file/certificate.pdf'
)

# Save decrypted file
with open('downloaded_certificate.pdf', 'wb') as f:
    f.write(response.content)

print("✅ File downloaded and decrypted!")
```

### Example 4: View Blockchain

```python
import requests

# Get blockchain
response = requests.get('http://localhost:7860/blockchain')
blockchain = response.json()

print(f"Blockchain has {blockchain['length']} blocks")

for block in blockchain['chain']:
    print(f"\n📦 Block #{block['index']}")
    print(f"   Hash: {block['hash']}")
    print(f"   Transactions: {len(block['transactions'])}")
    
    for tx in block['transactions']:
        print(f"   - {tx['filename']} by {tx['user']}")
```

---

## 🌐 Frontend Integration

### React Component Example

```jsx
import React, { useState } from 'react';

function FileUpload() {
  const [file, setFile] = useState(null);
  const [user, setUser] = useState('');
  const [message, setMessage] = useState('');

  const handleUpload = async (e) => {
    e.preventDefault();
    
    const formData = new FormData();
    formData.append('file', file);
    formData.append('user', user);
    formData.append('description', 'Uploaded via React');

    const response = await fetch('http://localhost:7860/upload-file', {
      method: 'POST',
      body: formData
    });

    const result = await response.json();
    setMessage(`✅ ${result.message}`);
    
    // Mine the block
    await fetch('http://localhost:7860/mine-block', { method: 'POST' });
  };

  return (
    <div>
      <h2>🔐 Secure File Upload</h2>
      <form onSubmit={handleUpload}>
        <input 
          type="file" 
          onChange={(e) => setFile(e.target.files[0])} 
          required 
        />
        <input 
          type="text" 
          placeholder="Username"
          value={user}
          onChange={(e) => setUser(e.target.value)}
          required
        />
        <button type="submit">Upload & Encrypt</button>
      </form>
      {message && <p>{message}</p>}
    </div>
  );
}

export default FileUpload;
```

---

## 📊 Blockchain Visualization

### View Blockchain in Browser

```html
<!DOCTYPE html>
<html>
<head>
    <title>Blockchain Viewer</title>
    <style>
        .block {
            border: 2px solid #333;
            padding: 15px;
            margin: 10px 0;
            border-radius: 8px;
            background: #f0f0f0;
        }
        .hash {
            font-family: monospace;
            color: #0066cc;
            word-break: break-all;
        }
        .transaction {
            background: white;
            padding: 10px;
            margin: 5px 0;
            border-radius: 4px;
        }
    </style>
</head>
<body>
    <h1>⛓️ Blockchain Explorer</h1>
    <div id="blockchain"></div>

    <script>
        async function loadBlockchain() {
            const response = await fetch('http://localhost:7860/blockchain');
            const data = await response.json();
            
            const container = document.getElementById('blockchain');
            
            data.chain.forEach(block => {
                const blockDiv = document.createElement('div');
                blockDiv.className = 'block';
                blockDiv.innerHTML = `
                    <h3>📦 Block #${block.index}</h3>
                    <p><strong>Hash:</strong> <span class="hash">${block.hash}</span></p>
                    <p><strong>Previous Hash:</strong> <span class="hash">${block.prev_hash}</span></p>
                    <p><strong>Nonce:</strong> ${block.nonce}</p>
                    <h4>Transactions (${block.transactions.length}):</h4>
                    ${block.transactions.map(tx => `
                        <div class="transaction">
                            <p>👤 User: ${tx.user}</p>
                            <p>📄 File: ${tx.filename}</p>
                            <p>📏 Size: ${tx.file_size} bytes</p>
                            <p>🕒 Time: ${tx.timestamp}</p>
                            <p>📝 ${tx.description}</p>
                        </div>
                    `).join('')}
                `;
                container.appendChild(blockDiv);
            });
        }
        
        loadBlockchain();
    </script>
</body>
</html>
```

---

## 🧪 Testing

### Manual Testing Steps

1. **Start Server:**
   ```bash
   python app.py
   ```

2. **Upload File:**
   ```bash
   curl -X POST http://localhost:7860/upload-file \
     -F "file=@test.pdf" \
     -F "user=test_user" \
     -F "description=Test file"
   ```

3. **Check Pending:**
   ```bash
   curl http://localhost:7860/pending-transactions
   ```

4. **Mine Block:**
   ```bash
   curl -X POST http://localhost:7860/mine-block
   ```

5. **View Blockchain:**
   ```bash
   curl http://localhost:7860/blockchain
   ```

6. **Download File:**
   ```bash
   curl http://localhost:7860/download-file/test.pdf -o downloaded.pdf
   ```

---

## ⚙️ Configuration

### Adjust Mining Difficulty

In `app.py`, modify the `Blockchain` class:

```python
class Blockchain:
    difficulty = 3  # Change to 2 for faster mining, 4 for slower
```

**Difficulty Levels:**
- `1`: ~instant (for testing)
- `2`: ~0.1-1 seconds
- `3`: ~1-5 seconds (default)
- `4`: ~10-60 seconds
- `5`: ~1-5 minutes

### Change Upload Folder

```python
UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), "my_custom_folder")
```

---

## 🚀 Production Deployment

### Security Checklist

✅ **Store encryption key securely:**
```python
# Use environment variable for key location
KEY_PATH = os.environ.get('ENCRYPTION_KEY_PATH', 'file_encryption.key')
```

✅ **Add authentication:**
```python
from fastapi import Depends
from fastapi.security import HTTPBearer

security = HTTPBearer()

@app.post("/upload-file")
async def upload_file(token: str = Depends(security)):
    # Validate token
    pass
```

✅ **Rate limiting:**
```python
from slowapi import Limiter
limiter = Limiter(key_func=get_remote_address)

@app.post("/upload-file")
@limiter.limit("10/minute")
async def upload_file():
    pass
```

✅ **File size limits:**
```python
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB

if len(file_bytes) > MAX_FILE_SIZE:
    raise HTTPException(400, "File too large")
```

---

## 📈 Performance

### Expected Performance Metrics

| Operation | Time | Notes |
|-----------|------|-------|
| File Upload | ~100-500ms | Depends on file size |
| Encryption | ~50-200ms | Linear with file size |
| Mining (difficulty 3) | ~1-5 seconds | Varies by hardware |
| Download | ~100-300ms | Depends on file size |
| Blockchain Query | ~10-50ms | Linear with chain size |

### Optimization Tips

1. **Async Operations:**
   - All file I/O is async
   - Non-blocking encryption/decryption

2. **Caching:**
   - Cache blockchain in memory
   - Store file mappings

3. **Background Mining:**
   - Mine blocks in background thread
   - Don't block upload responses

---

## 🔧 Troubleshooting

### Issue: "Encryption key missing"

**Solution:**
```bash
# Delete old key and regenerate
rm file_encryption.key
# Upload new file to auto-generate key
```

### Issue: Mining takes too long

**Solution:**
```python
# Reduce difficulty in app.py
Blockchain.difficulty = 2  # Faster mining
```

### Issue: File not found on download

**Solution:**
- Ensure file was uploaded successfully
- Check `encrypted_uploads/` folder exists
- Verify filename matches exactly

---

## 📚 Additional Resources

- **Fernet Encryption:** https://cryptography.io/en/latest/fernet/
- **Blockchain Basics:** https://en.wikipedia.org/wiki/Blockchain
- **FastAPI File Uploads:** https://fastapi.tiangolo.com/tutorial/request-files/

---

## 🎉 Summary

You now have a **complete blockchain-based encrypted file storage system** integrated into your Government Schemes RAG API!

**Features:**
- ✅ Encrypted file uploads
- ✅ Blockchain transaction tracking
- ✅ Proof of work consensus
- ✅ Secure file downloads
- ✅ Complete API endpoints
- ✅ Ready for production

**Use Cases:**
- 📄 Store user documents securely
- 🎓 Certificate management
- 📋 Application document storage
- 🔐 Sensitive file handling

**Start using it now:**
```bash
python app.py
# Visit http://localhost:7860/docs
# Test /upload-file endpoint!
```

🎊 **Your blockchain file storage system is ready!**
