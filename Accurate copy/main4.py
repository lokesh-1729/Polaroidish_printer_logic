from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from fastapi.staticfiles import StaticFiles

import os
import io
import time
import uuid
import base64
import threading
import httpx

import win32print
import win32ui

from PIL import Image, ImageWin
from concurrent.futures import ThreadPoolExecutor


# =========================================================
# APP SETUP
# =========================================================

app = FastAPI(title="Optimized Polaroid Printer")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)




# templates = Jinja2Templates(directory="templates")

EXTERNAL_API_BASE = "https://polaroidis-website.replit.app/api/orders"

TEMP_DIR = "temp_prints"

os.makedirs(TEMP_DIR, exist_ok=True)
 
print_lock = threading.Lock()

executor = ThreadPoolExecutor(max_workers=4)


# =========================================================
# REQUEST MODEL
# =========================================================

class OrderRequest(BaseModel):
    order_code: str


# =========================================================
# IMAGE PROCESSING
# =========================================================

def process_image_in_memory(base64_data):

    # =====================================================
    # REMOVE BASE64 HEADER
    # =====================================================

    if base64_data.startswith("data:"):
        base64_data = base64_data.split(",", 1)[1]

    # =====================================================
    # LOAD IMAGE DIRECTLY IN MEMORY
    # =====================================================

    image_bytes = base64.b64decode(base64_data)

    img = Image.open(
        io.BytesIO(image_bytes)
    ).convert("RGB")

    width, height = img.size

    print(f"\nProcessing Image: {width}x{height}")

    # =====================================================
    # ORIGINAL VALUES
    # =====================================================

    start_y = 846
    end_y = 895

    crop_height = end_y - start_y

    middle_duplicate_y = 890
    bottom_gap = 940

    # =====================================================
    # SPLIT IMAGE
    # =====================================================

    top_part = img.crop(
        (0, 0, width, start_y)
    )

    cropped_strip = img.crop(
        (0, start_y, width, end_y)
    )

    bottom_part = img.crop(
        (0, end_y, width, height)
    )

    top_height = start_y

    bottom_height = height - end_y

    # =====================================================
    # CREATE FINAL IMAGE
    # =====================================================

    new_img = Image.new(
        "RGB",
        (width, height)
    )

    # =====================================================
    # PASTE TOP
    # =====================================================

    new_img.paste(
        top_part,
        (0, 0)
    )

    # =====================================================
    # SHIFT BOTTOM UPWARD
    # =====================================================

    new_img.paste(
        bottom_part,
        (0, top_height)
    )

    # =====================================================
    # APPEND STRIP AT BOTTOM
    # =====================================================

    appended_bottom_y = (
        top_height + bottom_height
    )

    new_img.paste(
        cropped_strip,
        (0, appended_bottom_y)
    )

    # =====================================================
    # DUPLICATE STRIPS
    # =====================================================

    new_img.paste(
        cropped_strip,
        (0, middle_duplicate_y)
    )

    bottom_duplicate_y = (
        height
        - crop_height
        - bottom_gap
    )

    new_img.paste(
        cropped_strip,
        (0, bottom_duplicate_y)
    )

    # =====================================================
    # EXTRA DUPLICATES
    # =====================================================

    new_img.paste(cropped_strip, (0, 1688))

    new_img.paste(cropped_strip, (0, 782))

    # =====================================================
    # DONE
    # =====================================================

    return new_img


# =========================================================
# SAVE FINAL PNG TEMPORARILY
# =========================================================

def save_temp_png(img):

    filename = f"{uuid.uuid4()}.png"

    output_path = os.path.join(
        TEMP_DIR,
        filename
    )

    img.save(
        output_path,
        format="PNG"
    )

    print(f"Saved Temp PNG: {output_path}")

    return output_path


# =========================================================
# PRINT IMAGE
# =========================================================

def print_image(file_path):

    try:

        printer_name = (
            win32print.GetDefaultPrinter()
        )

        print(f"\nPrinting: {file_path}")

        print(f"Printer: {printer_name}")

        # =================================================
        # CREATE PRINTER DC
        # =================================================

        hdc = win32ui.CreateDC()

        hdc.CreatePrinterDC(printer_name)

        hdc.StartDoc(file_path)

        hdc.StartPage()

        # =================================================
        # OPEN IMAGE
        # =================================================

        bmp = Image.open(file_path)

        # =================================================
        # LANDSCAPE
        # =================================================

        bmp = bmp.rotate(
            90,
            expand=True
        )

        # =================================================
        # DPI
        # =================================================

        dpi_x = hdc.GetDeviceCaps(88)

        dpi_y = hdc.GetDeviceCaps(90)

        target_width_pixels = int(6 * dpi_x)

        target_height_pixels = int(4 * dpi_y)

        # =================================================
        # SCALE
        # =================================================

        scale = min(
            target_width_pixels / bmp.size[0],
            target_height_pixels / bmp.size[1]
        )

        new_size = (
            int(bmp.size[0] * scale),
            int(bmp.size[1] * scale)
        )

        # =================================================
        # KEEP LANCZOS
        # =================================================

        bmp = bmp.resize(
            new_size,
            Image.Resampling.LANCZOS
        )

        # =================================================
        # PRINTER SIZE
        # =================================================

        printer_size = (
            hdc.GetDeviceCaps(110),
            hdc.GetDeviceCaps(111)
        )

        x1 = int(
            (printer_size[0] - new_size[0]) / 2
        )

        y1 = int(
            (printer_size[1] - new_size[1]) / 2
        )

        # =================================================
        # FIX:
        # REMOVE WHITE LINE ON RIGHT
        # =================================================

        shift = 12

        x1 = max(0, x1 - shift)

        x2 = x1 + new_size[0]

        y2 = y1 + new_size[1]

        # =================================================
        # DRAW TO PRINTER
        # =================================================

        dib = ImageWin.Dib(bmp)

        dib.draw(
            hdc.GetHandleOutput(),
            (x1, y1, x2, y2)
        )

        # =================================================
        # END PRINT
        # =================================================

        hdc.EndPage()

        hdc.EndDoc()

        hdc.DeleteDC()

        print(f"Printed Successfully: {file_path}")

        # =================================================
        # WAIT FOR SPOOLER
        # =================================================

        time.sleep(1)

        # =================================================
        # DELETE TEMP FILE
        # =================================================

        if os.path.exists(file_path):

            os.remove(file_path)

            print(f"Deleted Temp File: {file_path}")

    except Exception as e:

        print(f"PRINT ERROR: {e}")


# =========================================================
# BACKGROUND PRINT TASK
# =========================================================

def background_print(order_code):

    try:

        print(f"\n========== ORDER ==========")

        print(f"Order Code: {order_code}")

        # =================================================
        # FETCH API
        # =================================================

        response = httpx.get(
            f"{EXTERNAL_API_BASE}/{order_code}",
            timeout=30.0
        )

        if response.status_code == 404:

            print("Order not found")

            return

        response.raise_for_status()

        data = response.json()

        collages = data.get("collages", [])

        print(f"Total Images: {len(collages)}")

        # =================================================
        # PROCESS ONE BY ONE
        # PRINT IMMEDIATELY
        # =================================================

        for idx, collage in enumerate(collages):

            print(f"\nProcessing Image {idx+1}")

            base64_data = (
                collage.get("imageData")
                or collage.get("imagedata")
                or collage.get("data")
                or collage.get("image")
            )

            if not base64_data:

                print("No image data found")

                continue

            # =============================================
            # PROCESS IN MEMORY
            # =============================================

            processed_img = process_image_in_memory(
                base64_data
            )

            # =============================================
            # SAVE FINAL JPEG ONLY
            # =============================================
            png_path = save_temp_png(processed_img)

            # =============================================
            # SEND IMMEDIATELY TO PRINTER
            # =============================================

            executor.submit(
                print_image,
                png_path
            )

    except Exception as e:

        print(f"BACKGROUND ERROR: {e}")


# =========================================================
# HOME
# =========================================================




# @app.get("/", response_class=HTMLResponse)
# def home(request: Request):

#     return templates.TemplateResponse(
#         "index.html",
#         {"request": request}
#     )


# =========================================================
# ORDER INFO
# =========================================================

@app.get("/api/order-info/{order_code}")
async def order_info(order_code: str):

    try:

        response = httpx.get(
            f"{EXTERNAL_API_BASE}/{order_code}",
            timeout=30.0
        )

        if response.status_code == 404:

            raise HTTPException(
                status_code=404,
                detail="Order not found"
            )

        data = response.json()

        collages = data.get("collages", [])

        image_count = len(collages)

        return {
            "success": True,
            "image_count": image_count,
            "duration": image_count * 8
        }

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )


# =========================================================
# PROCESS
# =========================================================

@app.post("/process")
async def process_order(req: OrderRequest):

    if print_lock.locked():

        return {
            "status": "busy",
            "message": "Printer busy"
        }

    with print_lock:

        threading.Thread(
            target=background_print,
            args=(req.order_code,),
            daemon=True
        ).start()

        return {
            "status": "success",
            "message": "Printing started"
        }

app.mount("/",StaticFiles(directory="static",html=True),name="static")
# =========================================================
# RUN SERVER
# =========================================================

if __name__ == "__main__":

    import uvicorn

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000
    )