# from flask import Flask, request, render_template_string, render_template, jsonify, send_file
# import fitz  # PyMuPDF
# import pdfplumber
# import os
# import html
# import re
# import time
# import base64
# import threading
# import uuid
# from validation import validate_pdf
# from io import BytesIO
# from fontTools.ttLib import TTFont
# from bs4 import BeautifulSoup
# import json
# # from groq_gpt_oss import *
# import shutil
# from PIL import Image
# from ultralytics import YOLO
#
#
# # =====================================================
# # CONFIG
# # =====================================================
#
#  # CHANGE
# DPI = 200
# TARGET_WIDTH = 960
# yolo_model = YOLO("yolov12l-doclaynet.pt")
# SEMANTIC_TEXT_CLASSES = {"title", "text", "list", "caption", "header", "footer"}
# print("YOLO Loaded")
# def render_page_image(page, dpi=200):
#     zoom = dpi / 72
#     mat = fitz.Matrix(zoom, zoom)
#     pix = page.get_pixmap(matrix=mat)
#     return Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
#
#
# def detect_layout_yolo(pil_img):
#     results = yolo_model(pil_img, conf=0.3)[0]
#     boxes = []
#     for b in results.boxes:
#         x1, y1, x2, y2 = map(int, b.xyxy[0])
#         cls = int(b.cls[0])
#         boxes.append({
#             "bbox": (x1, y1, x2, y2),
#             "class": yolo_model.names[cls]
#         })
#     return boxes
#
#
# def match_span_to_box(span_bbox, boxes, sx, sy):
#     cx = (span_bbox[0] + span_bbox[2]) / 2 * sx
#     cy = (span_bbox[1] + span_bbox[3]) / 2 * sy
#     for b in boxes:
#         x1, y1, x2, y2 = b["bbox"]
#         if x1 <= cx <= x2 and y1 <= cy <= y2:
#             # return b["class"]
#             detected_class = str(b.get("class", "text")).lower()
#             if detected_class in SEMANTIC_TEXT_CLASSES:
#                 return detected_class
#             return "text"
#     return "text"
# def visualize_yolo_boxes(pil_img, boxes, save_path=None):
#     """
#     Draw YOLO boxes on page image for debugging
#     """
#
#     import cv2
#     import numpy as np
#
#     img = np.array(pil_img)
#
#     COLORS = {
#         "title": (255, 0, 0),     # Blue
#         "text": (0, 255, 0),      # Green
#         "list": (0, 0, 255),      # Red
#         "table": (255, 255, 0),   # Cyan
#         "figure": (255, 0, 255)   # Magenta
#     }
#
#     for b in boxes:
#         x1, y1, x2, y2 = b["bbox"]
#         cls = b["class"]
#
#         color = COLORS.get(cls, (200, 200, 200))
#
#         cv2.rectangle(img, (x1, y1), (x2, y2), color, 2)
#
#         label = cls
#         cv2.putText(
#             img,
#             label,
#             (x1, max(0, y1 - 5)),
#             cv2.FONT_HERSHEY_SIMPLEX,
#             0.6,
#             color,
#             2
#         )
#
#     out_img = Image.fromarray(img)
#
#     if save_path:
#         out_img.save(save_path)
#
#     return out_img
#
#
# def rgb_tuple_to_hex(rgb):
#     if not rgb:
#         return None
#     r, g, b = [max(0, min(255, int(round(channel * 255)))) for channel in rgb[:3]]
#     return f"#{r:02x}{g:02x}{b:02x}"
#
#
# def extract_background_shapes(page, scale):
#     """
#     Extract filled vector drawings from the page so background colors/design
#     are preserved behind semantic text/image elements.
#     """
#     background_elements = []
#     page_bg_color = None
#
#     page_area = page.rect.width * page.rect.height
#     if page_area <= 0:
#         return page_bg_color, background_elements
#
#     try:
#         drawings = page.get_drawings()
#     except Exception as e:
#         print(f"[Background extraction warning] page {page.number + 1}: {e}")
#         return page_bg_color, background_elements
#
#     for drawing in drawings:
#         rect = drawing.get("rect")
#         fill = drawing.get("fill")
#         fill_opacity = drawing.get("fill_opacity", 1)
#
#         if not rect or fill is None or fill_opacity <= 0:
#             continue
#
#         width = max(0, rect.x1 - rect.x0)
#         height = max(0, rect.y1 - rect.y0)
#         area = width * height
#         if area <= 0:
#             continue
#
#         fill_color = rgb_tuple_to_hex(fill)
#         if not fill_color:
#             continue
#
#         area_ratio = area / page_area
#
#         if area_ratio >= 0.80 and page_bg_color is None:
#             page_bg_color = fill_color
#
#         if area_ratio < 0.01:
#             continue
#
#         background_elements.append(
#             (
#                 f'<div class="positioned-background" style="'
#                 f'top: {round(rect.y0 * scale, 1)}px; '
#                 f'left: {round(rect.x0 * scale, 1)}px; '
#                 f'width: {round(width * scale, 1)}px; '
#                 f'height: {round(height * scale, 1)}px; '
#                 f'background: {fill_color}; '
#                 f'opacity: {round(fill_opacity, 3)};'
#                 f'"></div>'
#             )
#         )
#
#     return page_bg_color, background_elements
# # --- Clear directories before every rerun ---
# for folder in ["uploads", "output"]:
#     if os.path.exists(folder):
#         shutil.rmtree(folder)   # delete the whole folder
#     os.makedirs(folder, exist_ok=True)
#
# app = Flask(__name__)
# UPLOAD_FOLDER = "uploads"
# os.makedirs(UPLOAD_FOLDER, exist_ok=True)
#
# # Store conversion progress
# conversion_progress = {}
#
# #HTML → JSON HELPER
# def html_to_json(html_content, json_path):
#     soup = BeautifulSoup(html_content, "html.parser")
#     pages_data = []
#
#     for page_idx, page_div in enumerate(soup.select(".page-container"), start=1):
#         page_obj = {
#             "page_number": page_idx,
#             "elements": []
#         }
#
#         # Extract positioned text
#         for text_div in page_div.select(".positioned-text"):
#             style = text_div.get("style", "")
#             page_obj["elements"].append({
#                 "type": "text",
#                 "text": text_div.get_text(),
#                 "style": style
#             })
#
#         # Extract positioned images
#         for img_div in page_div.select(".positioned-image"):
#             img_tag = img_div.find("img")
#             if img_tag:
#                 style = img_div.get("style", "")
#                 src = img_tag.get("src", "")
#                 page_obj["elements"].append({
#                     "type": "image",
#                     "style": style,
#                     "src": src
#                 })
#
#         # Extract tables
#         for table in page_div.find_all("table"):
#             rows = []
#             for tr in table.find_all("tr"):
#                 row_data = []
#                 for td in tr.find_all("td"):
#                     cell_data = {
#                         "text": td.get_text(strip=True),
#                         "rowspan": td.get("rowspan"),
#                         "colspan": td.get("colspan")
#                     }
#                     row_data.append(cell_data)
#                 rows.append(row_data)
#             page_obj["elements"].append({
#                 "type": "table",
#                 "rows": rows
#             })
#
#         pages_data.append(page_obj)
#
#     json_data = {
#         "document": {
#             "pages": pages_data
#         }
#     }
#
#     with open(json_path, "w", encoding="utf-8") as f:
#         json.dump(json_data, f, indent=4, ensure_ascii=False)
#
#     return json_data
#
# # ---------- FONT EXTRACTION ----------
# def extract_fonts_as_css(pdf_doc):
#     css_rules = []
#     seen_fonts = {}
#     try:
#         for page in pdf_doc:
#             try:
#                 fonts = page.get_fonts(full=True)
#             except Exception as e:
#                 print(f"[Font list error on page {page.number}]: {e}")
#                 continue
#
#             for font in fonts:
#                 xref = font[0]
#                 internal_name = font[3]
#                 if not internal_name or internal_name in seen_fonts:
#                     continue
#                 try:
#                     ext, font_bytes, font_desc, font_name = pdf_doc.extract_font(xref)
#                     display_name = internal_name
#                     if isinstance(font_bytes, (bytes, bytearray)) and font_bytes:
#                         try:
#                             font_file = BytesIO(font_bytes)
#                             tt = TTFont(font_file)
#                             name_record = tt['name'].getName(4, 3, 1, 1033) or tt['name'].getName(4, 1, 0, 0)
#                             if name_record:
#                                 display_name = str(name_record)
#                         except Exception as e:
#                             print(f"[FontTools Error] Could not read full name for {internal_name}: {e}")
#                     else:
#                         print(f"[Font Extraction Warning] No embedded data for {internal_name}")
#
#                     normalized_display_name = re.sub(
#                         r'[, \-](bold|italic|oblique)', '', display_name, flags=re.IGNORECASE
#                     ).strip()
#                     seen_fonts[internal_name] = normalized_display_name
#
#                     if isinstance(font_bytes, (bytes, bytearray)) and font_bytes:
#                         mime_type = "font/woff" if ext.lower() == "woff" else "font/ttf"
#                         b64_font = base64.b64encode(font_bytes).decode("utf-8")
#                         css_rules.append(f"""
#                             @font-face {{
#                                 font-family: '{normalized_display_name}';
#                                 src: url(data:{mime_type};base64,{b64_font}) format('{ext.lower()}');
#                             }}
#                         """)
#                 except Exception as e:
#                     print(f"[Font Extraction Error] {internal_name}: {e}")
#
#     except Exception as e:
#         print(f"[extract_fonts_as_css Error]: {e}")
#     return "\n".join(css_rules), seen_fonts
#
# def extract_table_cell_styling(page_mupdf, table_bbox, cell_bbox, font_name_map, scale):
#     """Extract font styling hints for text spans inside a table cell bbox."""
#     cell_styles = []
#
#     try:
#         blocks = page_mupdf.get_text("dict").get("blocks", [])
#     except Exception as e:
#         print(f"[Table style extraction warning] page {page_mupdf.number + 1}: {e}")
#         return cell_styles
#
#     tx0, ty0, tx1, ty1 = table_bbox
#     cx0, cy0, cx1, cy1 = cell_bbox
#
#     for block in blocks:
#         if block.get("type") != 0:
#             continue
#
#         for line in block.get("lines", []):
#             for span in line.get("spans", []):
#                 sx0, sy0, sx1, sy1 = span.get("bbox", (0, 0, 0, 0))
#
#                 if sx1 <= tx0 or sx0 >= tx1 or sy1 <= ty0 or sy0 >= ty1:
#                     continue
#
#                 if sx1 <= cx0 or sx0 >= cx1 or sy1 <= cy0 or sy0 >= cy1:
#                     continue
#
#                 text_value = span.get("text", "")
#                 if not text_value.strip():
#                     continue
#
#                 internal_font = span.get("font", "Arial")
#                 font_family = font_name_map.get(internal_font, internal_font)
#                 if not font_name_map.get(internal_font, None):
#                     norm_name = re.sub(r'[, \-](bold|italic|oblique)', '', internal_font, flags=re.IGNORECASE).strip()
#                     font_family = font_name_map.get(norm_name, norm_name)
#
#                 cell_styles.append({
#                     "font_family": font_family,
#                     "font_size": round(span.get("size", 12) * scale, 1),
#                     "font_color": "#{:06x}".format(span.get("color", 0)),
#                     "is_bold": "bold" in internal_font.lower(),
#                     "is_italic": "italic" in internal_font.lower() or "oblique" in internal_font.lower(),
#                 })
#
#     return cell_styles
#
# # ---------- PDF CONVERSION ----------
# def convert_pdf_with_progress(filename, job_id):
#     try:
#         conversion_progress[job_id] = {
#             'status': 'starting',
#             'progress': 0,
#             'message': 'Initializing conversion...',
#             'result': None,
#             'error': None,
#             'pdf_base64': None
#         }
#
#         start_time = time.time()
#         target_width = 960
#         full_html = ""
#
#         # Convert entire PDF to base64
#         with open(filename, 'rb') as pdf_file:
#             pdf_base64 = base64.b64encode(pdf_file.read()).decode('utf-8')
#             conversion_progress[job_id]['pdf_base64'] = pdf_base64
#
#         pdf_doc = fitz.open(filename)
#         pdf_plumber = pdfplumber.open(filename)
#         total_pages = len(pdf_doc)
#
#         font_css, font_name_map = extract_fonts_as_css(pdf_doc)
#         conversion_progress[job_id]['progress'] = 5
#
#         for page_num, (page_mupdf, page_plumber) in enumerate(zip(pdf_doc, pdf_plumber.pages)):
#             # Update progress
#             page_progress = int(5 + (page_num / total_pages) * 85)  # 5-90% for page processing
#             conversion_progress[job_id]['progress'] = page_progress
#             conversion_progress[job_id]['message'] = f'Processing page {page_num + 1} of {total_pages}...'
#
#             page_width = page_mupdf.rect.width
#             page_height = page_mupdf.rect.height
#             scale = target_width / page_width
#             elements = []
#             page_bg_color, background_elements = extract_background_shapes(page_mupdf, scale)
#             elements = list(background_elements)
#             # ---- YOLO layout detection (NEW) ----
#             page_img = render_page_image(page_mupdf)
#             yolo_boxes = detect_layout_yolo(page_img)
#             # DEBUG: visualize YOLO boxes
#             debug_dir = "output/yolo_debug"
#             os.makedirs(debug_dir, exist_ok=True)
#
#             debug_img_path = os.path.join(
#                 debug_dir,
#                 f"{job_id}_page_{page_num + 1}.png"
#             )
#
#             visualize_yolo_boxes(
#                 page_img,
#                 yolo_boxes,
#                 save_path=debug_img_path
#             )
#
#             img_w, img_h = page_img.size
#             sx = img_w / page_width
#             sy = img_h / page_height
#
#             # Detect tables
#             valid_tables = page_plumber.find_tables()
#             table_bboxes = [table.bbox for table in valid_tables]
#
#             def is_within_table(x0, y0, x1, y1):
#                 span_area = max(0, (x1 - x0)) * max(0, (y1 - y0))
#                 if span_area <= 0:
#                     return False
#
#                 for tx0, ty0, tx1, ty1 in table_bboxes:
#                     inter_x0 = max(x0, tx0)
#                     inter_y0 = max(y0, ty0)
#                     inter_x1 = min(x1, tx1)
#                     inter_y1 = min(y1, ty1)
#                     inter_w = max(0, inter_x1 - inter_x0)
#                     inter_h = max(0, inter_y1 - inter_y0)
#                     inter_area = inter_w * inter_h
#
#                     if inter_area / span_area >= 0.35:
#                         return True
#                 return False
#
#             # Find max text width for padding calc
#             blocks = page_mupdf.get_text("dict")["blocks"]
#             max_text_width = 0
#             for block in blocks:
#                 if block["type"] != 0:
#                     continue
#                 for line in block["lines"]:
#                     for span in line["spans"]:
#                         text_width = span["bbox"][2] - span["bbox"][0]
#                         if text_width > max_text_width:
#                             max_text_width = text_width
#
#             # Text extraction with real fonts
#             for block in blocks:
#                 if block["type"] != 0:
#                     continue
#                 for line in block["lines"]:
#                     for span in line["spans"]:
#                         x0, y0, x1, y1 = span["bbox"]
#                         if is_within_table(x0, y0, x1, y1):
#                             continue
#                         layout_type = match_span_to_box(
#                             span["bbox"],
#                             yolo_boxes,
#                             sx,
#                             sy
#                         )
#
#                         text = html.escape(span["text"])
#                         if not text.strip():
#                             continue
#
#                         font_size = round(span["size"] * scale, 1)
#                         font_color = "#{:06x}".format(span["color"])
#
#                         internal_font = span.get("font", "Arial")
#
#                         # Match to extracted font map considering original/raw names
#                         font_family = font_name_map.get(internal_font, internal_font)
#
#                         # As a backup, also try the normalized name in map
#                         if not font_name_map.get(internal_font, None):
#                             norm_name = re.sub(r'[, \-](bold|italic|oblique)', '', internal_font, flags=re.IGNORECASE).strip()
#                             font_family = font_name_map.get(norm_name, norm_name)
#
#                         # Now use font_family for CSS
#
#
#                         # Detect bold/italic from original internal name
#                         is_bold = "bold" in internal_font.lower()
#                         is_italic = "italic" in internal_font.lower() or "oblique" in internal_font.lower()
#
#                         LEFT_PADDING = 0.8
#                         RIGHT_PADDING = max(1.0, (page_width - max_text_width) * scale / 50)
#                         left = round(x0 * scale, 1) + LEFT_PADDING
#                         right = round((page_width - x1) * scale, 1) + RIGHT_PADDING
#
#                         # Preserve URLs inside text
#                         text = re.sub(r'(https?://[^\s<]+)', r'<a href="\1" target="_blank">\1</a>', text)
#
#                         style = (
#                             f"top: {round(y0 * scale, 1)}px; "
#                             f"left: {left}px; right: {right}px; "
#                             f"font-size: {font_size:.2f}px; "
#                             f"color: {font_color}; "
#                             f"font-family: '{font_family}', Arial, sans-serif; "
#                             f"{'font-weight: bold;' if is_bold else ''}"
#                             f"{'font-style: italic;' if is_italic else ''}"
#                             f"white-space: pre;"
#                         )
#
#                         elements.append(
#                             f'<div class="positioned-text" '
#                             f'data-type="{layout_type}" '
#                             f'style="{style}">{text}</div>'
#                         )
#
#             # Images
#             for img_index, img in enumerate(page_mupdf.get_images(full=True)):
#                 xref = img[0]
#                 pix = fitz.Pixmap(pdf_doc, xref)
#                 if pix.n >= 5:
#                     pix = fitz.Pixmap(fitz.csRGB, pix)
#                 img_bytes = pix.tobytes("png")
#                 img_base64 = base64.b64encode(img_bytes).decode('utf-8')
#                 rects = page_mupdf.get_image_rects(xref)
#                 for rect in rects:
#                     left = round(rect.x0 * scale, 1)
#                     top = round(rect.y0 * scale, 1)
#                     width = round((rect.x1 - rect.x0) * scale, 1)
#                     height = round((rect.y1 - rect.y0) * scale, 1)
#                     elements.append(f'''
#                         <div class="positioned-image" style="top: {top}px; left: {left}px; width: {width}px; height: {height}px;">
#                             <img src="data:image/png;base64,{img_base64}" style="width: 100%; height: 100%; object-fit: contain;">
#                         </div>
#                     ''')
#
#
#             # Process tables (unchanged)
#             # for table in page_plumber.find_tables():
#             # valid_tables = page_plumber.find_tables()
#             for table in valid_tables:
#                 if not table.cells:
#                     continue
#                 x0, top, x1, bottom = table.bbox
#                 width = (x1 - x0) * scale
#                 height = (bottom - top) * scale
#                 top_scaled = top * scale
#                 left_scaled = x0 * scale
#
#                 table_data = table.extract()
#                 if not table_data:
#                     continue
#
#                 rows = len(table_data)
#                 cols = max(len(row) for row in table_data) if table_data else 0
#                 grid = [[None for _ in range(cols)] for _ in range(rows)]
#                 occupied = set()
#
#                 for row_idx, row in enumerate(table_data):
#                     col_idx = 0
#                     for cell_idx, cell in enumerate(row):
#                         while (row_idx, col_idx) in occupied:
#                             col_idx += 1
#                         if col_idx >= cols:
#                             break
#                         if cell is None:
#                             continue
#
#                         rowspan = 1
#                         colspan = 1
#
#                         if cell_idx < len(row) - 1 and row[cell_idx + 1] is None:
#                             next_col = col_idx + 1
#                             while next_col < cols and (row_idx, next_col) not in occupied and (
#                                         next_col >= len(row) or row[next_col] is None):
#                                 colspan += 1
#                                 next_col += 1
#
#                         if row_idx < len(table_data) - 1 and len(table_data[row_idx + 1]) > col_idx and table_data[row_idx + 1][col_idx] is None:
#                             next_row = row_idx + 1
#                             while next_row < rows and (next_row, col_idx) not in occupied and (
#                                     col_idx >= len(table_data[next_row]) or table_data[next_row][col_idx] is None):
#                                 rowspan += 1
#                                 next_row += 1
#
#                         for r in range(row_idx, row_idx + rowspan):
#                             for c in range(col_idx, col_idx + colspan):
#                                 if r < rows and c < cols:
#                                     occupied.add((r, c))
#                                     # Calculate cell bbox for font extraction
#                                     cell_width = width / cols
#                                     cell_height = height / rows
#                                     cell_x0 = x0 + (col_idx * cell_width) / scale
#                                     cell_y0 = top + (row_idx * cell_height) / scale
#                                     cell_x1 = x0 + ((col_idx + colspan) * cell_width) / scale
#                                     cell_y1 = top + ((row_idx + rowspan) * cell_height) / scale
#                                     cell_bbox = (cell_x0, cell_y0, cell_x1, cell_y1)
#
#                                     # Extract font styling for this cell
#                                     cell_styles = extract_table_cell_styling(
#                                         page_mupdf, table.bbox, cell_bbox, font_name_map, scale
#                                     )
#
#                         grid[row_idx][col_idx] = {
#                             'content': html.escape(cell or ""),
#                             'rowspan': rowspan if rowspan > 1 else None,
#                             'colspan': colspan if colspan > 1 else None,
#                             'styles': cell_styles
#                         }
#                         col_idx += colspan
#
#                 # Build enhanced table HTML with styling
#                 table_html = '<table style="border-collapse: collapse; width: 100%; height: 100%;">'
#                 for r_idx in range(rows):
#                     table_html += "<tr>"
#                     for c_idx in range(cols):
#                         if (r_idx, c_idx) in occupied and grid[r_idx][c_idx] is None:
#                             continue
#                         cell = grid[r_idx][c_idx]
#                         if cell:
#                             attributes = ""
#                             if cell['rowspan']:
#                                 attributes += f' rowspan="{cell["rowspan"]}"'
#                             if cell['colspan']:
#                                 attributes += f' colspan="{cell["colspan"]}"'
#                             # table_html += f"<td{attributes}>{cell['content']}</td>"
#                             # Build cell styling from extracted font information
#                             cell_styles = cell.get('styles', [])
#                             if cell_styles:
#                                 # Use the first extracted style for this cell
#                                 primary_style = cell_styles[0]
#
#                                 style_parts = [
#                                     "border: 1px solid #000",
#                                     "padding: 4px",
#                                     "vertical-align: top",
#                                     f"font-family: '{primary_style['font_family']}', Arial, sans-serif",
#                                     f"font-size: {primary_style['font_size']}px",
#                                     f"color: {primary_style['font_color']}"
#                                 ]
#
#                                 if primary_style['is_bold']:
#                                     style_parts.append("font-weight: bold")
#                                 if primary_style['is_italic']:
#                                     style_parts.append("font-style: italic")
#
#                                 cell_style = "; ".join(style_parts)
#                             else:
#                                 # Fallback styling
#                                 cell_style = "border: 1px solid #000; padding: 4px; vertical-align: top; font-size: 12px"
#
#                             table_html += f'<td{attributes} style="{cell_style}">{cell["content"]}</td>'
#                         else:
#                             table_html += '<td style="border: 1px solid #000; padding: 4px; vertical-align: top; font-size: 12px;"></td>'
#                     table_html += "</tr>"
#                 table_html += "</table>"
#
#                 elements.append(f"""
#                     <div style="position: absolute; top: {top_scaled}px; left: {left_scaled}px;
#                                 width: {width}px; height: {height}px; z-index: 10;">
#                         {table_html}
#                     </div>
#                 """)
#
#             page_container_style = f"height: {int(page_height * scale)}px;"
#             if page_bg_color:
#                 page_container_style += f" background: {page_bg_color};"
#             full_html += f'''
#             # <div class="page-container" style="height: {int(page_height * scale)}px;">
#             <div class="page-container" style="{page_container_style}">
#                 {"".join(elements)}
#             </div>
#             '''
#
#         # Finalizing
#         conversion_progress[job_id]['progress'] = 95
#         conversion_progress[job_id]['message'] = 'Finalizing HTML output...'
#         pdf_plumber.close()
#         conversion_time = round(time.time() - start_time, 2)
#         print(font_css)
#         # Create comparison view HTML
#         final_html = f'''
#         <!DOCTYPE html>
#         <html>
#         <head>
#             <meta charset="utf-8">
#             <title>PDF to HTML Comparison</title>
#             <style>
#                 {font_css}
#                 body {{
#                     font-family: Arial, sans-serif;
#                     margin: 0;
#                     padding: 0;
#                     background: #f5f5f5;
#                 }}
#                 .header {{
#                     padding: 15px;
#                     background-color: #2c3e50;
#                     color: white;
#                     text-align: center;
#                     font-size: 18px;
#                     font-weight: bold;
#                 }}
#                 .info-bar {{
#                     padding: 12px;
#                     font-size: 14px;
#                     background-color: #ecf0f1;
#                     border-bottom: 1px solid #bdc3c7;
#                     font-family: monospace;
#                     text-align: center;
#                 }}
#                 .comparison-container {{
#                     display: flex;
#                     height: calc(100vh - 120px);
#                 }}
#                 .pdf-panel, .html-panel {{
#                     width: 50%;
#                     border: 2px solid #34495e;
#                     overflow: auto;
#                 }}
#                 .panel-header {{
#                     background-color: #34495e;
#                     color: white;
#                     padding: 10px;
#                     text-align: center;
#                     font-weight: bold;
#                     position: sticky;
#                     top: 0;
#                     z-index: 100;
#                 }}
#                 .pdf-content {{
#                     padding: 20px;
#                     text-align: center;
#                     background: white;
#                 }}
#                 .pdf-embed {{
#                     width: 100%;
#                     height: 800px;
#                     border: none;
#                 }}
#                 .html-content {{
#                     background: #eee;
#                     min-height: 100%;
#                 }}
#                 .page-container {{
#                     position: relative;
#                     margin: 30px auto;
#                     background: white;
#                     border: 1px solid #ccc;
#                     box-shadow: 0 0 10px rgba(0,0,0,0.1);
#                     width: {target_width}px;
#                 }}
#                 .positioned-background {{
#                     position: absolute;
#                     pointer-events: none;
#                     z-index: 0;
#                 }}
#                 .positioned-text {{
#                     position: absolute;
#                     white-space: pre;
#                     text-decoration: none;
#                     z-index: 2;
#                 }}
#                 .positioned-text a {{
#                     color: blue;
#                     text-decoration: underline;
#                 }}
#                 .positioned-image {{
#                     position: absolute;
#                     object-fit: contain;
#                     z-index: 1;
#                 }}
#                 table {{
#                     border-collapse: collapse;
#                     width: 100%;
#                     height: 100%;
#                 }}
#                 table td {{
#                     border: 1px solid #000;
#                     padding: 4px;
#                     vertical-align: top;
#                     font-size: 12px;
#                 }}
#             </style>
#             <script>
#                 const t0 = performance.now();
#                 window.onload = () => {{
#                     const t1 = performance.now();
#                     document.getElementById("render-time").innerText = (t1 - t0).toFixed(2) + " ms";
#                     const pdfPanel = document.querySelector('.pdf-panel');
#                     const htmlPanel = document.querySelector('.html-panel');
#                     let isScrollingPdf = false;
#                     let isScrollingHtml = false;
#                     pdfPanel.addEventListener('scroll', () => {{
#                         if (isScrollingHtml) return;
#                         isScrollingPdf = true;
#                         const ratio = pdfPanel.scrollTop / (pdfPanel.scrollHeight - pdfPanel.clientHeight);
#                         htmlPanel.scrollTop = ratio * (htmlPanel.scrollHeight - htmlPanel.clientHeight);
#                         setTimeout(() => isScrollingPdf = false, 50);
#                     }});
#                     htmlPanel.addEventListener('scroll', () => {{
#                         if (isScrollingPdf) return;
#                         isScrollingHtml = true;
#                         const ratio = htmlPanel.scrollTop / (htmlPanel.scrollHeight - htmlPanel.clientHeight);
#                         pdfPanel.scrollTop = ratio * (pdfPanel.scrollHeight - pdfPanel.clientHeight);
#                         setTimeout(() => isScrollingHtml = false, 50);
#                     }});
#                 }};
#             </script>
#         </head>
#         <body>
#             <div class="header">PDF to HTML Conversion Comparison</div>
#             <div class="info-bar">
#                 <b>Conversion time:</b> {conversion_time} seconds |
#                 <b>Render time:</b> <span id="render-time">...</span> |
#                 <b>Pages:</b> {total_pages}
#             </div>
#             <div class="comparison-container">
#                 <div class="pdf-panel">
#                     <div class="panel-header">Original PDF</div>
#                     <div class="pdf-content">
#                         <embed class="pdf-embed" src="data:application/pdf;base64,{pdf_base64}" type="application/pdf" />
#                     </div>
#                 </div>
#                 <div class="html-panel">
#                     <div class="panel-header">Converted HTML</div>
#                     <div class="html-content">
#                         {full_html}
#                     </div>
#                 </div>
#             </div>
#         </body>
#         </html>
#         '''
#
#         clean_html = f"""
#                 <!DOCTYPE html>
#                 <html>
#                 <head>
#                     <meta charset="utf-8">
#                     <title>Converted PDF (Clean)</title>
#                     <style>
#                         {font_css}
#                         body {{
#                             font-family: Arial, sans-serif;
#                             margin: 0;
#                             padding: 20px;
#                             background: #f5f5f5;
#                         }}
#                         .page-container {{
#                             position: relative;
#                             margin: 30px auto;
#                             background: white;
#                             border: 1px solid #ccc;
#                             box-shadow: 0 0 10px rgba(0,0,0,0.1);
#                             width: {target_width}px;
#                         }}
#                         .positioned-text {{
#                             position: absolute;
#                             white-space: pre;
#                             text-decoration: none;
#                         }}
#                         .positioned-text a {{
#                             color: blue;
#                             text-decoration: underline;
#                         }}
#                         .positioned-image {{
#                             position: absolute;
#                             object-fit: contain;
#                         }}
#                         table {{
#                             border-collapse: collapse;
#                             width: 100%;
#                             height: 100%;
#                         }}
#                         table td {{
#                             border: 1px solid #000;
#                             padding: 4px;
#                             vertical-align: top;
#                             font-size: 12px;
#                         }}
#                     </style>
#                 </head>
#                 <body>
#                     {full_html}
#                 </body>
#                 </html>
#                 """
#
#
#         # Save clean_html to file first
#         output_dir = "output"
#         os.makedirs(output_dir, exist_ok=True)
#
#         clean_html_path = os.path.join(output_dir, f"{job_id}_clean.html")
#         with open(clean_html_path, "w", encoding="utf-8") as f:
#             f.write(clean_html)
#
#         # Now run semantics() on that file
#         # semantics(clean_html_path)
#
#
#         output_dir = "output"
#         os.makedirs(output_dir, exist_ok=True)
#         output_filename = f"{job_id}.html"
#         output_path = os.path.join(output_dir, output_filename)
#
#
#         with open(output_path, "w", encoding="utf-8") as f:
#             f.write(clean_html)
#         # Save JSON alongside HTML
#         json_path = os.path.join(output_dir, f"{job_id}.json")
#
#
#         html_to_json(clean_html, json_path)
#
#         conversion_progress[job_id]['progress'] = 100
#         conversion_progress[job_id]['status'] = 'completed'
#         conversion_progress[job_id]['message'] = f'Conversion completed in {conversion_time} seconds'
#         conversion_progress[job_id]['result'] = final_html
#
#     except Exception as e:
#         conversion_progress[job_id]['status'] = 'error'
#         conversion_progress[job_id]['error'] = str(e)
#         conversion_progress[job_id]['message'] = f'Error: {str(e)}'
#
#
# @app.route('/')
# def upload_form():
#     return render_template('index.html')
#
#
# @app.route('/convert', methods=['POST'])
# def convert_pdf():
#     uploaded_file = request.files['pdf']
#     filename = os.path.join(UPLOAD_FOLDER, uploaded_file.filename)
#     uploaded_file.save(filename)
#     errors = validate_pdf(filename)
#     if errors:
#         return jsonify({
#             'status': 'error',
#             'message': ' | '.join(errors)
#         }), 400  # Bad request
#     job_id = str(uuid.uuid4())
#     thread = threading.Thread(target=convert_pdf_with_progress, args=(filename, job_id))
#     thread.daemon = True
#     thread.start()
#     return jsonify({'status': 'ok', 'job_id': job_id})
#
#
# @app.route('/progress/<job_id>')
# def get_progress(job_id):
#     if job_id in conversion_progress:
#         return jsonify(conversion_progress[job_id])
#     else:
#         return jsonify({'status': 'not_found', 'error': 'Job not found'}), 404
#
# #contains errors on the edit part
# @app.route('/edit/<job_id>', methods=['GET', 'POST'])
# def edit_html(job_id):
#     output_dir = "output"
#     html_file = os.path.join(output_dir, f"{job_id}_clean.html")
#     json_file = os.path.join(output_dir, f"{job_id}.json")
#
#     if request.method == 'POST':
#         try:
#             edited_html = request.form['edited_html']
#
#             # Save the edited HTML back to the file
#             with open(html_file, "w", encoding="utf-8") as f:
#                 f.write(edited_html)
#
#             # Update JSON if needed
#             if os.path.exists(json_file):
#                 try:
#                     html_to_json(edited_html, json_file)
#                 except Exception as e:
#                     print(f"Warning: Could not update JSON: {e}")
#
#             # Return success response for AJAX
#             if request.headers.get('Content-Type') == 'application/json' or request.is_json:
#                 return jsonify({
#                     'status': 'success',
#                     'message': 'Changes saved successfully!'
#                 }), 200
#             else:
#                 # For regular form submission
#                 return f"""
#                 <html>
#                 <body>
#                     <h2>Changes saved successfully!</h2>
#                     <a href='/edit/{job_id}'>← Back to Editor</a> |
#                     <a href='/result/{job_id}' target='_blank'>View Result</a>
#                     <script>
#                         setTimeout(() => window.location.href = '/edit/{job_id}', 2000);
#                     </script>
#                 </body>
#                 </html>
#                 """
#
#         except Exception as e:
#             if request.headers.get('Content-Type') == 'application/json' or request.is_json:
#                 return jsonify({
#                     'status': 'error',
#                     'message': f'Failed to save: {str(e)}'
#                 }), 500
#             else:
#                 return f"<h2>Error saving file: {str(e)}</h2><a href='/edit/{job_id}'>← Back</a>", 500
#
#     # GET: Load HTML for editing
#     if os.path.exists(html_file):
#         try:
#             with open(html_file, "r", encoding="utf-8") as f:
#                 html_content = f.read()
#         except Exception as e:
#             html_content = f"<!-- Error loading file: {str(e)} -->\n<!DOCTYPE html>\n<html>\n<head>\n    <title>Error</title>\n</head>\n<body>\n    <h1>Could not load HTML file</h1>\n    <p>Error: {str(e)}</p>\n</body>\n</html>"
#     else:
#         # File doesn't exist - maybe the conversion hasn't completed yet
#         html_content = f"<!-- File not found: {html_file} -->\n<!DOCTYPE html>\n<html>\n<head>\n    <title>File Not Found</title>\n</head>\n<body>\n    <h1>HTML file not found</h1>\n    <p>The file {html_file} does not exist. Make sure the PDF conversion completed successfully.</p>\n    <p><a href='/'>← Back to Upload</a></p>\n</body>\n</html>"
#
#     return render_template('editor.html', job_id=job_id, html_content=html_content)
# # Add this route to help debug file locations
# @app.route('/debug/<job_id>')
# def debug_files(job_id):
#     output_dir = "output"
#     html_file = os.path.join(output_dir, f"{job_id}_clean.html")
#     json_file = os.path.join(output_dir, f"{job_id}.json")
#
#     # List all files in output directory
#     output_files = []
#     if os.path.exists(output_dir):
#         output_files = os.listdir(output_dir)
#
#     debug_info = f"""
#     <html>
#     <head><title>Debug Info - Job {job_id}</title></head>
#     <body>
#         <h2>Debug Information for Job ID: {job_id}</h2>
#
#         <h3>Expected Files:</h3>
#         <ul>
#             <li>HTML File: <code>{html_file}</code> - {'EXISTS' if os.path.exists(html_file) else 'NOT FOUND'}</li>
#             <li>JSON File: <code>{json_file}</code> - {'EXISTS' if os.path.exists(json_file) else 'NOT FOUND'}</li>
#         </ul>
#
#         <h3>All files in output directory:</h3>
#         <ul>
#     """
#
#     for file in output_files:
#         file_path = os.path.join(output_dir, file)
#         file_size = os.path.getsize(file_path) if os.path.exists(file_path) else 0
#         debug_info += f"<li><code>{file}</code> ({file_size} bytes)</li>"
#
#     debug_info += f"""
#         </ul>
#
#         <h3>Quick Actions:</h3>
#         <ul>
#             <li><a href="/edit/{job_id}">Edit HTML</a></li>
#             <li><a href="/">Back to Upload</a></li>
#         </ul>
#     </body>
#     </html>
#     """
#
#     return debug_info
#
# @app.route('/compare/<job_id>')
# def compare_view(job_id):
#     if job_id in conversion_progress:
#         progress = conversion_progress[job_id]
#         if progress['status'] == 'completed':
#             return render_template('compare.html',
#                     pdf_base64=progress['pdf_base64'],
#                     html_content=progress['result'],
#                     job_id=job_id)
#
#         else:
#             return f"Conversion not completed. Status: {progress['status']}", 400
#     else:
#         return "Job not found", 404
#
#
# @app.route('/result/<job_id>')
# def get_result(job_id):
#     if job_id in conversion_progress:
#         progress = conversion_progress[job_id]
#         if progress['status'] == 'completed':
#             del conversion_progress[job_id]
#             return render_template_string(progress['result'])
#         else:
#             return f"Conversion not completed. Status: {progress['status']}", 400
#     else:
#         return "Job not found", 404
#
#
# if __name__ == '__main__':
#     app.run(debug=True)
from flask import Flask, request, render_template_string, render_template, jsonify
import fitz  # PyMuPDF
import pdfplumber
import os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
import html
import re
import time
import base64
import threading
import uuid

from validation import validate_pdf
from io import BytesIO
from fontTools.ttLib import TTFont
from bs4 import BeautifulSoup
import json
# from groq_gpt_oss import *
import shutil
from PIL import Image
from ultralytics import YOLO
from icon_extractor import extract_icons_from_pdf
from excel_exporter import extract_bescom_to_excel

# =====================================================
# CONFIG
# =====================================================

# CHANGE
DPI = 200
TARGET_WIDTH = 960
TABLE_SETTINGS = {
    "vertical_strategy": "lines",
    "horizontal_strategy": "lines",
    "intersection_tolerance": 3,
    "join_tolerance": 3,
    "snap_tolerance": 2,
    "edge_min_length": 30,
    "min_words_vertical": 3,
    "min_words_horizontal": 1,
}
yolo_model = YOLO("C:/Users/SSN/Downloads/pdfhtmlcodex/pdf_html_converter/yolov12l-doclaynet.pt")

print("YOLO Loaded")


def render_page_image(page, dpi=200):
    zoom = dpi / 72
    mat = fitz.Matrix(zoom, zoom)
    pix = page.get_pixmap(matrix=mat)
    return Image.frombytes("RGB", [pix.width, pix.height], pix.samples)


def detect_layout_yolo(pil_img):
    results = yolo_model(pil_img, conf=0.3)[0]
    boxes = []
    for b in results.boxes:
        x1, y1, x2, y2 = map(int, b.xyxy[0])
        cls = int(b.cls[0])
        boxes.append({
            "bbox": (x1, y1, x2, y2),
            "class": yolo_model.names[cls]
        })
    return boxes


def match_span_to_box(span_bbox, boxes, sx, sy):
    cx = (span_bbox[0] + span_bbox[2]) / 2 * sx
    cy = (span_bbox[1] + span_bbox[3]) / 2 * sy
    for b in boxes:
        x1, y1, x2, y2 = b["bbox"]
        if x1 <= cx <= x2 and y1 <= cy <= y2:
            return str(b.get("class", "text")).lower()
    return "text"


# PyMuPDF span font flags (from vars.html Font Properties)
TEXT_FONT_ITALIC = 2
TEXT_FONT_BOLD = 16


def span_font_style(span, internal_font=""):
    """
    Return (is_bold, is_italic) from PyMuPDF span, using flags first then font name.
    """
    flags = span.get("flags", 0)
    is_bold = bool(flags & TEXT_FONT_BOLD)
    is_italic = bool(flags & TEXT_FONT_ITALIC)
    if not is_bold and internal_font:
        is_bold = "bold" in internal_font.lower()
    if not is_italic and internal_font:
        is_italic = "italic" in internal_font.lower() or "oblique" in internal_font.lower()
    return is_bold, is_italic


def span_color_hex(span):
    """Return 6-digit hex color from span; handle 24- or 32-bit color."""
    c = span.get("color", 0)
    if isinstance(c, int):
        c = c & 0xFFFFFF
    return "#{:06x}".format(c)


# Map data-type (layout_type) from YOLO to semantic HTML tag for converted output.
# NOTE: We emit bare <li> elements (without <ul> wrappers) for list-item spans.
# Browsers render these acceptably; bullets are stripped from text to avoid duplicates.
DATA_TYPE_TO_SEMANTIC_TAG = {
    "title": "h1",
    "section-header": "h2",
    "text": "p",
    "list": "li",
    "list-item": "li",
    "table": "div",
    "figure": "div",
}

# Bullet/marker chars to strip from <li> content (avoid double bullets: CSS + PDF text)
_BULLET_PATTERN = re.compile(
    r"^[\u2022\u2023\u2043\u2219\u22C5\u25AA\u25AB\u25CF\u25E6\u25CB\-\*•▪●◦oO]\s*"
)
_NUMBERED_PREFIX = re.compile(r"^(\d+|[a-zA-Z])[\.\)]\s*")


def strip_bullet_from_li(text):
    """Remove leading bullet/marker from list item text to avoid duplicate bullets."""
    t = (text or "").strip()
    t = _BULLET_PATTERN.sub("", t)
    t = _NUMBERED_PREFIX.sub("", t)
    return t.strip()


def get_semantic_tag_for_data_type(data_type):
    """Return semantic HTML tag for a given data-type; default to 'p'."""
    key = (data_type or "text").lower().strip().replace("_", "-")
    return DATA_TYPE_TO_SEMANTIC_TAG.get(key, "p")


def visualize_yolo_boxes(pil_img, boxes, save_path=None):
    """
    Draw YOLO boxes on page image for debugging
    """

    import cv2
    import numpy as np

    img = np.array(pil_img)

    COLORS = {
        "title": (255, 0, 0),  # Blue
        "text": (0, 255, 0),  # Green
        "list": (0, 0, 255),  # Red
        "table": (255, 255, 0),  # Cyan
        "figure": (255, 0, 255)  # Magenta
    }

    for b in boxes:
        x1, y1, x2, y2 = b["bbox"]
        cls = b["class"]

        color = COLORS.get(cls, (200, 200, 200))

        cv2.rectangle(img, (x1, y1), (x2, y2), color, 2)

        label = cls
        cv2.putText(
            img,
            label,
            (x1, max(0, y1 - 5)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            color,
            2
        )

    out_img = Image.fromarray(img)

    if save_path:
        out_img.save(save_path)

    return out_img


def rgb_tuple_to_hex(rgb):
    if not rgb:
        return None
    r, g, b = [max(0, min(255, int(round(channel * 255)))) for channel in rgb[:3]]
    return f"#{r:02x}{g:02x}{b:02x}"


def strip_watermark_images(page):
    """
    Remove images that cover more than 50% of the page area — these are
    almost certainly background graphics or watermark overlays, not content
    images. Small images (QR codes, logos, diagrams) are left intact.
    Returns the list of xrefs that were removed.
    """
    page_area = page.rect.width * page.rect.height
    if page_area <= 0:
        return []

    removed = []
    for img in page.get_images(full=True):
        xref = img[0]
        try:
            rects = page.get_image_rects(xref)
            for rect in rects:
                img_area = max(0, rect.x1 - rect.x0) * max(0, rect.y1 - rect.y0)
                if img_area / page_area > 0.50:
                    page.delete_image(xref)
                    removed.append(xref)
                    break  # xref removed, move to next image
        except Exception as e:
            print(f"[Watermark removal warning] xref {xref}: {e}")
    return removed


def extract_background_shapes(page, scale):
    """
    Extract filled vector drawings from the page so background colors/design
    are preserved behind semantic text/image elements.
    Dark fills covering large areas are skipped to prevent the HTML going black.
    """
    background_elements = []
    page_bg_color = None

    page_area = page.rect.width * page.rect.height
    if page_area <= 0:
        return page_bg_color, background_elements

    try:
        drawings = page.get_drawings()
    except Exception as e:
        print(f"[Background extraction warning] page {page.number + 1}: {e}")
        return page_bg_color, background_elements

    for drawing in drawings:
        rect = drawing.get("rect")
        fill = drawing.get("fill")
        fill_opacity = drawing.get("fill_opacity", 1)

        if not rect or fill is None or fill_opacity <= 0:
            continue

        width = max(0, rect.x1 - rect.x0)
        height = max(0, rect.y1 - rect.y0)
        area = width * height
        if area <= 0:
            continue

        fill_color = rgb_tuple_to_hex(fill)
        if not fill_color:
            continue

        area_ratio = area / page_area

        # Compute brightness to decide how to treat large fills
        r_val, g_val, b_val = [
            max(0, min(255, int(round(c * 255)))) for c in fill[:3]
        ]
        brightness = (r_val + g_val + b_val) / 3  # 0–255

        # Large fills (>30% of page) are handled specially:
        #  - Very light ones (brightness >= 220) become the page background color.
        #  - Dark or saturated ones are skipped — they would overlay all content.
        if area_ratio > 0.30:
            if brightness >= 220 and page_bg_color is None:
                page_bg_color = fill_color
            # Never emit large fills as positioned divs — skip either way
            continue

        # Use very large light fills as page-level background color
        if area_ratio >= 0.80 and page_bg_color is None:
            page_bg_color = fill_color

        if area_ratio < 0.01:
            continue

        background_elements.append(
            (
                f'<div class="positioned-background" style="'
                f'top: {round(rect.y0 * scale, 1)}px; '
                f'left: {round(rect.x0 * scale, 1)}px; '
                f'width: {round(width * scale, 1)}px; '
                f'height: {round(height * scale, 1)}px; '
                f'background: {fill_color}; '
                f'opacity: {round(fill_opacity, 3)};'
                f'"></div>'
            )
        )

    return page_bg_color, background_elements


# --- Clear directories before every rerun ---
for folder in ["uploads", "output"]:
    if os.path.exists(folder):
        shutil.rmtree(folder)  # delete the whole folder
    os.makedirs(folder, exist_ok=True)

app = Flask(__name__)
UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Store conversion progress
conversion_progress = {}


# HTML → JSON HELPER
def html_to_json(html_content, json_path):
    soup = BeautifulSoup(html_content, "html.parser")
    pages_data = []

    for page_idx, page_div in enumerate(soup.select(".page-container"), start=1):
        page_obj = {
            "page_number": page_idx,
            "elements": []
        }

        # Extract positioned text
        for text_div in page_div.select(".positioned-text"):
            style = text_div.get("style", "")
            page_obj["elements"].append({
                "type": "text",
                "text": text_div.get_text(),
                "style": style
            })

        # Extract positioned images
        for img_div in page_div.select(".positioned-image"):
            img_tag = img_div.find("img")
            if img_tag:
                style = img_div.get("style", "")
                src = img_tag.get("src", "")
                page_obj["elements"].append({
                    "type": "image",
                    "style": style,
                    "src": src
                })

        # Extract tables
        for table in page_div.find_all("table"):
            rows = []
            for tr in table.find_all("tr"):
                row_data = []
                for td in tr.find_all("td"):
                    cell_data = {
                        "text": td.get_text(strip=True),
                        "rowspan": td.get("rowspan"),
                        "colspan": td.get("colspan")
                    }
                    row_data.append(cell_data)
                rows.append(row_data)
            page_obj["elements"].append({
                "type": "table",
                "rows": rows
            })

        pages_data.append(page_obj)

    json_data = {
        "document": {
            "pages": pages_data
        }
    }

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(json_data, f, indent=4, ensure_ascii=False)

    return json_data


# ---------- FONT EXTRACTION ----------
def extract_fonts_as_css(pdf_doc):
    css_rules = []
    seen_fonts = {}
    try:
        for page in pdf_doc:
            try:
                fonts = page.get_fonts(full=True)
            except Exception as e:
                print(f"[Font list error on page {page.number}]: {e}")
                continue

            for font in fonts:
                xref = font[0]
                internal_name = font[3]
                if not internal_name or internal_name in seen_fonts:
                    continue
                try:
                    ext, font_bytes, font_desc, font_name = pdf_doc.extract_font(xref)
                    display_name = internal_name
                    if isinstance(font_bytes, (bytes, bytearray)) and font_bytes:
                        try:
                            font_file = BytesIO(font_bytes)
                            tt = TTFont(font_file)
                            name_record = tt['name'].getName(4, 3, 1, 1033) or tt['name'].getName(4, 1, 0, 0)
                            if name_record:
                                display_name = str(name_record)
                        except Exception as e:
                            print(f"[FontTools Error] Could not read full name for {internal_name}: {e}")
                    else:
                        print(f"[Font Extraction Warning] No embedded data for {internal_name}")

                    normalized_display_name = re.sub(
                        r'[, \-](bold|italic|oblique)', '', display_name, flags=re.IGNORECASE
                    ).strip()
                    seen_fonts[internal_name] = normalized_display_name

                    # Set font-weight/font-style in @font-face so browser uses correct variant
                    fw = "700" if re.search(r'\bbold\b', internal_name, re.I) else "normal"
                    fs = "italic" if re.search(r'\b(italic|oblique)\b', internal_name, re.I) else "normal"
                    extra_descriptors = f"font-weight: {fw}; font-style: {fs};"

                    if isinstance(font_bytes, (bytes, bytearray)) and font_bytes:
                        mime_type = "font/woff" if ext.lower() == "woff" else "font/ttf"
                        b64_font = base64.b64encode(font_bytes).decode("utf-8")
                        css_rules.append(f"""
                            @font-face {{
                                font-family: '{normalized_display_name}';
                                src: url(data:{mime_type};base64,{b64_font}) format('{ext.lower()}');
                                {extra_descriptors}
                            }}
                        """)
                except Exception as e:
                    print(f"[Font Extraction Error] {internal_name}: {e}")

    except Exception as e:
        print(f"[extract_fonts_as_css Error]: {e}")
    return "\n".join(css_rules), seen_fonts


def extract_table_cell_styling(page_mupdf, table_bbox, cell_bbox, font_name_map, scale):
    """Extract font styling hints for text spans inside a table cell bbox."""
    cell_styles = []

    try:
        _dict_flags = getattr(fitz, "TEXTFLAGS_DICT", None) or 0
        _style_flags = getattr(fitz, "TEXT_COLLECT_STYLES", 0)
        blocks = page_mupdf.get_text("dict", flags=(_dict_flags | _style_flags)).get("blocks", [])
    except Exception as e:
        print(f"[Table style extraction warning] page {page_mupdf.number + 1}: {e}")
        return cell_styles

    tx0, ty0, tx1, ty1 = table_bbox
    cx0, cy0, cx1, cy1 = cell_bbox

    for block in blocks:
        if block.get("type") != 0:
            continue

        for line in block.get("lines", []):
            for span in line.get("spans", []):
                sx0, sy0, sx1, sy1 = span.get("bbox", (0, 0, 0, 0))

                if sx1 <= tx0 or sx0 >= tx1 or sy1 <= ty0 or sy0 >= ty1:
                    continue

                if sx1 <= cx0 or sx0 >= cx1 or sy1 <= cy0 or sy0 >= cy1:
                    continue

                text_value = span.get("text", "")
                if not text_value.strip():
                    continue

                internal_font = span.get("font", "Arial")
                font_family = font_name_map.get(internal_font, internal_font)
                if not font_name_map.get(internal_font, None):
                    norm_name = re.sub(r'[, \-](bold|italic|oblique)', '', internal_font, flags=re.IGNORECASE).strip()
                    font_family = font_name_map.get(norm_name, norm_name)

                is_bold, is_italic = span_font_style(span, internal_font)
                cell_styles.append({
                    "font_family": font_family,
                    "font_size": round(span.get("size", 12) * scale, 1),
                    "font_color": span_color_hex(span),
                    "is_bold": is_bold,
                    "is_italic": is_italic,
                })

    return cell_styles


def pick_primary_table_style(cell_styles):
    if not cell_styles:
        return None

    # Prefer the most frequent font tuple; fallback to first available style.
    freq = {}
    for style in cell_styles:
        key = (
            style.get("font_family", "Arial"),
            round(float(style.get("font_size", 12)), 1),
            style.get("font_color", "#000000"),
            bool(style.get("is_bold", False)),
            bool(style.get("is_italic", False)),
        )
        freq[key] = freq.get(key, 0) + 1

    dominant = max(freq.items(), key=lambda item: item[1])[0]
    return {
        "font_family": dominant[0],
        "font_size": max(10, min(dominant[1], 18)),
        "font_color": dominant[2],
        "is_bold": dominant[3],
        "is_italic": dominant[4],
    }


def format_table_cell_text(cell_text):
    escaped = html.escape(cell_text or "")
    # Preserve line breaks from pdfplumber table extraction.
    return escaped.replace("\n", "<br>")


def is_semantic_table_candidate(table_data):
    """Reject decorative/list-like detections that are not real tables."""
    if not table_data:
        return False

    rows = len(table_data)
    cols = max((len(r) for r in table_data), default=0)
    if rows < 2 or cols < 2:
        return False

    non_empty_cells = 0
    dense_rows = 0
    for row in table_data:
        filled = sum(1 for c in row if c and str(c).strip())
        non_empty_cells += filled
        if filled >= 2:
            dense_rows += 1

    # reject list-like detections where each row has only one value (common false positive)
    if dense_rows < 2:
        return False

    occupancy = non_empty_cells / max(1, rows * cols)
    if occupancy < 0.2:
        return False

    return True


def deduplicate_tables(tables):
    """
    Remove tables whose bounding box overlaps another table by more than 40%
    of the smaller table's area. Keeps the table that appears first (top-most)
    when there is a conflict, effectively discarding the redundant duplicate.
    """
    if not tables:
        return tables

    kept = []
    for i, t in enumerate(tables):
        ax0, ay0, ax1, ay1 = t.bbox
        a_area = max(0, ax1 - ax0) * max(0, ay1 - ay0)
        if a_area <= 0:
            kept.append(t)
            continue

        dominated = False
        for j, other in enumerate(kept):
            bx0, by0, bx1, by1 = other.bbox
            b_area = max(0, bx1 - bx0) * max(0, by1 - by0)

            ix0 = max(ax0, bx0)
            iy0 = max(ay0, by0)
            ix1 = min(ax1, bx1)
            iy1 = min(ay1, by1)
            inter = max(0, ix1 - ix0) * max(0, iy1 - iy0)

            if inter <= 0:
                continue

            # If the new table overlaps >40% of the smaller of the two areas, skip it
            smaller = min(a_area, b_area)
            if inter / smaller > 0.40:
                dominated = True
                break

        if not dominated:
            kept.append(t)

    return kept


def extract_cell_bg_color(page_drawings, cell_bbox, page_area):
    """
    Given a list of pre-extracted page drawings and a cell bounding box,
    return the hex fill color of the largest filled rectangle that overlaps
    the cell by at least 30% of the cell's area. Returns None if not found.
    """
    cx0, cy0, cx1, cy1 = cell_bbox
    cell_area = max(0, cx1 - cx0) * max(0, cy1 - cy0)
    if cell_area <= 0:
        return None

    best_color = None
    best_overlap = 0.0

    for drawing in page_drawings:
        rect = drawing.get("rect")
        fill = drawing.get("fill")
        fill_opacity = drawing.get("fill_opacity", 1)

        if not rect or fill is None or fill_opacity <= 0:
            continue

        # Skip near-white fills (background noise)
        r, g, b = [max(0, min(255, int(round(c * 255)))) for c in fill[:3]]
        if r >= 250 and g >= 250 and b >= 250:
            continue

        ix0 = max(cx0, rect.x0)
        iy0 = max(cy0, rect.y0)
        ix1 = min(cx1, rect.x1)
        iy1 = min(cy1, rect.y1)
        inter = max(0, ix1 - ix0) * max(0, iy1 - iy0)

        if inter <= 0:
            continue

        overlap_ratio = inter / cell_area
        if overlap_ratio >= 0.30 and overlap_ratio > best_overlap:
            best_overlap = overlap_ratio
            best_color = f"#{r:02x}{g:02x}{b:02x}"

    return best_color


# ---------- PDF CONVERSION ----------
def convert_pdf_with_progress(filename, job_id):
    try:
        conversion_progress[job_id] = {
            'status': 'starting',
            'progress': 0,
            'message': 'Initializing conversion...',
            'result': None,
            'error': None,
            'pdf_base64': None,
            'icons': []
        }

        start_time = time.time()
        target_width = None
        full_html = ""

        # Convert entire PDF to base64
        with open(filename, 'rb') as pdf_file:
            pdf_base64 = base64.b64encode(pdf_file.read()).decode('utf-8')
            conversion_progress[job_id]['pdf_base64'] = pdf_base64

        pdf_doc = fitz.open(filename)
        pdf_plumber = pdfplumber.open(filename)
        total_pages = len(pdf_doc)

        try:
            icons = extract_icons_from_pdf(filename, include_data_uri=False)
            conversion_progress[job_id]['icons'] = icons
        except Exception as e:
            print(f"[Icon extraction warning]: {e}")

        font_css, font_name_map = extract_fonts_as_css(pdf_doc)
        conversion_progress[job_id]['progress'] = 5

        for page_num, (page_mupdf, page_plumber) in enumerate(zip(pdf_doc, pdf_plumber.pages)):
            # Update progress
            page_progress = int(5 + (page_num / total_pages) * 85)  # 5-90% for page processing
            conversion_progress[job_id]['progress'] = page_progress
            conversion_progress[job_id]['message'] = f'Processing page {page_num + 1} of {total_pages}...'

            page_width = page_mupdf.rect.width
            page_height = page_mupdf.rect.height
            scale = 1.0
            # Remove full-page watermark images before any processing
            removed_xrefs = strip_watermark_images(page_mupdf)
            if removed_xrefs:
                print(f"[Page {page_num+1}] Stripped {len(removed_xrefs)} watermark image(s): xrefs {removed_xrefs}")
            page_bg_color, background_elements = extract_background_shapes(page_mupdf, scale)
            elements = list(background_elements)
            # ---- YOLO layout detection (NEW) ----
            page_img = render_page_image(page_mupdf)
            yolo_boxes = detect_layout_yolo(page_img)
            # DEBUG: visualize YOLO boxes
            debug_dir = "output/yolo_debug"
            os.makedirs(debug_dir, exist_ok=True)

            debug_img_path = os.path.join(
                debug_dir,
                f"{job_id}_page_{page_num + 1}.png"
            )

            visualize_yolo_boxes(
                page_img,
                yolo_boxes,
                save_path=debug_img_path
            )

            img_w, img_h = page_img.size
            sx = img_w / page_width
            sy = img_h / page_height

            # Detect tables
            detected_tables = page_plumber.find_tables(table_settings=TABLE_SETTINGS)
            # Pre-filter semantic candidates, then deduplicate overlapping bboxes
            semantic_tables = [
                t for t in detected_tables
                if (lambda d: d and is_semantic_table_candidate(d))(t.extract())
            ]
            deduped_tables = deduplicate_tables(semantic_tables)

            valid_tables = []
            table_bboxes = []
            table_data_map = {}

            for table in deduped_tables:
                table_data = table.extract()
                if not table_data:
                    continue
                valid_tables.append(table)
                table_bboxes.append(table.bbox)
                table_data_map[id(table)] = table_data

            # Pre-fetch page drawings once per page for cell background extraction
            try:
                page_drawings = page_mupdf.get_drawings()
            except Exception:
                page_drawings = []

            def is_within_table(x0, y0, x1, y1):
                span_area = max(0, (x1 - x0)) * max(0, (y1 - y0))
                if span_area <= 0:
                    return False

                for tx0, ty0, tx1, ty1 in table_bboxes:
                    inter_x0 = max(x0, tx0)
                    inter_y0 = max(y0, ty0)
                    inter_x1 = min(x1, tx1)
                    inter_y1 = min(y1, ty1)
                    inter_w = max(0, inter_x1 - inter_x0)
                    inter_h = max(0, inter_y1 - inter_y0)
                    inter_area = inter_w * inter_h

                    if inter_area / span_area >= 0.35:
                        return True
                return False

            # Extract text spans with pixel-perfect placement.
            # Important: pixel-perfect rendering requires 1 element per span using bbox left/top/width/height.
            _dict_flags = getattr(fitz, "TEXTFLAGS_DICT", None) or 0
            _style_flags = getattr(fitz, "TEXT_COLLECT_STYLES", 0)
            blocks = page_mupdf.get_text("dict", flags=(_dict_flags | _style_flags))["blocks"]

            for block in blocks:
                if block["type"] != 0:
                    continue
                for line in block.get("lines", []):
                    for span in line.get("spans", []):
                        x0, y0, x1, y1 = span.get("bbox", (0, 0, 0, 0))
                        if is_within_table(x0, y0, x1, y1):
                            continue

                        raw = span.get("text", "")
                        if not raw.strip():
                            continue

                        layout_type = match_span_to_box(span["bbox"], yolo_boxes, sx, sy)
                        tag = get_semantic_tag_for_data_type(layout_type)

                        # Strip leading bullets from list items to avoid double bullets
                        if tag == "li":
                            raw = strip_bullet_from_li(raw)
                            if not raw.strip():
                                continue

                        text = html.escape(raw)
                        text = re.sub(
                            r'(https?://[^\s<]+)',
                            r'<a href="\1" target="_blank">\1</a>',
                            text
                        )

                        font_size = round(span.get("size", 12) * scale, 1)
                        font_color = span_color_hex(span)

                        internal_font = span.get("font", "Arial")
                        font_family = font_name_map.get(internal_font, internal_font)
                        if not font_name_map.get(internal_font, None):
                            norm_name = re.sub(
                                r'[, \-](bold|italic|oblique)',
                                '',
                                internal_font,
                                flags=re.IGNORECASE
                            ).strip()
                            font_family = font_name_map.get(norm_name, norm_name)

                        is_bold, is_italic = span_font_style(span, internal_font)
                        weight_style = "font-weight: 700; " if is_bold else ""
                        slant_style = "font-style: italic; " if is_italic else ""

                        left = round(x0 * scale, 2)
                        top = round(y0 * scale, 2)
                        width = max(0.0, round((x1 - x0) * scale, 2))
                        height = max(0.0, round((y1 - y0) * scale, 2))

                        li_extra = ""
                        if tag == "li":
                            li_extra = (
                                "list-style-type: disc; "
                                "list-style-position: inside; "
                                "display: list-item; "
                            )
                        style = (
                            f"top: {top}px; left: {left}px; "
                            f"width: {width}px; height: {height}px; "
                            f"margin: 0; padding: 0; "
                            f"font-size: {font_size:.2f}px; "
                            f"line-height: 1; "
                            f"color: {font_color}; "
                            f"font-family: '{font_family}', Arial, sans-serif; "
                            f"{weight_style}{slant_style}"
                            f"{li_extra}"
                            f"white-space: pre;"
                        )

                        elements.append(
                            f'<{tag} class="positioned-text" '
                            f'data-type="{layout_type}" '
                            f'style="{style}">{text}</{tag}>'
                        )

            # Images
            for img_index, img in enumerate(page_mupdf.get_images(full=True)):
                try:
                    xref = img[0]
                    pix = fitz.Pixmap(pdf_doc, xref)
                    # Convert any colorspace that is not plain sRGB to RGB.
                    # pix.n >= 5 only catches CMYK+alpha; plain CMYK has n=4
                    # and indexed/ICC colorspaces also fail tobytes("png").
                    if pix.colorspace and pix.colorspace != fitz.csRGB:
                        pix = fitz.Pixmap(fitz.csRGB, pix)
                    img_bytes = pix.tobytes("png")
                    img_base64 = base64.b64encode(img_bytes).decode('utf-8')
                    rects = page_mupdf.get_image_rects(xref)
                    for rect in rects:
                        left = round(rect.x0 * scale, 1)
                        top = round(rect.y0 * scale, 1)
                        width = round((rect.x1 - rect.x0) * scale, 1)
                        height = round((rect.y1 - rect.y0) * scale, 1)
                        elements.append(f'''
                            <div class="positioned-image" style="top: {top}px; left: {left}px; width: {width}px; height: {height}px;">
                                <img src="data:image/png;base64,{img_base64}" style="width: 100%; height: 100%; object-fit: contain;">
                            </div>
                        ''')
                except Exception as img_err:
                    print(f"[Image extraction warning] page {page_num+1}, img {img_index}: {img_err}")

            for table in valid_tables:
                if not table.cells:
                    continue
                x0, top, x1, bottom = table.bbox
                width = (x1 - x0) * scale
                height = (bottom - top) * scale
                top_scaled = top * scale
                left_scaled = x0 * scale

                table_data = table_data_map.get(id(table))
                if not table_data:
                    continue

                rows = len(table_data)
                cols = max(len(row) for row in table_data) if table_data else 0
                grid = [[None for _ in range(cols)] for _ in range(rows)]
                occupied = set()

                # Build grid with cell merging logic
                for row_idx, row in enumerate(table_data):
                    col_idx = 0
                    for cell_idx, cell in enumerate(row):
                        while (row_idx, col_idx) in occupied:
                            col_idx += 1
                        if col_idx >= cols:
                            break
                        if cell is None:
                            continue

                        rowspan = 1
                        colspan = 1

                        if cell_idx < len(row) - 1 and row[cell_idx + 1] is None:
                            next_col = col_idx + 1
                            while next_col < cols and (row_idx, next_col) not in occupied and (
                                    next_col >= len(row) or row[next_col] is None):
                                colspan += 1
                                next_col += 1

                        if row_idx < len(table_data) - 1 and len(table_data[row_idx + 1]) > col_idx and \
                                table_data[row_idx + 1][col_idx] is None:
                            next_row = row_idx + 1
                            while next_row < rows and (next_row, col_idx) not in occupied and (
                                    col_idx >= len(table_data[next_row]) or table_data[next_row][col_idx] is None):
                                rowspan += 1
                                next_row += 1

                        for r in range(row_idx, row_idx + rowspan):
                            for c in range(col_idx, col_idx + colspan):
                                if r < rows and c < cols:
                                    occupied.add((r, c))

                        # Calculate cell bbox for font extraction
                        cell_width = width / cols
                        cell_height = height / rows
                        cell_x0 = x0 + (col_idx * cell_width) / scale
                        cell_y0 = top + (row_idx * cell_height) / scale
                        cell_x1 = x0 + ((col_idx + colspan) * cell_width) / scale
                        cell_y1 = top + ((row_idx + rowspan) * cell_height) / scale
                        cell_bbox = (cell_x0, cell_y0, cell_x1, cell_y1)

                        # Extract font styling for this cell
                        cell_styles = extract_table_cell_styling(
                            page_mupdf, table.bbox, cell_bbox, font_name_map, scale
                        )

                        # Extract cell background color from vector drawings
                        page_area = page_mupdf.rect.width * page_mupdf.rect.height
                        cell_bg = extract_cell_bg_color(page_drawings, cell_bbox, page_area)

                        grid[row_idx][col_idx] = {
                            'content': format_table_cell_text(cell or ""),
                            'rowspan': rowspan if rowspan > 1 else None,
                            'colspan': colspan if colspan > 1 else None,
                            'styles': cell_styles,
                            'bg_color': cell_bg,
                        }
                        col_idx += colspan

                # Build enhanced table HTML with styling
                table_html = '<table style="border-collapse: collapse; width: 100%; height: auto;">'
                for r_idx in range(rows):
                    table_html += "<tr>"
                    for c_idx in range(cols):
                        if (r_idx, c_idx) in occupied and grid[r_idx][c_idx] is None:
                            continue
                        cell = grid[r_idx][c_idx]
                        if cell:
                            attributes = ""
                            if cell['rowspan']:
                                attributes += f' rowspan="{cell["rowspan"]}"'
                            if cell['colspan']:
                                attributes += f' colspan="{cell["colspan"]}"'

                            # Build cell styling from extracted font information
                            cell_styles = cell.get('styles', [])
                            primary_style = pick_primary_table_style(cell_styles)
                            cell_bg = cell.get('bg_color')
                            bg_part = f"background-color: {cell_bg}" if cell_bg else ""

                            if primary_style:
                                style_parts = [
                                    "border: 1px solid #000",
                                    "padding: 4px",
                                    "vertical-align: top",
                                    "line-height: 1.25",
                                    "white-space: normal",
                                    "word-break: break-word",
                                    f"font-family: '{primary_style['font_family']}', Arial, sans-serif",
                                    f"font-size: {primary_style['font_size']}px",
                                    f"color: {primary_style['font_color']}"
                                ]

                                if primary_style['is_bold']:
                                    style_parts.append("font-weight: 700")
                                if primary_style['is_italic']:
                                    style_parts.append("font-style: italic")
                                if bg_part:
                                    style_parts.append(bg_part)

                                cell_style = "; ".join(style_parts)
                            else:
                                # Fallback styling
                                base = (
                                    "border: 1px solid #000; padding: 4px; vertical-align: top; "
                                    "font-size: 12px; line-height: 1.25; white-space: normal; word-break: break-word"
                                )
                                cell_style = base + ("; " + bg_part if bg_part else "")

                            table_html += f'<td{attributes} style="{cell_style}">{cell["content"]}</td>'
                        else:
                            table_html += '<td style="border: 1px solid #000; padding: 4px; vertical-align: top; font-size: 12px; line-height: 1.25; white-space: normal; word-break: break-word"></td>'
                    table_html += "</tr>"
                table_html += "</table>"

                elements.append(f"""
                    <div style="position: absolute; top: {top_scaled}px; left: {left_scaled}px;
                                width: {width}px; min-height: {height}px; z-index: 20;
                                background: #fff; overflow: hidden; box-sizing: border-box;">
                        {table_html}
                    </div>
                """)

            page_container_style = (
                f"width: {int(page_width * scale)}px; "
                f"height: {int(page_height * scale)}px; "
                f"overflow: hidden;"
            )
            if page_bg_color:
                page_container_style += f" background: {page_bg_color};"

            full_html += f'''
            <div class="page-container" style="{page_container_style}">
                {"".join(elements)}
            </div>
            '''

        # Finalizing
        conversion_progress[job_id]['progress'] = 95
        conversion_progress[job_id]['message'] = 'Finalizing HTML output...'
        pdf_plumber.close()
        conversion_time = round(time.time() - start_time, 2)
        print(font_css)
        # Create comparison view HTML
        final_html = f'''
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <title>PDF to HTML Comparison</title>
            <style>
                {font_css}
                body {{
                    font-family: Arial, sans-serif;
                    margin: 0;
                    padding: 0;
                    background: #f5f5f5;
                }}
                .header {{
                    padding: 15px;
                    background-color: #2c3e50;
                    color: white;
                    text-align: center;
                    font-size: 18px;
                    font-weight: bold;
                }}
                .info-bar {{
                    padding: 12px;
                    font-size: 14px;
                    background-color: #ecf0f1;
                    border-bottom: 1px solid #bdc3c7;
                    font-family: monospace;
                    text-align: center;
                }}
                .comparison-container {{
                    display: flex;
                    height: calc(100vh - 120px);
                }}
                .pdf-panel, .html-panel {{
                    width: 50%;
                    border: 2px solid #34495e;
                    overflow: auto;
                }}
                .panel-header {{
                    background-color: #34495e;
                    color: white;
                    padding: 10px;
                    text-align: center;
                    font-weight: bold;
                    position: sticky;
                    top: 0;
                    z-index: 100;
                }}
                .pdf-content {{
                    padding: 20px;
                    text-align: center;
                    background: white;
                }}
                .pdf-embed {{
                    width: 100%;
                    height: 800px;
                    border: none;
                }}
                .html-content {{
                    background: #eee;
                    min-height: 100%;
                }}
                .page-container {{
                    position: relative;
                    margin: 30px auto;
                    background: white;
                    border: 1px solid #ccc;
                    box-shadow: 0 0 10px rgba(0,0,0,0.1);
                    overflow: hidden;
                    isolation: isolate;
                }}
                .positioned-background {{
                    position: absolute;
                    pointer-events: none;
                    z-index: 0;
                }}
                .positioned-text {{
                    position: absolute;
                    margin: 0;
                    white-space: pre;
                    text-decoration: none;
                    z-index: 2;
                }}
                .positioned-text a {{
                    color: blue;
                    text-decoration: underline;
                }}
                .positioned-image {{
                    position: absolute;
                    object-fit: contain;
                    z-index: 1;
                }}
                table {{
                    border-collapse: collapse;
                    width: 100%;
                    height: 100%;
                }}
                table td {{
                    border: 1px solid #000;
                    padding: 4px;
                    vertical-align: top;
                    font-size: 12px;
                }}
            </style>
            <script>
                const t0 = performance.now();
                window.onload = () => {{
                    const t1 = performance.now();
                    document.getElementById("render-time").innerText = (t1 - t0).toFixed(2) + " ms";
                    const pdfPanel = document.querySelector('.pdf-panel');
                    const htmlPanel = document.querySelector('.html-panel');
                    let isScrollingPdf = false;
                    let isScrollingHtml = false;
                    pdfPanel.addEventListener('scroll', () => {{
                        if (isScrollingHtml) return;
                        isScrollingPdf = true;
                        const ratio = pdfPanel.scrollTop / (pdfPanel.scrollHeight - pdfPanel.clientHeight);
                        htmlPanel.scrollTop = ratio * (htmlPanel.scrollHeight - htmlPanel.clientHeight);
                        setTimeout(() => isScrollingPdf = false, 50);
                    }});
                    htmlPanel.addEventListener('scroll', () => {{
                        if (isScrollingPdf) return;
                        isScrollingHtml = true;
                        const ratio = htmlPanel.scrollTop / (htmlPanel.scrollHeight - htmlPanel.clientHeight);
                        pdfPanel.scrollTop = ratio * (pdfPanel.scrollHeight - pdfPanel.clientHeight);
                        setTimeout(() => isScrollingHtml = false, 50);
                    }});
                }};
            </script>
        </head>
        <body>
            <div class="header">PDF to HTML Conversion Comparison</div>
            <div class="info-bar">
                <b>Conversion time:</b> {conversion_time} seconds |
                <b>Render time:</b> <span id="render-time">...</span> |
                <b>Pages:</b> {total_pages} |
                <b>Icons detected:</b> {len(conversion_progress.get(job_id, {}).get('icons', []))} |
                <a href="/download_excel/{job_id}" target="_blank" style="color: #27ae60; font-weight: bold; text-decoration: none;">[Download Excel]</a>
            </div>
            <div class="comparison-container">
                <div class="pdf-panel">
                    <div class="panel-header">Original PDF</div>
                    <div class="pdf-content">
                        <embed class="pdf-embed" src="data:application/pdf;base64,{pdf_base64}" type="application/pdf" />
                    </div>
                </div>
                <div class="html-panel">
                    <div class="panel-header">Converted HTML</div>
                    <div class="html-content">
                        {full_html}
                    </div>
                </div>
            </div>
        </body>
        </html>
        '''

        clean_html = f"""
                <!DOCTYPE html>
                <html>
                <head>
                    <meta charset="utf-8">
                    <title>Converted PDF (Clean)</title>
                    <style>
                        {font_css}
                        body {{
                            font-family: Arial, sans-serif;
                            margin: 0;
                            padding: 20px;
                            background: #f5f5f5;
                        }}
                        .page-container {{
                            position: relative;
                            margin: 30px auto;
                            background: white;
                            border: 1px solid #ccc;
                            box-shadow: 0 0 10px rgba(0,0,0,0.1);
                            overflow: hidden;
                            isolation: isolate;
                        }}
                        .positioned-text {{
                            position: absolute;
                            margin: 0;
                            white-space: pre;
                            text-decoration: none;
                        }}
                        .positioned-text a {{
                            color: blue;
                            text-decoration: underline;
                        }}
                        .positioned-image {{
                            position: absolute;
                            object-fit: contain;
                        }}
                        table {{
                            border-collapse: collapse;
                            width: 100%;
                            height: 100%;
                        }}
                        table td {{
                            border: 1px solid #000;
                            padding: 4px;
                            vertical-align: top;
                            font-size: 12px;
                        }}
                    </style>
                </head>
                <body>
                    {full_html}
                </body>
                </html>
                """

        # Save clean_html to file first
        output_dir = "output"
        os.makedirs(output_dir, exist_ok=True)

        clean_html_path = os.path.join(output_dir, f"{job_id}_clean.html")
        with open(clean_html_path, "w", encoding="utf-8") as f:
            f.write(clean_html)

        # Now run semantics() on that file
        # semantics(clean_html_path)

        output_dir = "output"
        os.makedirs(output_dir, exist_ok=True)
        output_filename = f"{job_id}.html"
        output_path = os.path.join(output_dir, output_filename)

        with open(output_path, "w", encoding="utf-8") as f:
            f.write(clean_html)
        # Save JSON alongside HTML
        json_path = os.path.join(output_dir, f"{job_id}.json")

        html_to_json(clean_html, json_path)

        conversion_progress[job_id]['progress'] = 100
        conversion_progress[job_id]['status'] = 'completed'
        conversion_progress[job_id]['message'] = f'Conversion completed in {conversion_time} seconds'
        conversion_progress[job_id]['result'] = final_html

    except Exception as e:
        conversion_progress[job_id]['status'] = 'error'
        conversion_progress[job_id]['error'] = str(e)
        conversion_progress[job_id]['message'] = f'Error: {str(e)}'


@app.route('/')
def upload_form():
    return render_template('index.html')


@app.route('/convert', methods=['POST'])
def convert_pdf():
    uploaded_file = request.files['pdf']
    filename = os.path.join(UPLOAD_FOLDER, uploaded_file.filename)
    uploaded_file.save(filename)
    errors = validate_pdf(filename)
    if errors:
        return jsonify({
            'status': 'error',
            'message': ' | '.join(errors)
        }), 400  # Bad request
    job_id = str(uuid.uuid4())
    thread = threading.Thread(target=convert_pdf_with_progress, args=(filename, job_id))
    thread.daemon = True
    thread.start()
    return jsonify({'status': 'ok', 'job_id': job_id})


@app.route('/progress/<job_id>')
def get_progress(job_id):
    if job_id in conversion_progress:
        return jsonify(conversion_progress[job_id])
    else:
        return jsonify({'status': 'not_found', 'error': 'Job not found'}), 404


# contains errors on the edit part
@app.route('/edit/<job_id>', methods=['GET', 'POST'])
def edit_html(job_id):
    output_dir = "output"
    html_file = os.path.join(output_dir, f"{job_id}_clean.html")
    json_file = os.path.join(output_dir, f"{job_id}.json")

    if request.method == 'POST':
        try:
            edited_html = request.form['edited_html']

            # Save the edited HTML back to the file
            with open(html_file, "w", encoding="utf-8") as f:
                f.write(edited_html)

            # Update JSON if needed
            if os.path.exists(json_file):
                try:
                    html_to_json(edited_html, json_file)
                except Exception as e:
                    print(f"Warning: Could not update JSON: {e}")

            # Return success response for AJAX
            if request.headers.get('Content-Type') == 'application/json' or request.is_json:
                return jsonify({
                    'status': 'success',
                    'message': 'Changes saved successfully!'
                }), 200
            else:
                # For regular form submission
                return f"""
                <html>
                <body>
                    <h2>Changes saved successfully!</h2>
                    <a href='/edit/{job_id}'>← Back to Editor</a> | 
                    <a href='/result/{job_id}' target='_blank'>View Result</a>
                    <script>
                        setTimeout(() => window.location.href = '/edit/{job_id}', 2000);
                    </script>
                </body>
                </html>
                """

        except Exception as e:
            if request.headers.get('Content-Type') == 'application/json' or request.is_json:
                return jsonify({
                    'status': 'error',
                    'message': f'Failed to save: {str(e)}'
                }), 500
            else:
                return f"<h2>Error saving file: {str(e)}</h2><a href='/edit/{job_id}'>← Back</a>", 500

    # GET: Load HTML for editing
    if os.path.exists(html_file):
        try:
            with open(html_file, "r", encoding="utf-8") as f:
                html_content = f.read()
        except Exception as e:
            html_content = f"<!-- Error loading file: {str(e)} -->\n<!DOCTYPE html>\n<html>\n<head>\n    <title>Error</title>\n</head>\n<body>\n    <h1>Could not load HTML file</h1>\n    <p>Error: {str(e)}</p>\n</body>\n</html>"
    else:
        # File doesn't exist - maybe the conversion hasn't completed yet
        html_content = f"<!-- File not found: {html_file} -->\n<!DOCTYPE html>\n<html>\n<head>\n    <title>File Not Found</title>\n</head>\n<body>\n    <h1>HTML file not found</h1>\n    <p>The file {html_file} does not exist. Make sure the PDF conversion completed successfully.</p>\n    <p><a href='/'>← Back to Upload</a></p>\n</body>\n</html>"

    return render_template('editor.html', job_id=job_id, html_content=html_content)


@app.route('/download_excel/<job_id>')
def download_excel(job_id):
    try:
        excel_path = extract_bescom_to_excel(job_id)
        from flask import send_file
        return send_file(excel_path, as_attachment=True, download_name=f"BESCOM_Bill_{job_id}.xlsx")
    except Exception as e:
        return f"Error generating Excel: {str(e)}", 500


# Add this route to help debug file locations
@app.route('/debug/<job_id>')
def debug_files(job_id):
    output_dir = "output"
    html_file = os.path.join(output_dir, f"{job_id}_clean.html")
    json_file = os.path.join(output_dir, f"{job_id}.json")

    # List all files in output directory
    output_files = []
    if os.path.exists(output_dir):
        output_files = os.listdir(output_dir)

    debug_info = f"""
    <html>
    <head><title>Debug Info - Job {job_id}</title></head>
    <body>
        <h2>Debug Information for Job ID: {job_id}</h2>

        <h3>Expected Files:</h3>
        <ul>
            <li>HTML File: <code>{html_file}</code> - {'EXISTS' if os.path.exists(html_file) else 'NOT FOUND'}</li>
            <li>JSON File: <code>{json_file}</code> - {'EXISTS' if os.path.exists(json_file) else 'NOT FOUND'}</li>
        </ul>

        <h3>All files in output directory:</h3>
        <ul>
    """

    for file in output_files:
        file_path = os.path.join(output_dir, file)
        file_size = os.path.getsize(file_path) if os.path.exists(file_path) else 0
        debug_info += f"<li><code>{file}</code> ({file_size} bytes)</li>"

    debug_info += f"""
        </ul>

        <h3>Quick Actions:</h3>
        <ul>
            <li><a href="/edit/{job_id}">Edit HTML</a></li>
            <li><a href="/">Back to Upload</a></li>
        </ul>
    </body>
    </html>
    """

    return debug_info


@app.route('/compare/<job_id>')
def compare_view(job_id):
    if job_id in conversion_progress:
        progress = conversion_progress[job_id]
        if progress['status'] == 'completed':
            return render_template('compare.html',
                                   pdf_base64=progress['pdf_base64'],
                                   html_content=progress['result'],
                                   job_id=job_id)

        else:
            return f"Conversion not completed. Status: {progress['status']}", 400
    else:
        return "Job not found", 404


@app.route('/result/<job_id>')
def get_result(job_id):
    if job_id in conversion_progress:
        progress = conversion_progress[job_id]
        if progress['status'] == 'completed':
            del conversion_progress[job_id]
            return render_template_string(progress['result'])
        else:
            return f"Conversion not completed. Status: {progress['status']}", 400
    else:
        return "Job not found", 404


if __name__ == '__main__':
    app.run(debug=True)