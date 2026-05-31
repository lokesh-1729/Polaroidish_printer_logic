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

    print(f"\nOriginal size: {width}x{height}")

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

    # Duplicate in middle area
    print(f"\nPlacing duplicate strip in middle at Y={middle_duplicate_y}")

    new_img.paste(
        cropped_strip,
        (0, middle_duplicate_y)
    )

    # Duplicate above bottom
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
    new_img.paste(cropped_strip,(0,1688))
    new_img.paste(cropped_strip,(0,782))
    # =====================================================
    # SAVE
    # =====================================================

    new_img.save(output_path)

    print(f"\n✓ Final image saved: {output_path}")

    return output_path


# =========================================================
# DOWNLOAD + PROCESS IMAGES
# =========================================================

def process_order_images(order_code, shift_pixels=40):

    print(f"\n========== PROCESSING ORDER ==========")
    print(f"Order Code: {order_code}")

    # Create folder
    download_dir = os.path.join(
        os.getcwd(),
        "downloaded_images",
        order_code
    )

    os.makedirs(download_dir, exist_ok=True)

    print(f"Download folder: {download_dir}")

    # Fetch API
    response = httpx.get(
        f"{EXTERNAL_API_BASE}/{order_code}",
        timeout=30.0
    )

    if response.status_code == 404:
        raise Exception("Order not found")

    response.raise_for_status()

    data = response.json()

    collages = data.get("collages", [])

    if not collages:
        raise Exception("No collages found")

    processed_files = []

    # Process each collage
    for idx, collage in enumerate(collages):

        print(f"\nProcessing image {idx + 1}")

        base64_data = (
            collage.get("imageData")
            or collage.get("imagedata")
            or collage.get("data")
            or collage.get("image")
        )

        if not base64_data:
            print("No image data found")
            continue

        # Remove base64 header
        if base64_data.startswith("data:"):
            base64_data = base64_data.split(",", 1)[1]

        # Save raw image
        raw_path = os.path.join(
            download_dir,
            f"raw_{idx + 1}.png"
        )

        with open(raw_path, "wb") as f:
            f.write(base64.b64decode(base64_data))

        print(f"✓ Downloaded: {raw_path}")

        # Output processed image path
        processed_path = os.path.join(
            download_dir,
            f"processed_{idx + 1}.png"
        )

        # EDIT IMAGE
        crop_middle_append_bottom(
            image_path=raw_path,
            start_y=846,
            end_y=895,
            output_path=processed_path
        )

        processed_files.append(processed_path)

    print(f"\n✓ Total Processed Images: {len(processed_files)}")

    return processed_files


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

            # Delete processed file
            if os.path.exists(file_path):
                os.remove(file_path)
                print(f"🗑️ Deleted processed: {file_path}")

            # Delete raw file
            raw_file = file_path.replace("processed_", "raw_")

            if os.path.exists(raw_file):
                os.remove(raw_file)
                print(f"🗑️ Deleted raw: {raw_file}")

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
# API GET ENDPOINT
# =========================================================

@app.get("/api/orders/{order_code}")
async def get_order_images(order_code: str):

    try:

        files = process_order_images(order_code)

        print_and_cleanup(files)

        return JSONResponse({
            "success": True,
            "order_code": order_code,
            "image_count": len(files),
            "images": files,
            "print_duration": len(files) * 10,
            "message": f"Printed {len(files)} images"
        })

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )


# =========================================================
# PROCESS ENDPOINT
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
            files = process_order_images(req.order_code)

            if not files:

                return {
                    "status": "error",
                    "message": "No images found"
                }

            # PRINT + DELETE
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
            "duration": image_count * 10
        }

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

# =========================================================
# RUN SERVER
# =========================================================

if __name__ == "__main__":

    import uvicorn

    uvicorn.run(
        app,
        host="127.0.0.1",
        port=8000
    )