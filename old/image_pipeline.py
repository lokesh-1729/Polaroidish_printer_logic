import requests
import base64
import os
from PIL import Image
from io import BytesIO


def fetch_order_data(order_code):
    url = f"https://polaroidis-website.replit.app/api/orders/{order_code}"
    response = requests.get(url)

    if response.status_code != 200:
        raise Exception(f"API Error: {response.status_code}")

    return response.json()


def base64_to_image(image_data):
    header, encoded = image_data.split(",", 1)
    file_format = header.split("/")[1].split(";")[0]

    image_bytes = base64.b64decode(encoded)
    img = Image.open(BytesIO(image_bytes)).convert("RGB")

    return img, file_format


def shift_image(img, shift_pixels):
    width, height = img.size
    shift_pixels = min(shift_pixels, height)

    top_strip = img.crop((0, 0, width, shift_pixels))
    remaining = img.crop((0, shift_pixels, width, height))

    new_img = Image.new("RGB", (width, height))
    new_img.paste(remaining, (0, 0))
    new_img.paste(top_strip, (0, height - shift_pixels))

    return new_img


def save_image(img, folder, filename):
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, filename)
    img.save(path)
    return path


def process_order_images(order_code, shift_pixels=40, output_folder="processed_images"):
    data = fetch_order_data(order_code)
    saved_files = []

    for i, collage in enumerate(data.get("collages", []), start=1):
        image_data = collage.get("imageData")

        if not image_data:
            continue

        try:
            img, file_format = base64_to_image(image_data)
            processed_img = shift_image(img, shift_pixels)

            file_name = f"processed_{collage.get('id', i)}.{file_format}"
            file_path = save_image(processed_img, output_folder, file_name)

            saved_files.append(file_path)

        except Exception as e:
            print(f"Error processing image {i}: {e}")

    return saved_files