import os
import base64
import fitz  # PyMuPDF


def _is_likely_icon(width, height, colorspace_name=None):
    """Heuristic icon detector for embedded images."""
    if width <= 0 or height <= 0:
        return False

    # small/medium graphics are usually icons
    if width <= 192 and height <= 192:
        return True

    # slim decorative symbols
    if width <= 320 and height <= 120:
        return True

    # monochrome/grayscale images often represent line-icons
    if colorspace_name and colorspace_name.lower() in {"devicegray", "gray"}:
        return width <= 512 and height <= 512

    return False


def extract_icons_from_pdf(pdf_path, output_dir=None):
    """
    Extract likely icons from a PDF.

    Returns:
        list[dict]: metadata for each detected icon.
    """
    doc = fitz.open(pdf_path)
    icons = []

    if output_dir:
        os.makedirs(output_dir, exist_ok=True)

    for page_index, page in enumerate(doc):
        for img_index, img in enumerate(page.get_images(full=True)):
            xref = img[0]
            width = int(img[2]) if len(img) > 2 else 0
            height = int(img[3]) if len(img) > 3 else 0
            colorspace_name = str(img[5]) if len(img) > 5 else None

            if not _is_likely_icon(width, height, colorspace_name):
                continue

            pix = fitz.Pixmap(doc, xref)
            if pix.n >= 5:
                pix = fitz.Pixmap(fitz.csRGB, pix)
            png_bytes = pix.tobytes("png")

            icon_record = {
                "page": page_index + 1,
                "xref": xref,
                "width": width,
                "height": height,
                "colorspace": colorspace_name,
                "data_uri": f"data:image/png;base64,{base64.b64encode(png_bytes).decode('utf-8')}",
            }

            if output_dir:
                out_path = os.path.join(output_dir, f"page_{page_index + 1}_icon_{img_index + 1}.png")
                with open(out_path, "wb") as f:
                    f.write(png_bytes)
                icon_record["file_path"] = out_path

            icons.append(icon_record)

    doc.close()
    return icons
