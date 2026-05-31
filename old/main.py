from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import os
import time
from threading import Lock

from image_pipeline import process_order_images
from printer import print_image


# 🔒 Lock to prevent multiple prints
print_lock = Lock()

app = FastAPI()

# ✅ CORS (safe even if not needed)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ✅ Templates
templates = Jinja2Templates(directory="templates")


# 🔹 Request model (instead of Form)
class OrderRequest(BaseModel):
    order_code: str


# 🔹 Print + delete
def print_and_cleanup(file_paths, orientation="landscape"):
    for file_path in file_paths:
        try:
            print_image(file_path, orientation=orientation)

            time.sleep(1)  # give printer time

            os.remove(file_path)
            print(f"🗑️ Deleted {file_path}")

        except Exception as e:
            print(f"Error printing {file_path}: {e}")


# 🔹 UI Page
@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse("index.html", request=request)


# 🔹 API Endpoint (JSON based)
@app.post("/process")
def process_order(req: OrderRequest):
    if print_lock.locked():
        return {"status": "busy", "message": "Printer is busy. Please wait."}

    with print_lock:
        try:
            files = process_order_images(req.order_code, shift_pixels=40)

            if not files:
                return {"status": "error", "message": "No images found"}

            print_and_cleanup(files)

            return {"status": "success", "message": f"Printed {len(files)} images"}

        except Exception as e:
            return {"status": "error", "message": str(e)}