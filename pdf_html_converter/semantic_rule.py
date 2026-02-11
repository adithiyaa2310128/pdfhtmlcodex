# semantic_rules.py

from bs4 import BeautifulSoup
import re


def build_semantic_html_from_clean(clean_html: str) -> str:
    """
    Input: your clean_html content (with .page-container and .positioned-text)
    Output: a new HTML string with semantic tags (<h1>, <p>, <ul>, <li>, ...)
    """

    soup = BeautifulSoup(clean_html, "html.parser")


    # ============================
    # 1. Collect blocks
    # ============================

    text_divs = soup.select(".positioned-text")

    blocks = []

    for div in text_divs:

        style = div.get("style", "")

        text = div.get_text(strip=True)

        # NEW: read YOLO label
        layout_type = div.get("data-type", "text")


        # font-size from style
        m = re.search(r"font-size:\s*([\d\.]+)px", style)

        font_size = float(m.group(1)) if m else 12.0


        is_bold = "font-weight: bold" in style

        is_italic = "font-style: italic" in style


        blocks.append({
            "text": text,
            "style": style,
            "font_size": font_size,
            "bold": is_bold,
            "italic": is_italic,

            # NEW
            "layout_type": layout_type
        })


    # ============================
    # 2. Font statistics (backup)
    # ============================

    if blocks:
        sizes = sorted(
            {b["font_size"] for b in blocks},
            reverse=True
        )
    else:
        sizes = []

    heading_sizes = sizes[:3]


    def is_list_text(t: str) -> bool:

        t = t.strip()

        if re.match(r"^[\u2022•\-\*oO]\s+", t):
            return True

        if re.match(r"^(\d+|[a-zA-Z])[\.\)]\s+", t):
            return True

        return False


    # ============================
    # 3. Labeling (YOLO + Heuristic)
    # ============================

    for b in blocks:

        t = b["text"]
        layout = b["layout_type"]   # NEW


        if not t:
            b["label"] = "P"
            continue


        # ------------------------
        # 1) YOLO FIRST (PRIMARY)
        # ------------------------

        if layout == "title":
            b["label"] = "H2"
            continue


        if layout == "list":
            b["label"] = "LI"
            continue


        if layout in ("table", "figure"):
            b["label"] = "P"
            continue


        # ------------------------
        # 2) Fallback: List Regex
        # ------------------------

        if is_list_text(t):
            b["label"] = "LI"
            continue


        # ------------------------
        # 3) Fallback: Font Heuristic
        # ------------------------

        if (
            b["font_size"] in heading_sizes
            and len(t.split()) <= 10
        ):

            idx = heading_sizes.index(b["font_size"])

            level = min(idx + 1, 3)

            b["label"] = f"H{level}"

        else:
            b["label"] = "P"


    # ============================
    # 4. Build Semantic HTML
    # ============================

    out_parts = []

    out_parts.append("<html><body>")


    list_open = False


    for b in blocks:

        t = b["text"]

        label = b["label"]


        if label == "LI":

            if not list_open:
                out_parts.append("<ul>")
                list_open = True


            t_clean = re.sub(
                r"^[\u2022•\-\*oO]\s+",
                "",
                t
            )

            out_parts.append(f"<li>{t_clean}</li>")

            continue


        else:

            if list_open:
                out_parts.append("</ul>")
                list_open = False


        if label.startswith("H"):

            lvl = label[1]

            out_parts.append(f"<h{lvl}>{t}</h{lvl}>")


        else:

            out_parts.append(f"<p>{t}</p>")


    if list_open:
        out_parts.append("</ul>")


    out_parts.append("</body></html>")


    return "\n".join(out_parts)
