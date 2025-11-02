#import libraries
import json
import uvicorn
from Blockchain import Blockchain
from Block import Block
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse, PlainTextResponse


# FastAPI app
app = FastAPI()

# blockchain object
blockchain = Blockchain()
# peers list (not used heavily here but kept for parity)
peers = []


@app.post("/new_transaction")
async def new_transaction(request: Request):
    file_data = await request.json()
    required_fields = ["user", "v_file", "file_data", "file_size"]
    for field in required_fields:
        if not file_data.get(field):
            raise HTTPException(status_code=400, detail="Transaction does not have valid fields!")
    blockchain.add_pending(file_data)
    # debug log: show pending tx count and latest entry
    try:
        print(f"Received new transaction from {file_data.get('user')}, v_file={file_data.get('v_file')}")
        print(f"Pending transactions: {len(blockchain.pending)}")
    except Exception:
        pass
    return PlainTextResponse(content="Success", status_code=201)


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
        return PlainTextResponse(content=f"Block #{result} mined successfully.", status_code=200)
    return PlainTextResponse(content="No pending transactions to mine.", status_code=200)


@app.get("/pending_tx")
def get_pending_tx():
    return JSONResponse(content=blockchain.pending)


@app.get("/status")
def status():
    # Quick status endpoint for debugging
    return JSONResponse(content={"pending_count": len(blockchain.pending), "chain_length": len(blockchain.chain)})


@app.post("/add_block")
async def validate_and_add_block(request: Request):
    block_data = await request.json()
    block = Block(block_data["index"], block_data["transactions"], block_data["prev_hash"])
    hashl = block_data.get("hash")
    added = blockchain.add_block(block, hashl)
    if not added:
        raise HTTPException(status_code=400, detail="The Block was discarded by the node.")
    return PlainTextResponse(content="The block was added to the chain.", status_code=201)


if __name__ == "__main__":
    uvicorn.run("peer:app", host="127.0.0.1", port=8800, reload=True)
