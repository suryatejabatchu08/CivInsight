import json
import os
import io
import mimetypes
import requests
from flask import render_template, redirect, request, send_file
from werkzeug.utils import secure_filename
from app import app
from timeit import default_timer as timer

# Optional: symmetric encryption for files at rest
from cryptography.fernet import Fernet

# Stores all the post transaction in the node
request_tx = []
#store filename
files = {}
#destiantion for upload files
UPLOAD_FOLDER = "app/static/Uploads"
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
# store  address
ADDR = "http://127.0.0.1:8800"


#create a list of requests that peers has send to upload files
def get_tx_req():
    global request_tx
    chain_addr = "{0}/chain".format(ADDR)
    resp = requests.get(chain_addr)
    if resp.status_code == 200:
        content = []
        chain = json.loads(resp.content.decode())
        for block in chain["chain"]:
            for trans in block["transactions"]:
                trans["index"] = block["index"]
                trans["hash"] = block["prev_hash"]
                content.append(trans)
        request_tx = sorted(content,key=lambda k: k["hash"],reverse=True)


# Loads and runs the home page
@app.route("/")
def index():
    get_tx_req()
    return render_template("index.html",title="FileStorage",subtitle = "A Decentralized Network for File Storage/Sharing",node_address = ADDR,request_tx = request_tx)


@app.route("/submit", methods=["POST"])
# When new transaction is created it is processed and added to transaction
def submit():
    start = timer()
    user = request.form["user"]
    up_file = request.files["v_file"]
    # Ensure upload directory exists and save using a secure filename.
    filename_secure = secure_filename(up_file.filename)
    upload_dir = os.path.join(app.root_path, "static", "Uploads")
    os.makedirs(upload_dir, exist_ok=True)
    saved_path = os.path.join(upload_dir, filename_secure)

    # Read file bytes first (so we can both save and capture file contents)
    file_bytes = up_file.read()

    # --- Encryption: load/create key and encrypt file bytes ---
    key_path = os.path.join(app.root_path, "secret.key")
    if os.path.exists(key_path):
        with open(key_path, "rb") as kf:
            key = kf.read()
    else:
        key = Fernet.generate_key()
        with open(key_path, "wb") as kf:
            kf.write(key)
    fernet = Fernet(key)
    encrypted_bytes = fernet.encrypt(file_bytes)

    # Write encrypted bytes to disk (we append .enc to indicate encryption)
    saved_path = saved_path + ".enc"
    with open(saved_path, "wb") as f:
        f.write(encrypted_bytes)

    # Add the file to the dictionary so download route can find it. Keep the
    # original filename as the key (the UI may reference that), but map it to
    # the actual saved path on disk (encrypted file path).
    files[up_file.filename] = saved_path

    # Determine the size of the saved file in bytes
    file_states = os.stat(saved_path).st_size

    # Create a transaction object. Store file bytes as a string representation
    # (existing code used str(stream.read()), so keep similar behavior).
    post_object = {
        "user": user,  # user name
        "v_file": up_file.filename,  # original filename (used as key)
        "file_data": str(file_bytes),  # file data
        "file_size": file_states  # file size
    }
   
    # Submit a new transaction
    address = "{0}/new_transaction".format(ADDR)
    requests.post(address, json=post_object)
    end = timer()
    print(end - start)
    return redirect("/")

#creates a download link for the file
@app.route("/submit/<string:variable>",methods = ["GET"])
def download_file(variable):
    # Find the encrypted file path from the in-memory map
    enc_path = files.get(variable)
    if not enc_path or not os.path.exists(enc_path):
        # Not found in-memory or on-disk
        return "File not found", 404

    # Load key and decrypt
    key_path = os.path.join(app.root_path, "secret.key")
    if not os.path.exists(key_path):
        return "Encryption key missing on server", 500
    with open(key_path, "rb") as kf:
        key = kf.read()
    fernet = Fernet(key)

    with open(enc_path, "rb") as ef:
        encrypted_bytes = ef.read()
    try:
        decrypted = fernet.decrypt(encrypted_bytes)
    except Exception:
        return "Decryption failed", 500

    # Stream the decrypted bytes back to client. If the requester supplies
    # ?display=1 we attempt to render inline (browser will display images,
    # PDFs, etc. when the correct mimetype is provided). Otherwise we
    # default to forcing download (attachment).
    display_flag = str(request.args.get("display", "0")).lower() in ("1", "true", "yes")

    data = io.BytesIO(decrypted)
    data.seek(0)

    # Guess the mime type from the original filename
    mime_type, _ = mimetypes.guess_type(variable)
    if not mime_type:
        mime_type = "application/octet-stream"

    # as_attachment False => browser will try to display inline when possible
    as_attachment = not display_flag

    # Flask 1.x uses `attachment_filename`, newer versions use `download_name`.
    # We pass the mimetype and use the compatible arg.
    return send_file(data, mimetype=mime_type, as_attachment=as_attachment, attachment_filename=variable)
