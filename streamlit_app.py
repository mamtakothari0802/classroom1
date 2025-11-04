
# streamlit_app.py
import os, io, re, uuid, tempfile
import streamlit as st
import pandas as pd

from ocr_module import extract_text_pdf, extract_text_docx, extract_text_image, guess_fields, naive_summary, try_llm_summary

st.set_page_config(page_title="Multi-Doc Extractor", layout="wide")
st.title("📄➡️📊 Multi-Document Extractor (PDF • DOCX • Images)")

st.sidebar.header("Settings")
use_llm = st.sidebar.checkbox("Use LLM for better summaries (needs OPENAI_API_KEY)", value=False)

uploads = st.file_uploader(
    "Upload multiple files",
    type=["pdf","docx","jpg","jpeg","png"],
    accept_multiple_files=True
)

if uploads:
    rows = []
    raw_dump = []
    for f in uploads:
        raw = f.read()
        ext = f.name.split(".")[-1].lower()
        try:
            if ext == "pdf":
                text = extract_text_pdf(raw)
            elif ext == "docx":
                text = extract_text_docx(raw)
            elif ext in ["jpg","jpeg","png"]:
                text = extract_text_image(raw)
            else:
                text = ""
        except Exception as e:
            text = f"ERROR extracting {f.name}: {e}"
        fields = guess_fields(text)
        summary = try_llm_summary(text) if use_llm else None
        if not summary:
            summary = naive_summary(text)

        rows.append({
            "file_name": f.name,
            "type": ext.upper(),
            "date": fields.get("date",""),
            "invoice_no": fields.get("invoice_no",""),
            "po_no": fields.get("po_no",""),
            "bill_no": fields.get("bill_no",""),
            "amount": fields.get("amount",""),
            "vendor": fields.get("vendor",""),
            "counterparty": fields.get("counterparty",""),
            "subject_hint": fields.get("subject_hint",""),
            "summary": summary
        })
        raw_dump.append({"file_name": f.name, "raw_text": text})

    df = pd.DataFrame(rows)
    st.subheader("Extracted Fields")
    st.dataframe(df, use_container_width=True)

    # Excel download
    with tempfile.TemporaryDirectory() as td:
        xlsx_path = os.path.join(td, f"extracted_{uuid.uuid4().hex}.xlsx")
        with pd.ExcelWriter(xlsx_path, engine="xlsxwriter") as writer:
            df.to_excel(writer, index=False, sheet_name="extracted_fields")
            pd.DataFrame(raw_dump).to_excel(writer, index=False, sheet_name="raw_text")
        with open(xlsx_path,"rb") as fh:
            st.download_button("⬇️ Download Excel", fh.read(), "extracted.xlsx")

    # Email Draft
    st.subheader("Email Draft")
    company = st.text_input("Your Company / Sender Name", "Kothari Consulting LLP")
    recipient = st.text_input("Recipient Email", "client@example.com")

    # build subject
    subject_series = df["subject_hint"].replace("", pd.NA).dropna()
    subject = subject_series.iloc[0] if len(subject_series) else "Documents Summary & Next Steps"

    # build body
    body_lines = ["Hi Team,","","Please find a quick summary of the received documents:"]
    for r in rows:
        body_lines.append(f"- {r['file_name']} ({r['type']}):")
        for k in ["date","invoice_no","po_no","bill_no","amount","vendor","counterparty"]:
            val = r.get(k,"")
            if val:
                body_lines.append(f"   • {k.replace('_',' ').title()}: {val}")
        body_lines.append(f"   • Summary: {r['summary'][:300]}")
    body_lines += ["","I've attached the Excel with extracted fields and raw text.","","Regards,",company]
    email_body = "\n".join(body_lines)

    st.text_input("Subject", subject, key="subject")
    st.text_area("Body", email_body, height=280, key="body")

else:
    st.info("Upload multiple PDF/DOCX/JPG/PNG files to extract, summarize, export to Excel, and generate an email draft.")
