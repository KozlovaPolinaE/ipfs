import hashlib
import json
import os

import httpx
from fastapi import FastAPI, File, UploadFile, Request, HTTPException
from fastapi.responses import Response
from sqlalchemy import create_engine, Column, String, LargeBinary
from sqlalchemy.orm import declarative_base, sessionmaker

CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", 256 * 1024))
IPFS_PEER = os.getenv("IPFS_PEER", "")
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///data/ipfs.db")

connect_args = {"check_same_thread": False} if "sqlite" in DATABASE_URL else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)
Session = sessionmaker(bind=engine)
Base = declarative_base()


class Block(Base):
    __tablename__ = "blocks"
    cid = Column(String, primary_key=True)
    data = Column(LargeBinary, nullable=False)


class Manifest(Base):
    __tablename__ = "manifests"
    cid = Column(String, primary_key=True)
    body = Column(String, nullable=False)


os.makedirs("data", exist_ok=True)
Base.metadata.create_all(engine)


def chunk_file(data: bytes) -> list[bytes]:
    return [data[i:i + CHUNK_SIZE] for i in range(0, len(data), CHUNK_SIZE)] or [b""]


def compute_cid(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def make_manifest(chunks: list[bytes]) -> dict:
    return {"chunks": [compute_cid(c) for c in chunks]}


def manifest_cid(manifest: dict) -> str:
    body = json.dumps(manifest, sort_keys=True).encode()
    return compute_cid(body)


def assemble(chunks: list[bytes], manifest: dict) -> bytes:
    table = {compute_cid(c): c for c in chunks}
    return b"".join(table[cid] for cid in manifest["chunks"])


# ---------- БД ----------
def save_block(cid: str, data: bytes):
    db = Session()
    if not db.get(Block, cid):
        db.add(Block(cid=cid, data=data))
        db.commit()
    db.close()


def get_block(cid: str):
    db = Session()
    b = db.get(Block, cid)
    db.close()
    return b.data if b else None


def save_manifest(cid: str, manifest: dict):
    db = Session()
    if not db.get(Manifest, cid):
        db.add(Manifest(cid=cid, body=json.dumps(manifest)))
        db.commit()
    db.close()


def get_manifest(cid: str):
    db = Session()
    m = db.get(Manifest, cid)
    db.close()
    return json.loads(m.body) if m else None


# ---------- репликация ----------
def fetch_block_from_peer(cid: str):
    data = get_block(cid)
    if data:
        return data
    if IPFS_PEER:
        try:
            r = httpx.get(f"{IPFS_PEER}/blocks/{cid}", timeout=5)
            if r.status_code == 200:
                save_block(cid, r.content)
                return r.content
        except httpx.HTTPError:
            pass
    return None


def push_to_peer(manifest_cid_str: str, manifest: dict, chunks: list[bytes]):
    if not IPFS_PEER:
        return
    try:
        for c in chunks:
            httpx.put(f"{IPFS_PEER}/blocks/{compute_cid(c)}", content=c, timeout=5)
        httpx.put(f"{IPFS_PEER}/manifests/{manifest_cid_str}",
                  content=json.dumps(manifest), timeout=5)
    except httpx.HTTPError:
        pass



app = FastAPI(title="ipfs-node")


@app.put("/files")
async def put_file(file: UploadFile = File(...)):
    data = await file.read()
    chunks = chunk_file(data)
    manifest = make_manifest(chunks)
    mcid = manifest_cid(manifest)

    for c in chunks:
        save_block(compute_cid(c), c)
    save_manifest(mcid, manifest)
    push_to_peer(mcid, manifest, chunks)

    return {"cid": mcid, "size": len(data), "chunks": len(chunks)}


@app.get("/files/{cid}")
def get_file(cid: str):
    manifest = get_manifest(cid)
    if not manifest:
        raise HTTPException(404, "manifest not found")

    chunks = []
    for ch_cid in manifest["chunks"]:
        c = fetch_block_from_peer(ch_cid)
        if c is None:
            raise HTTPException(404, f"chunk {ch_cid} not found")
        chunks.append(c)

    return Response(content=assemble(chunks, manifest),
                    media_type="application/octet-stream")


@app.get("/manifests/{cid}")
def get_manifest_ep(cid: str):
    m = get_manifest(cid)
    if not m:
        raise HTTPException(404, "manifest not found")
    return m


@app.put("/manifests/{cid}")
async def put_manifest_ep(cid: str, request: Request):
    body = await request.body()
    save_manifest(cid, json.loads(body))
    return {"ok": True}


@app.get("/blocks/{cid}")
def get_block_ep(cid: str):
    data = get_block(cid)
    if not data:
        raise HTTPException(404, "block not found")
    return Response(content=data, media_type="application/octet-stream")


@app.put("/blocks/{cid}")
async def put_block_ep(cid: str, request: Request):
    body = await request.body()
    save_block(cid, body)
    return {"ok": True}
