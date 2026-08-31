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
# TEXT VALUE EXTRACTION
# =========================

def extract_value(pattern, text, default=None):
    match = re.search(pattern, text, re.IGNORECASE)

    if match:
        return match.group(1).strip()

    return default


# =========================
# NUMBER EXTRACTION
# =========================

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
# GENERIC ITEM EXTRACTION
# =========================

def extract_items(text: str):

    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]

    items = []

    start_index = -1

    for index, line in enumerate(lines):

        if line.lower() in {
            "item",
            "description",
            "product",
            "particulars"
        }:
            start_index = index
            break

    if start_index == -1:
        return items

    data_lines = lines[start_index + 1:]

    stop_words = [
        "subtotal",
        "cgst",
        "sgst",
        "igst",
        "grand total",
        "total amount",
        "total"
    ]

    index = 0

    while index < len(data_lines) - 3:

        current_line = data_lines[index]

        if any(
            current_line.lower().startswith(word)
            for word in stop_words
        ):
            break

        quantity_match = re.fullmatch(
            r"\d+(?:\.\d+)?",
            data_lines[index + 1]
        )

        price_match = re.fullmatch(
            r"[\d,]+(?:\.\d+)?",
            data_lines[index + 2]
        )

        amount_match = re.fullmatch(
            r"[\d,]+(?:\.\d+)?",
            data_lines[index + 3]
        )

        if quantity_match and price_match and amount_match:

            quantity = float(quantity_match.group())
            unit_price = float(
                price_match.group().replace(",", "")
            )
            amount = float(
                amount_match.group().replace(",", "")
            )

            if quantity.is_integer():
                quantity = int(quantity)

            items.append({
                "name": current_line,
                "quantity": quantity,
                "unit_price": unit_price,
                "amount": amount
            })

            index += 4

        else:
            index += 1

    return items


# =========================
# INVOICE VALIDATION
# =========================

def validate_invoice(invoice_data):

    items = invoice_data["items"]

    subtotal = float(invoice_data["subtotal"] or 0)
    cgst = float(invoice_data["cgst"] or 0)
    sgst = float(invoice_data["sgst"] or 0)
    igst = float(invoice_data["igst"] or 0)
    grand_total = float(invoice_data["grand_total"] or 0)

    # Calculate total from line items
    calculated_items_total = sum(
        float(item["amount"])
        for item in items
    )

    # Check subtotal against item total
    subtotal_difference = abs(
        calculated_items_total - subtotal
    )

    subtotal_check = subtotal_difference <= 0.01

    # Calculate taxes
    calculated_tax = cgst + sgst + igst

    calculated_grand_total = (
        subtotal + calculated_tax
    )

    grand_total_difference = abs(
        calculated_grand_total - grand_total
    )

    grand_total_check = grand_total_difference <= 0.01

    # Overall status
    if subtotal_check and grand_total_check:
        status = "valid"
    else:
        status = "warning"

    return {
        "status": status,

        "subtotal_check": {
            "status": subtotal_check,
            "calculated_from_items": round(
                calculated_items_total, 2
            ),
            "invoice_subtotal": round(
                subtotal, 2
            ),
            "difference": round(
                subtotal_difference, 2
            )
        },

        "tax_check": {
            "status": True,
            "cgst": round(cgst, 2),
            "sgst": round(sgst, 2),
            "igst": round(igst, 2),
            "total_tax": round(
                calculated_tax, 2
            )
        },

        "grand_total_check": {
            "status": grand_total_check,
            "calculated_total": round(
                calculated_grand_total, 2
            ),
            "invoice_total": round(
                grand_total, 2
            ),
            "difference": round(
                grand_total_difference, 2
            )
        }
    }


# =========================
# INVOICE PARSER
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

    buyer_name = extract_value(
        r"Bill\s*To\s*:\s*([^\n]+)",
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

    items = extract_items(text)

    invoice_data = {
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

    validation = validate_invoice(
        invoice_data
    )

    return invoice_data, validation


# =========================
# INVOICE EXTRACTION API
# =========================

@router.post("/extract")
async def extract_invoice(
    file: UploadFile = File(...)
):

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

            reader = PdfReader(
                BytesIO(file_content)
            )

            for page in reader.pages:

                page_text = page.extract_text()

                if page_text:
                    extracted_text += (
                        page_text + "\n"
                    )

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

    document_type = detect_document_type(
        extracted_text
    )

    invoice_data = None
    validation = None

    if document_type == "invoice":

        invoice_data, validation = parse_invoice(
            extracted_text
        )

    return {
        "status": "success",
        "filename": file.filename,
        "content_type": file.content_type,
        "file_size_bytes": len(file_content),
        "document_type": document_type,
        "invoice_data": invoice_data,
        "validation": validation,
        "extracted_text": extracted_text.strip(),
        "extraction_status": "structured"
    }