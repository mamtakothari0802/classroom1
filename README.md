
# Multi-Document Extractor (Streamlit)

Upload multiple **PDF / DOCX / JPG/PNG** files in one go. The app extracts text, guesses key fields (invoice no, PO no, totals, dates, parties), exports an **Excel** with extracted fields + raw text, and generates a **client-ready email draft**.

## Features
- PDF text extraction: `pdfplumber`
- DOCX text extraction: `python-docx`
- OCR for images: `pytesseract`
- One-click **Excel export**
- Optional **LLM summaries** (set `OPENAI_API_KEY`)

## Quick Start

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
# Optional for OCR: install Tesseract (see below)
export OPENAI_API_KEY=sk-...   # optional
streamlit run streamlit_app.py
```

Open the local URL printed by Streamlit.

## Tesseract OCR (for JPG/PNG)
- **macOS**: `brew install tesseract`
- **Ubuntu/Debian**: `sudo apt-get install tesseract-ocr`
- **Windows**: Download installer from tesseract-ocr.github.io and add it to PATH.

The app still works for PDF/DOCX if OCR isn't installed.

## Deploy on Streamlit Cloud
1. Push this folder to GitHub
2. New app → pick repo → main file: `streamlit_app.py`
3. (Optional) Add secret `OPENAI_API_KEY`
4. If you need OCR on cloud, use a custom build image or skip image OCR.

## n8n Integration (high level)
- n8n **Webhook** node receives files
- Store in S3/Drive → call this service (or turn extractor into a microservice)
- Generate Excel + email body → send via **Gmail/Outlook** nodes
- Archive Excel and raw files in your DMS

## Sample Documents
See `sample_docs/` folder for 5 ready-made test files (invoice, bank statement, PO, minutes, scanned receipt).

---

Made for fast back-office automation.
