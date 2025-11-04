
# ocr_module.py
import io, re, os

def extract_text_pdf(file_bytes: bytes) -> str:
    import pdfplumber
    parts = []
    with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
        for page in pdf.pages:
            parts.append(page.extract_text() or "")
    return "\n".join(parts).strip()

def extract_text_docx(file_bytes: bytes) -> str:
    import docx
    bio = io.BytesIO(file_bytes)
    doc = docx.Document(bio)
    parts = [p.text for p in doc.paragraphs]
    for table in doc.tables:
        for row in table.rows:
            parts.append(" | ".join([cell.text for cell in row.cells]))
    return "\n".join(parts).strip()

def extract_text_image(file_bytes: bytes) -> str:
    from PIL import Image
    import pytesseract
    img = Image.open(io.BytesIO(file_bytes))
    return pytesseract.image_to_string(img)

def guess_fields(raw_text: str) -> dict:
    fields = {}
    # dates in forms like 01-Nov-2025 or 2025-11-01
    m = re.search(r'(\d{1,2}[-/ ](?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*[-/ ]\d{2,4}|\d{4}[-/]\d{2}[-/]\d{2})', raw_text, re.I)
    fields["date"] = m.group(1) if m else ""
    # identifiers
    m = re.search(r'(Invoice\s*No\.?:?\s*)([A-Z0-9\-\/]+)', raw_text, re.I)
    fields["invoice_no"] = m.group(2) if m else ""
    m = re.search(r'(PO\s*(Number|No\.?)\s*[:\-]?\s*)([A-Z0-9\-\/]+)', raw_text, re.I)
    fields["po_no"] = m.group(3) if m else ""
    m = re.search(r'(Bill\s*No\.?:?\s*)([A-Z0-9\-\/]+)', raw_text, re.I)
    fields["bill_no"] = m.group(2) if m else ""
    # totals
    m = re.search(r'(Grand\s*Total|Total)\s*[:\-]?\s*₹?\s*([0-9,]+(?:\.\d{2})?)', raw_text, re.I)
    fields["amount"] = m.group(2) if m else ""
    # parties
    m = re.search(r'(Vendor|Supplier)\s*[:\-]?\s*(.+)', raw_text, re.I)
    fields["vendor"] = m.group(2).strip() if m else ""
    m = re.search(r'(Bill To|Ship To|Client)\s*[:\-]?\s*(.+)', raw_text, re.I)
    fields["counterparty"] = m.group(2).strip() if m else ""
    # subject hint
    subj = ""
    for key in ("invoice_no","po_no","bill_no"):
        if fields.get(key):
            subj = f"{key.replace('_',' ').title()} {fields[key]}"
            break
    fields["subject_hint"] = subj or "Documents Summary"
    return fields

def naive_summary(text: str, max_chars: int = 600) -> str:
    text = (text or "").strip().replace("\r", "")
    if len(text) <= max_chars:
        return text
    return text[:max_chars]

def try_llm_summary(text: str, system_hint: str = "Write a crisp business summary with amounts, dates, parties, and next steps."):
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return None
    try:
        from openai import OpenAI
        client = OpenAI(api_key=api_key)
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role":"system","content":system_hint},
                {"role":"user","content":text[:12000]}
            ],
            temperature=0.2,
        )
        return resp.choices[0].message.content.strip()
    except Exception:
        return None
