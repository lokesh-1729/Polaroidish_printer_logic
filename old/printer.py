import win32print
import win32ui
from PIL import Image, ImageWin


def print_image(file_path, printer_name=None, orientation="portrait"):
    if not printer_name:
        printer_name = win32print.GetDefaultPrinter()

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
        target_width_pixels, target_height_pixels = target_height_pixels, target_width_pixels

    scale = min(
        target_width_pixels / bmp.size[0],
        target_height_pixels / bmp.size[1]
    )

    new_size = (int(bmp.size[0] * scale), int(bmp.size[1] * scale))
    bmp = bmp.resize(new_size, Image.Resampling.LANCZOS)

    printer_size = hdc.GetDeviceCaps(110), hdc.GetDeviceCaps(111)

    x1 = int((printer_size[0] - new_size[0]) / 2)
    y1 = int((printer_size[1] - new_size[1]) / 2)

    if orientation.lower() == "landscape":
        x1 = max(0, x1 - 12)

    x2 = x1 + new_size[0]
    y2 = y1 + new_size[1]

    dib = ImageWin.Dib(bmp)
    dib.draw(hdc.GetHandleOutput(), (x1, y1, x2, y2))

    hdc.EndPage()
    hdc.EndDoc()
    hdc.DeleteDC()

    print(f"✅ Printed {file_path}")