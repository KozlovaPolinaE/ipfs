import io
import os
import time

import httpx
from fastapi import FastAPI
from PIL import Image, ImageDraw

app = FastAPI(title="uploader")
IPFS_NODE = os.getenv("IPFS_NODE", "http://ipfs-node-1:8000")


def make_picture(seed: int) -> bytes:
    img = Image.new("RGB", (256, 256), "white")
    draw = ImageDraw.Draw(img)
    for i in range(0, 256, 8):
        color = ((i * seed) % 256, (i * 3) % 256, (i * 7) % 256)
        draw.line([(i, 0), (255, 255 - i)], fill=color, width=3)
    draw.text((10, 10), f"seed={seed}", fill="black")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


@app.post("/upload")
def upload(seed: int | None = None):
    seed = seed if seed is not None else int(time.time())
    data = make_picture(seed)
    r = httpx.put(f"{IPFS_NODE}/files",
                  files={"file": ("pic.png", data, "image/png")},
                  timeout=30)
    r.raise_for_status()
    return {"cid": r.json()["cid"], "size": len(data), "seed": seed}
