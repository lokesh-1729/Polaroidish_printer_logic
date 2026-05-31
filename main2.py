from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import os
import time
import base64
import httpx
import win32print
import win32ui

from threading import Lock
from PIL import Image, ImageWin


# =========================================================
# APP SETUP
# =========================================================

app = FastAPI(title="Polaroidish API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

templates = Jinja2Templates(directory="templates")

print_lock = Lock()

EXTERNAL_API_BASE = "https://polaroidis-website.replit.app/api/orders"


# =========================================================
# REQUEST MODEL
# =========================================================

class OrderRequest(BaseModel):
    order_code: str


# =========================================================
# IMAGE EDITING FUNCTION
# =========================================================

def crop_middle_append_bottom(
    image_path,
    start_y,
    end_y,
    output_path
):
    """
    Original logic +
    duplicate strip placement control.

    Flow:
    1. Crop strip from middle
    2. Remove it
    3. Shift lower image upward
    4. Append strip at actual bottom
    5. Duplicate same strip in middle
    6. Duplicate same strip above bottom

    Final image size remains same.
    """

    img = Image.open(image_path)

    width, height = img.size

    print(f"Original size: {width}x{height}")

    # =====================================================
    # CONFIG VALUES
    # =====================================================

    middle_duplicate_y = 800
    bottom_gap = 65

    # =====================================================
    # ORIGINAL LOGIC
    # =====================================================

    crop_height = end_y - start_y

    # Split image into 3 parts
    top_part = img.crop((0, 0, width, start_y))

    cropped_strip = img.crop((0, start_y, width, end_y))

    bottom_part = img.crop((0, end_y, width, height))

    top_height = start_y
    bottom_height = height - end_y

    # Create new image
    new_img = Image.new("RGB", (width, height))

    # Paste top
    new_img.paste(top_part, (0, 0))

    # Shift bottom upward
    new_img.paste(bottom_part, (0, top_height))

    # Append cropped strip at actual bottom
    appended_bottom_y = top_height + bottom_height

    new_img.paste(
        cropped_strip,
        (0, appended_bottom_y)
    )

    print(f"✓ Original crop-shift logic executed")

    # =====================================================
    # NEW DUPLICATE LOGIC
    # =====================================================

    # Duplicate in middle
    new_img.paste(
        cropped_strip,
        (0, middle_duplicate_y)
    )

    print(f"✓ Duplicate strip placed at middle Y={middle_duplicate_y}")

    # Duplicate above bottom
    bottom_duplicate_y = (
        height
        - crop_height
        - bottom_gap
    )

    new_img.paste(
        cropped_strip,
        (0, bottom_duplicate_y)
    )

    print(f"✓ Duplicate strip placed above bottom at Y={bottom_duplicate_y}")

    # =====================================================
    # SAVE
    # =====================================================

    new_img.save(output_path)

    print(f"✓ Edited image saved: {output_path}")

    return output_path

# =========================================================
# DOWNLOAD + PROCESS IMAGES
# =========================================================

def crop_middle_append_bottom(
    image_path,
    start_y,
    end_y,
    output_path
):
    """
    PERFECT POLAROID SPACING LOGIC

    Flow:
    1. Crop spacer strip from middle
    2. Remove it from original position
    3. Shift lower section upward
    4. Append cropped strip at actual bottom
    5. Duplicate same strip in middle
    6. Duplicate same strip above bottom

    Final image size remains EXACTLY SAME.
    """

    img = Image.open(image_path)

    width, height = img.size

    print(f"Original size: {width}x{height}")

    # =====================================================
    # GOLDEN VALUES
    # =====================================================

    middle_duplicate_y = 890
    bottom_gap = 940

    # =====================================================
    # ORIGINAL LOGIC
    # =====================================================

    crop_height = end_y - start_y

    print(f"\nCropping strip from Y={start_y} to Y={end_y}")
    print(f"Crop Height: {crop_height}")

    # Extract sections
    top_part = img.crop((0, 0, width, start_y))

    cropped_strip = img.crop((0, start_y, width, end_y))

    bottom_part = img.crop((0, end_y, width, height))

    # Heights
    top_height = start_y
    bottom_height = height - end_y

    # Create new image SAME SIZE
    new_img = Image.new("RGB", (width, height))

    # Paste top
    new_img.paste(top_part, (0, 0))

    # Shift bottom upward
    new_img.paste(bottom_part, (0, top_height))

    # Append cropped strip at ACTUAL bottom
    appended_bottom_y = top_height + bottom_height

    new_img.paste(
        cropped_strip,
        (0, appended_bottom_y)
    )

    print(f"\n✓ Original logic executed")
    print(f"Bottom shifted upward")
    print(f"Cropped strip appended at Y={appended_bottom_y}")

    # =====================================================
    # DUPLICATE STRIP LOGIC
    # =====================================================

    # 1. Duplicate in middle area
    print(f"\nPlacing duplicate strip in middle at Y={middle_duplicate_y}")

    new_img.paste(
        cropped_strip,
        (0, middle_duplicate_y)
    )

    # 2. Duplicate above bottom
    bottom_duplicate_y = (
        height
        - crop_height
        - bottom_gap
    )

    print(f"Placing duplicate strip above bottom at Y={bottom_duplicate_y}")
    print(f"Bottom Gap = {bottom_gap}px")

    new_img.paste(
        cropped_strip,
        (0, bottom_duplicate_y)
    )

    # =====================================================
    # SAVE
    # =====================================================

    new_img.save(output_path)

    print(f"\n✓ Final image saved: {output_path}")

    return output_path

# =========================================================
# PRINT IMAGE
# =========================================================

def print_image(
    file_path,
    printer_name=None,
    orientation="portrait"
):

    if not printer_name:
        printer_name = win32print.GetDefaultPrinter()

    print(f"\n🖨️ Printing: {file_path}")
    print(f"Printer: {printer_name}")

    hdc = win32ui.CreateDC()
    hdc.CreatePrinterDC(printer_name)

    hdc.StartDoc(file_path)
    hdc.StartPage()

    bmp = Image.open(file_path)

    if orientation.lower() == "landscape":
        bmp = bmp.rotate(90, expand=True)

    dpi_x = hdc.GetDeviceCaps(88)
    dpi_y = hdc.GetDeviceCaps(90)

    target_width_pixels = int(4 * dpi_x)
    target_height_pixels = int(6 * dpi_y)

    if orientation.lower() == "landscape":
        target_width_pixels, target_height_pixels = (
            target_height_pixels,
            target_width_pixels
        )

    scale = min(
        target_width_pixels / bmp.size[0],
        target_height_pixels / bmp.size[1]
    )

    new_size = (
        int(bmp.size[0] * scale),
        int(bmp.size[1] * scale)
    )

    bmp = bmp.resize(
        new_size,
        Image.Resampling.LANCZOS
    )

    printer_size = (
        hdc.GetDeviceCaps(110),
        hdc.GetDeviceCaps(111)
    )

    x1 = int((printer_size[0] - new_size[0]) / 2)
    y1 = int((printer_size[1] - new_size[1]) / 2)

    if orientation.lower() == "landscape":
        x1 = max(0, x1 - 12)

    x2 = x1 + new_size[0]
    y2 = y1 + new_size[1]

    dib = ImageWin.Dib(bmp)

    dib.draw(
        hdc.GetHandleOutput(),
        (x1, y1, x2, y2)
    )

    hdc.EndPage()
    hdc.EndDoc()
    hdc.DeleteDC()

    print(f"✅ Printed: {file_path}")


# =========================================================
# PRINT + CLEANUP
# =========================================================

def print_and_cleanup(file_paths):

    for file_path in file_paths:

        try:

            print_image(
                file_path,
                orientation="landscape"
            )

            # Give printer time
            time.sleep(2)

            os.remove(file_path)

            print(f"🗑️ Deleted: {file_path}")

        except Exception as e:
            print(f"Error printing {file_path}: {e}")


# =========================================================
# HOME PAGE
# =========================================================

@app.get("/", response_class=HTMLResponse)
def home(request: Request):

    return templates.TemplateResponse(
        "index.html",
        {"request": request}
    )


# =========================================================
# EXISTING ENDPOINT (UNCHANGED)
# =========================================================

@app.get("/api/orders/{order_code}")
async def get_order_images(order_code: str):

    try:

        files = process_order_images(
            order_code,
            shift_pixels=40
        )

        print_and_cleanup(files)

        return JSONResponse({
        "success": True,
        "order_code": order_code,
        "image_count": len(files),
        "images": files,
        "print_duration": len(files) * 2,
        "message": f"Printed {len(files)} images"
        })

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )


# =========================================================
# EXISTING ENDPOINT (UNCHANGED)
# =========================================================

@app.post("/process")
async def process_order(req: OrderRequest):

    if print_lock.locked():

        return {
            "status": "busy",
            "message": "Printer is busy"
        }

    with print_lock:

        try:

            # DOWNLOAD + EDIT
            files = process_order_images(
                req.order_code,
                shift_pixels=40
            )

            if not files:

                return {
                    "status": "error",
                    "message": "No images found"
                }

            # PRINT
            print_and_cleanup(files)

            return {
                "status": "success",
                "message": f"Printed {len(files)} images"
            }

        except Exception as e:

            return {
                "status": "error",
                "message": str(e)
            }


# =========================================================
# RUN SERVER
# =========================================================

if __name__ == "__main2__":

    import uvicorn

    uvicorn.run(
        app,
        host="127.0.0.1",
        port=8000
    )