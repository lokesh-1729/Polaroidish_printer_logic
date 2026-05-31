from PIL import Image


def crop_image(
    image_path,
    crop_top=0,
    crop_bottom=0,
    crop_left=0,
    crop_right=0,
    output_path="cropped_output.png"
):
    """
    Crop image by pixel values.

    Args:
        image_path: Input image path

        crop_top:
            Pixels to remove from top

        crop_bottom:
            Pixels to remove from bottom

        crop_left:
            Pixels to remove from left

        crop_right:
            Pixels to remove from right

        output_path:
            Output image path
    """

    img = Image.open(image_path)

    width, height = img.size

    print(f"Original Size: {width}x{height}")

    # Calculate crop box
    left = crop_left
    top = crop_top
    right = width - crop_right
    bottom = height - crop_bottom

    # Crop image
    cropped_img = img.crop((left, top, right, bottom))

    # Save
    cropped_img.save(output_path)

    new_width, new_height = cropped_img.size

    print(f"Cropped Size: {new_width}x{new_height}")
    print(f"✓ Saved: {output_path}")

    return cropped_img


# =========================================================
# EXAMPLE
# =========================================================

crop_image(
    image_path="output.png",

    crop_top=845,
    crop_bottom=895,

    crop_left=0,
    crop_right=0,

    output_path="cropped.png"
)