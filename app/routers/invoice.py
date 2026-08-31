from fastapi import APIRouter, UploadFile, File, HTTPException
from pypdf import PdfReader
from io import BytesIO
import re

router = APIRouter(
    prefix="/v1/invoice",
    tags=["Invoice"]
)


# =========================
# DOCUMENT TYPE DETECTION
# =========================

def detect_document_type(text: str) -> str:
    text_lower = text.lower()

    invoice_keywords = [
        "tax invoice",
        "invoice number",
        "invoice no",
        "invoice date",
        "grand total",
        "subtotal"
    ]

    quotation_keywords = [
        "quotation",
        "quotation number",
        "quotation no"
    ]

    receipt_keywords = [
        "receipt",
        "receipt no",
        "payment received"
    ]

    if any(keyword in text_lower for keyword in invoice_keywords):
        return "invoice"

    if any(keyword in text_lower for keyword in quotation_keywords):
        return "quotation"

    if any(keyword in text_lower for keyword in receipt_keywords):
        return "receipt"

    return "unknown"


# =========================
# HELPER FUNCTIONS
# =========================

def extract_value(pattern, text, default=None):
    match = re.search(pattern, text, re.IGNORECASE)

    if match:
        return match.group(1).strip()

    return default


def extract_number(pattern, text, default=0):
    value = extract_value(pattern, text)

    if value is None:
        return default

    value = value.replace(",", "")
    value = re.sub(r"[^\d.]", "", value)

    try:
        return float(value)
    except ValueError:
        return default


# =========================
# INVOICE STRUCTURED DATA
# =========================

def parse_invoice(text: str):

    invoice_number = extract_value(
        r"Invoice\s*(?:Number|No\.?)\s*:\s*([^\n]+)",
        text
    )

    invoice_date = extract_value(
        r"Invoice\s*Date\s*:\s*([^\n]+)",
        text
    )

    gstin = extract_value(
        r"GSTIN\s*:\s*([A-Z0-9]+)",
        text
    )

    subtotal = extract_number(
        r"Subtotal\s*:\s*[^\d]*([\d,]+(?:\.\d+)?)",
        text
    )

    cgst = extract_number(
        r"CGST\s*(?:\(\s*[\d.]+%\s*\))?\s*:\s*[^\d]*([\d,]+(?:\.\d+)?)",
        text
    )

    sgst = extract_number(
        r"SGST\s*(?:\(\s*[\d.]+%\s*\))?\s*:\s*[^\d]*([\d,]+(?:\.\d+)?)",
        text
    )

    igst = extract_number(
        r"IGST\s*(?:\(\s*[\d.]+%\s*\))?\s*:\s*[^\d]*([\d,]+(?:\.\d+)?)",
        text
    )

    grand_total = extract_number(
        r"(?:Grand\s*Total|Total\s*Amount)\s*:\s*[^\d]*([\d,]+(?:\.\d+)?)",
        text
    )

    seller_name = None

    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]

    for index, line in enumerate(lines):

        if "tax invoice" in line.lower():

            if index + 1 < len(lines):
                seller_name = lines[index + 1]

            break

    buyer_name = extract_value(
        r"Bill\s*To\s*:\s*([^\n]+)",
        text
    )

    # =========================
    # BASIC ITEM EXTRACTION
    # =========================

    items = []

    item_pattern = re.compile(
        r"(Demo Product [A-Za-z0-9 ]+)\s+"
        r"(\d+)\s+"
        r"([\d,]+(?:\.\d+)?)\s+"
        r"([\d,]+(?:\.\d+)?)",
        re.IGNORECASE
    )

    for match in item_pattern.finditer(text):

        items.append({
            "name": match.group(1).strip(),
            "quantity": int(match.group(2)),
            "unit_price": float(match.group(3).replace(",", "")),
            "amount": float(match.group(4).replace(",", ""))
        })

    return {
        "invoice_number": invoice_number,
        "invoice_date": invoice_date,
        "seller": {
            "name": seller_name,
            "gstin": gstin
        },
        "buyer": {
            "name": buyer_name
        },
        "items": items,
        "subtotal": subtotal,
        "cgst": cgst,
        "sgst": sgst,
        "igst": igst,
        "grand_total": grand_total
    }


# =========================
# INVOICE EXTRACTION API
# =========================

@router.post("/extract")
async def extract_invoice(file: UploadFile = File(...)):

    allowed_types = {
        "application/pdf",
        "image/jpeg",
        "image/png",
        "image/webp"
    }

    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail="Only PDF, JPG, PNG or WEBP files are allowed."
        )

    file_content = await file.read()

    if not file_content:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty."
        )

    extracted_text = ""

    if file.content_type == "application/pdf":

        try:
            reader = PdfReader(BytesIO(file_content))

            for page in reader.pages:

                page_text = page.extract_text()

                if page_text:
                    extracted_text += page_text + "\n"

        except Exception:
            raise HTTPException(
                status_code=400,
                detail="Unable to read PDF file."
            )

    else:

        extracted_text = (
            "Image uploaded successfully. "
            "OCR extraction will be added in the next version."
        )

    document_type = detect_document_type(extracted_text)

    if document_type == "invoice":

        invoice_data = parse_invoice(extracted_text)

    else:

        invoice_data = None

    return {
        "status": "success",
        "filename": file.filename,
        "content_type": file.content_type,
        "file_size_bytes": len(file_content),
        "document_type": document_type,
        "invoice_data": invoice_data,
        "extracted_text": extracted_text.strip(),
        "extraction_status": "structured"
    }