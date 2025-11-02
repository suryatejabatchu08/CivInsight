import io
import os
import json
import mimetypes
import requests
from fastapi import FastAPI, Request, Form, UploadFile, File, HTTPException
from fastapi.responses import RedirectResponse, StreamingResponse, JSONResponse
import aiofiles
from cryptography.fernet import Fernet
from Blockchain import Blockchain
from Block import Block


# App setup
app = FastAPI()

# blockchain instance (run single process: frontend + peer behavior combined)
blockchain = Blockchain()

# Stores mapping original filename -> encrypted path (in-memory)
files = {}

# destination for upload files (relative to package root)
UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), "static", "Uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# address of the peer blockchain node
ADDR = "http://127.0.0.1:8800"


def get_key_path():
    return os.path.join(os.path.dirname(__file__), "secret.key")


@app.get("/")
def index():
    # Redirect root to FastAPI automatic docs (Swagger UI)
    return RedirectResponse(url="/docs")


@app.post("/submit")
async def submit(request: Request, user: str = Form(...), v_file: UploadFile = File(...)):
    # Read file bytes
    file_bytes = await v_file.read()

    # Secure filename
    filename_secure = v_file.filename.replace(" ", "_")
    saved_basename = filename_secure
    saved_path = os.path.join(UPLOAD_FOLDER, saved_basename)

    # --- Encryption: load/create key and encrypt file bytes ---
    key_path = get_key_path()
    if os.path.exists(key_path):
        async with aiofiles.open(key_path, "rb") as kf:
            key = await kf.read()
    else:
        key = Fernet.generate_key()
        async with aiofiles.open(key_path, "wb") as kf:
            await kf.write(key)
    fernet = Fernet(key)
    encrypted_bytes = fernet.encrypt(file_bytes)

    # Write encrypted bytes to disk with .enc suffix
    saved_path_enc = saved_path + ".enc"
    async with aiofiles.open(saved_path_enc, "wb") as f:
        await f.write(encrypted_bytes)

    # Map original filename to encrypted path
    files[v_file.filename] = saved_path_enc

    file_states = os.path.getsize(saved_path_enc)

    post_object = {
        "user": user,
        "v_file": v_file.filename,
        "file_data": str(file_bytes),
        "file_size": file_states,
    }
    # Add transaction to local blockchain pending list
    blockchain.add_pending(post_object)
    print(f"Added pending tx for {user}: {v_file.filename}. Pending count={len(blockchain.pending)}")

    return JSONResponse(content={"detail": "uploaded", "filename": v_file.filename}, status_code=201)


@app.get("/submit/{variable}")
async def download_file(variable: str, display: str = "0"):
    # Locate encrypted file path
    enc_path = files.get(variable)
    if not enc_path or not os.path.exists(enc_path):
        # attempt to derive from secure filename (survive restarts)
        derived = os.path.join(UPLOAD_FOLDER, variable.replace(" ", "_") + ".enc")
        if os.path.exists(derived):
            enc_path = derived
        else:
            raise HTTPException(status_code=404, detail="File not found")

    key_path = get_key_path()
    if not os.path.exists(key_path):
        raise HTTPException(status_code=500, detail="Encryption key missing on server")
    async with aiofiles.open(key_path, "rb") as kf:
        key = await kf.read()
    fernet = Fernet(key)

    async with aiofiles.open(enc_path, "rb") as ef:
        encrypted_bytes = await ef.read()
    try:
        decrypted = fernet.decrypt(encrypted_bytes)
    except Exception:
        raise HTTPException(status_code=500, detail="Decryption failed")

    # Determine mime type
    mime_type, _ = mimetypes.guess_type(variable)
    if not mime_type:
        mime_type = "application/octet-stream"

    inline = str(display).lower() in ("1", "true", "yes")

    headers = {}
    disposition_type = "inline" if inline else "attachment"
    # Use RFC-compliant Content-Disposition
    headers["content-disposition"] = f"{disposition_type}; filename=\"{variable}\""

    return StreamingResponse(io.BytesIO(decrypted), media_type=mime_type, headers=headers)


# --- Blockchain API endpoints (merged so only one process is needed) ---
@app.post("/new_transaction")
async def new_transaction(request: Request):
    file_data = await request.json()
    required_fields = ["user", "v_file", "file_data", "file_size"]
    for field in required_fields:
        if not file_data.get(field):
            raise HTTPException(status_code=400, detail="Transaction does not have valid fields!")
    blockchain.add_pending(file_data)
    print(f"Received new transaction from {file_data.get('user')}, v_file={file_data.get('v_file')}")
    print(f"Pending transactions: {len(blockchain.pending)}")
    return JSONResponse(content={"detail": "success"}, status_code=201)


@app.get("/chain")
def get_chain():
    chain = []
    for block in blockchain.chain:
        chain.append(block.__dict__)
    print(f"Chain Len: {len(chain)}")
    return JSONResponse(content={"length": len(chain), "chain": chain})


@app.get("/mine")
def mine_unconfirmed_transactions():
    result = blockchain.mine()
    if result:
        return JSONResponse(content={"detail": f"Block #{result} mined successfully."})
    return JSONResponse(content={"detail": "No pending transactions to mine."})


@app.get("/pending_tx")
def get_pending_tx():
    return JSONResponse(content=blockchain.pending)


@app.post("/add_block")
async def validate_and_add_block(request: Request):
    block_data = await request.json()
    block = Block(block_data["index"], block_data["transactions"], block_data["prev_hash"])
    hashl = block_data.get("hash")
    added = blockchain.add_block(block, hashl)
    if not added:
        raise HTTPException(status_code=400, detail="The Block was discarded by the node.")
    return JSONResponse(content={"detail": "The block was added to the chain."}, status_code=201)
