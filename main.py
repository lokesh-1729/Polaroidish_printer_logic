from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import httpx
import base64
from typing import List, Dict
import os

app = FastAPI(title="Polaroidish API")

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Base URL for the external API
EXTERNAL_API_BASE = "https://polaroidis-website.replit.app/api/orders"

@app.get("/")
async def root():
    return {"message": "Polaroidish API is running"}

@app.get("/api/orders/{order_code}")
async def get_order_images(order_code: str):
    """
    Fetch images for a given order code from external API.
    Returns decoded images and metadata, AND saves them to disk.
    """
    try:
        # Make request to external API
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(f"{EXTERNAL_API_BASE}/{order_code}")
           
            if response.status_code == 404:
                raise HTTPException(status_code=404, detail="Order not found")
           
            if response.status_code != 200:
                raise HTTPException(
                    status_code=response.status_code,
                    detail=f"Failed to fetch order: {response.text}"
                )
           
            data = response.json()
           
            # Process the response
            images = []
           
            # Get collages array
            if isinstance(data, dict) and 'collages' in data:
                image_data = data['collages']
            else:
                raise HTTPException(status_code=500, detail="Invalid response format")
           
            # Create folder to save images
            download_dir = os.path.join(os.getcwd(), 'downloaded_images', order_code)
            print(f"Creating directory: {download_dir}")
            os.makedirs(download_dir, exist_ok=True)
            print(f"Directory created: {os.path.exists(download_dir)}")
           
            # Process each image
            for idx, img in enumerate(image_data):
                print(f"Processing image {idx + 1}...")
                if isinstance(img, dict):
                    # Get base64 data from imageData field (capital D)
                    base64_data = (img.get('imageData') or
                                 img.get('imagedata') or
                                 img.get('data') or
                                 img.get('image'))
                    filename = f'polaroid_collage_{idx + 1}.png'
                    print(f"Image {idx + 1} - Found data: {base64_data is not None}")
                    if base64_data:
                        print(f"Image {idx + 1} - Data length: {len(base64_data)}")
                else:
                    base64_data = img
                    filename = f'polaroid_collage_{idx + 1}.png'
               
                if base64_data:
                    # Clean base64 data (remove data URL prefix if present)
                    if isinstance(base64_data, str) and base64_data.startswith('data:'):
                        base64_data = base64_data.split(',', 1)[1]
                        print(f"Image {idx + 1} - Removed data URL prefix")
                   
                    # Decode and save to disk
                    try:
                        image_bytes = base64.b64decode(base64_data)
                        filepath = os.path.join(download_dir, filename)
                       
                        with open(filepath, 'wb') as f:
                            f.write(image_bytes)
                       
                        print(f"✓ Saved: {filepath} ({len(image_bytes)} bytes)")
                    except Exception as e:
                        print(f"✗ Error saving image {idx + 1}: {e}")
                   
                    images.append({
                        'filename': filename,
                        'index': idx,
                        'saved': True
                    })
                else:
                    print(f"✗ Image {idx + 1} - No base64 data found")
           
            return JSONResponse({
                'success': True,
                'order_code': order_code,
                'image_count': len(images),
                'images': images,
                'print_duration': len(images) * 2,  # 2 seconds per image
                'save_location': download_dir
            })
           
    except httpx.HTTPError as e:
        raise HTTPException(status_code=500, detail=f"Network error: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing order: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)


