import json
import os
import openpyxl
from openpyxl.styles import Font, Alignment, Border, Side
import re

def extract_bescom_to_excel(job_id, output_dir="output"):
    json_path = os.path.join(output_dir, f"{job_id}.json")
    if not os.path.exists(json_path):
        raise FileNotFoundError(f"JSON file not found: {json_path}")
        
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
        
    extracted = {
        "Bill No": "",
        "Billing Period": "",
        "Bill Date": "",
        "Due Date": "",
        "Tariff": "",
        "Contract Demand(KVA)": "",
        "90% of CD (KVA)": "",
        "Recorded Demand (KVA)": "",
        "Billing Demand (KVA)": "",
        "KWH": "",
        "KVAH": "",
        "MD": "",
        "PF": "",
        "Net Payable Amount": ""
    }

    def clean_text(text):
        if not text: return ""
        text = str(text).replace("<br>", " ").strip()
        text = re.sub(r'\s+', ' ', text)
        return text

    pages = data.get("document", {}).get("pages", [])
    for page in pages:
        for element in page.get("elements", []):
            if element.get("type") == "table":
                rows = element.get("rows", [])
                
                for i, row in enumerate(rows):
                    row_texts = [clean_text(cell.get("text", "")) for cell in row]
                    
                    # Row 1 headers: RR No. Account ID Bill No. Billing Period ...
                    if "Bill No." in row_texts and "Billing Period" in row_texts:
                        try:
                            next_row = [clean_text(cell.get("text", "")) for cell in rows[i+1]]
                            bill_no_idx = row_texts.index("Bill No.")
                            billing_per_idx = row_texts.index("Billing Period")
                            bill_date_idx = row_texts.index("Bill Date") if "Bill Date" in row_texts else -1
                            due_date_idx = row_texts.index("Due Date") if "Due Date" in row_texts else -1
                            
                            if bill_no_idx < len(next_row): extracted["Bill No"] = next_row[bill_no_idx]
                            if billing_per_idx < len(next_row): extracted["Billing Period"] = next_row[billing_per_idx]
                            if bill_date_idx != -1 and bill_date_idx < len(next_row): extracted["Bill Date"] = next_row[bill_date_idx]
                            if due_date_idx != -1 and due_date_idx < len(next_row): extracted["Due Date"] = next_row[due_date_idx]
                        except Exception:
                            pass
                    
                    for j, text in enumerate(row_texts):
                        text_lower = text.lower()
                        if "tariff" == text_lower.strip() and len(row_texts) > j+1:
                            extracted["Tariff"] = row_texts[j+1]
                        if "contract demand" in text_lower and len(row_texts) > j+1:
                            extracted["Contract Demand(KVA)"] = row_texts[j+1]
                        if "90%" in text_lower and "cd" in text_lower and len(row_texts) > j+1:
                            extracted["90% of CD (KVA)"] = row_texts[j+1]
                        if "recorded demand" in text_lower and len(row_texts) > j+1:
                            extracted["Recorded Demand (KVA)"] = row_texts[j+1]
                        if "billing demand" in text_lower and len(row_texts) > j+1:
                            extracted["Billing Demand (KVA)"] = row_texts[j+1]
                            
                    if "Net Consumption" in row_texts:
                        try:
                            extracted["KWH"] = row_texts[2] if len(row_texts)>2 else ""
                            extracted["KVAH"] = row_texts[3] if len(row_texts)>3 else ""
                            extracted["MD"] = row_texts[4] if len(row_texts)>4 else ""
                            extracted["PF"] = row_texts[5] if len(row_texts)>5 else ""
                        except Exception:
                            pass
                        
                    # Detailed bill amount
                    if "Net Payable Amount" in row_texts:
                        idx = row_texts.index("Net Payable Amount")
                        if len(row_texts) > idx + 1:
                            extracted["Net Payable Amount"] = row_texts[idx + 1]
                            
    # Since "Net Payable Amount" might not be literally there, let's grab "Amount (Rs.)" from the detailed bill table bottom. Or we can leave it empty if not found.

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "BESCOM Data"
    
    headers = ["Bill No", "Billing Period", "Bill Date", "Due Date", "Tariff", "Contract Demand(KVA)",
               "90% of CD (KVA)", "Recorded Demand (KVA)", "Billing Demand (KVA)", "Net Consumption", "Net Payable Amount"]
               
    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col_num)
        cell.value = header
        cell.font = Font(bold=True)
        cell.border = Border(left=Side(style='thin'), right=Side(style='thin'), top=Side(style='thin'), bottom=Side(style='thin'))
        
    for i in range(1, 12):
        cell = ws.cell(row=2, column=i)
        if i == 1: cell.value = extracted["Bill No"]
        elif i == 2: cell.value = extracted["Billing Period"]
        elif i == 3: cell.value = extracted["Bill Date"]
        elif i == 4: cell.value = extracted["Due Date"]
        elif i == 5: cell.value = extracted["Tariff"]
        elif i == 6: cell.value = extracted["Contract Demand(KVA)"]
        elif i == 7: cell.value = extracted["90% of CD (KVA)"]
        elif i == 8: cell.value = extracted["Recorded Demand (KVA)"]
        elif i == 9: cell.value = extracted["Billing Demand (KVA)"]
        elif i == 11: cell.value = extracted["Net Payable Amount"]
        
    ws.cell(row=2, column=10).value = f"KWH\n{extracted['KWH']}"
    ws.cell(row=3, column=10).value = f"KVAH\n{extracted['KVAH']}"
    ws.cell(row=4, column=10).value = f"MD\n{extracted['MD']}"
    ws.cell(row=5, column=10).value = f"PF\n{extracted['PF']}"
    
    for row_idx in range(2, 6):
        ws.cell(row=row_idx, column=10).alignment = Alignment(wrap_text=True, vertical='center')

    for col in list(range(1, 10)) + [11]:
        ws.merge_cells(start_row=2, start_column=col, end_row=5, end_column=col)
        ws.cell(row=2, column=col).alignment = Alignment(vertical='top')
        
    # Set col widths
    for col in range(1, 12):
        ws.column_dimensions[openpyxl.utils.get_column_letter(col)].width = 20
        
    output_excel = os.path.join(output_dir, f"{job_id}.xlsx")
    wb.save(output_excel)
    return output_excel
