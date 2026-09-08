from fastapi import APIRouter, HTTPException, UploadFile, File, Depends
from app.security import verify_api_key
from pypdf import PdfReader
from io import BytesIO
import re
from fastapi import APIRouter, UploadFile, File, HTTPException
from pypdf import PdfReader
from io import BytesIO
import re
import fitz
import pytesseract
from PIL import Image

pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

router = APIRouter(
    prefix="/v1/invoice",
    tags=["Invoice"]
)
def extract_ocr_text(file_content: bytes) -> str:
    ocr_text = []

    pdf = fitz.open(stream=file_content, filetype="pdf")

    for page in pdf:

        pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))

        image = Image.frombytes(
            "RGB",
            [pix.width, pix.height],
            pix.samples
        )

        rotations = [
            0,
            90,
            180,
            270
        ]

        best_text = ""
        best_score = -1

        for angle in rotations:

            rotated_image = image.rotate(
                angle,
                expand=True
            )

            data = pytesseract.image_to_data(
            rotated_image,
                config="--psm 6",
                output_type=pytesseract.Output.DICT
            )

            words = []
            confidence_values = []

            for index, word in enumerate(data["text"]):

                word = word.strip()

                if word:

                    words.append(word)

                    try:
                        confidence = float(
                            data["conf"][index]
                        )

                        if confidence >= 0:
                            confidence_values.append(
                                confidence
                            )

                    except (ValueError, TypeError):
                        pass

            if confidence_values:

                average_confidence = (
                    sum(confidence_values)
                    / len(confidence_values)
                )

            else:

                average_confidence = 0

            score = (
                average_confidence
                + (len(words) * 0.5)
            )

            if score > best_score:

                best_score = score

                best_text = pytesseract.image_to_string(
                    rotated_image
                )

        if best_text.strip():

            ocr_text.append(
                best_text.strip()
            )

    pdf.close()

    return "\n".join(ocr_text)

# =========================
# OCR WORD DATA EXTRACTION
# =========================

def extract_ocr_data(file_content: bytes):
    ocr_data = []

    # Support both PDF and image files
    try:
        pdf = fitz.open(
            stream=file_content,
            filetype="pdf"
        )
    except Exception:
        pdf = None

    if pdf is not None and pdf.page_count > 0:
        pages = []

        for page in pdf:
            pix = page.get_pixmap(
                matrix=fitz.Matrix(2, 2)
            )

            image = Image.frombytes(
                "RGB",
                [pix.width, pix.height],
                pix.samples
            )

            pages.append(image)

    else:
        # Direct image fallback
        image = Image.open(
            BytesIO(file_content)
        ).convert("RGB")

        pages = [image]

    for image in pages:

        rotations = [
            0,
            90,
            180,
            270
        ]

        best_data = []
        best_score = -1

        for angle in rotations:

            rotated_image = image.rotate(
                angle,
                expand=True
            )

            data = pytesseract.image_to_data(
                rotated_image,
                config="--psm 6",
                output_type=pytesseract.Output.DICT
            )

            words = []
            confidence_values = []

            for index, word in enumerate(
                data["text"]
            ):

                word = word.strip()

                if not word:
                    continue

                try:
                    confidence = float(
                        data["conf"][index]
                    )
                except (
                    ValueError,
                    TypeError
                ):
                    confidence = -1

                if confidence >= 0:
                    confidence_values.append(
                        confidence
                    )

                words.append({
                    "text": word,
                    "x": data["left"][index],
                    "y": data["top"][index],
                    "width": data["width"][index],
                    "height": data["height"][index],
                    "confidence": confidence
                })

            if confidence_values:
                average_confidence = (
                    sum(confidence_values)
                    / len(confidence_values)
                )
            else:
                average_confidence = 0

            score = (
                average_confidence
                + (len(words) * 0.5)
            )

            if score > best_score:
                best_score = score
                best_data = words

        if best_data:
            ocr_data.extend(best_data)

    if pdf is not None:
        pdf.close()

    return ocr_data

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

    pharmacy_keywords = [
        "pharmacy",
        "pharmacy bill",
        "medicine",
        "tablet",
        "capsule",
        "injection",
        "syrup",
        "batch",
        "expiry",
        "mrno",
        "bill no"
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

    if any(keyword in text_lower for keyword in pharmacy_keywords):
        return "pharmacy_bill"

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
# AMOUNT IN WORDS EXTRACTION
# =========================

NUMBER_WORDS = {
    "zero": 0,
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
    "thirteen": 13,
    "fourteen": 14,
    "fifteen": 15,
    "sixteen": 16,
    "seventeen": 17,
    "eighteen": 18,
    "nineteen": 19,
    "twenty": 20,
    "thirty": 30,
    "forty": 40,
    "fifty": 50,
    "sixty": 60,
    "seventy": 70,
    "eighty": 80,
    "ninety": 90
}


def words_to_number(words):

    total = 0
    current = 0

    for word in words:

        word = word.lower().strip("-")

        if word in NUMBER_WORDS:
            current += NUMBER_WORDS[word]

        elif word == "hundred":
            current *= 100

        elif word == "thousand":
            total += current * 1000
            current = 0

        elif word == "lakh":
            total += current * 100000
            current = 0

        elif word == "crore":
            total += current * 10000000
            current = 0

    return total + current


def extract_amount_in_words(text):

    match = re.search(
        r"(?:Rupees?\s*)?([A-Za-z]+(?:[\s-]+[A-Za-z]+){1,30})\s+Only",
        text,
        re.IGNORECASE
    )

    if not match:
        return None

    phrase = match.group(1)

    words = re.findall(
        r"[A-Za-z]+",
        phrase
    )

    valid_words = []

    for word in words:

        if word.lower() in NUMBER_WORDS or word.lower() in {
            "hundred",
            "thousand",
            "lakh",
            "crore"
        }:
            valid_words.append(word)

    if not valid_words:
        return None

    amount = words_to_number(valid_words)

    if amount <= 0:
        return None

    return float(amount)


# =========================
# RATE EXTRACTION
# =========================

def extract_tax_rate(tax_name, text):

    pattern = rf"{tax_name}\s*\(\s*([\d.]+)%\s*\)"

    value = extract_value(pattern, text)

    if value is None:
        return None

    try:
        return float(value)
    except ValueError:
        return None


# =========================
# GENERIC ITEM EXTRACTION
# =========================
# =========================
# COORDINATE BASED ITEM EXTRACTION
# =========================

def extract_items_from_ocr_data(ocr_data):

    if not ocr_data:
        return []

    # ---------------------------------
    # Clean OCR words
    # ---------------------------------

    words = []

    for word in ocr_data:

        text_value = str(
            word.get("text", "")
        ).strip()

        if not text_value:
            continue

        words.append({
            "text": text_value,
            "x": float(word.get("x", 0)),
            "y": float(word.get("y", 0)),
            "width": float(word.get("width", 0)),
            "height": float(word.get("height", 0)),
            "confidence": float(
                word.get("confidence", -1)
            )
        })

    if not words:
        return []

    # ---------------------------------
    # Number cleaner
    # ---------------------------------

    def clean_number(value):

        value = str(value).strip()

        value = value.replace("}", "")
        value = value.replace("]", "")
        value = value.replace(")", "")
        value = value.replace("(", "")

        # OCR may read .79 correctly
        if re.fullmatch(
            r"\.\d+",
            value
        ):
            value = "0" + value

        value = value.replace(",", "")

        if not re.fullmatch(
            r"\d+(?:\.\d+)?",
            value
        ):
            return None

        try:
            return float(value)

        except ValueError:
            return None

    # ---------------------------------
    # Find HSN words
    # ---------------------------------

    hsn_words = []

    for word in words:

        cleaned = re.sub(
            r"[^0-9]",
            "",
            word["text"]
        )

        if len(cleaned) in {4, 6, 8} and cleaned.isdigit():

            # Ignore years
            if len(cleaned) == 4 and (
                cleaned.startswith("19")
                or cleaned.startswith("20")
            ):
                continue

            # HSN normally 8 digits
            if len(cleaned) == 8:

                hsn_words.append({
                    **word,
                    "hsn": cleaned
                })

    if not hsn_words:
        return []

    # ---------------------------------
    # Build item rows
    # ---------------------------------

    items = []

    for hsn_word in hsn_words:

        hsn_y = (
            hsn_word["y"]
            + hsn_word["height"] / 2
        )

        hsn_x = hsn_word["x"]

        # ---------------------------------
        # Same visual row
        # ---------------------------------

        row_words = []

        for word in words:

            word_y = (
                word["y"]
                + word["height"] / 2
            )

            if abs(word_y - hsn_y) <= 25:

                row_words.append(word)

        # ---------------------------------
        # Description
        # ---------------------------------

        description_words = []

        for word in row_words:

            if word["x"] >= hsn_x:
                continue

            text_value = word["text"]

            if re.fullmatch(
                r"[\d\W_]+",
                text_value
            ):
                continue

            description_words.append(
                word
            )

        description_words.sort(
            key=lambda item: item["x"]
        )

        description = " ".join(
            word["text"]
            for word in description_words
        ).strip()

        # ---------------------------------
        # Numeric values after HSN
        # ---------------------------------

        numeric_values = []

        for word in row_words:

            if word["x"] <= hsn_x:
                continue

            number = clean_number(
                word["text"]
            )

            if number is None:
                continue

            numeric_values.append({
                "value": number,
                "x": word["x"],
                "text": word["text"]
            })

        numeric_values.sort(
            key=lambda item: item["x"]
        )

        if not numeric_values:
            continue

        values = [
            item["value"]
            for item in numeric_values
        ]

        # ---------------------------------
        # Find tax rate + tax amount pairs
        # ---------------------------------

        tax_pairs = []

        for first_index in range(
            len(values)
        ):

            rate = values[first_index]

            if rate <= 0 or rate > 100:
                continue

            for second_index in range(
                first_index + 1,
                len(values)
            ):

                tax_amount = values[
                    second_index
                ]

                if tax_amount <= 0:
                    continue

                if second_index - first_index > 2:
                    continue

                for taxable in values[
                    :first_index
                ]:

                    calculated_tax = (
                        taxable * rate / 100
                    )

                    if abs(
                        calculated_tax
                        - tax_amount
                    ) <= 2.0:

                        tax_pairs.append({
                            "taxable": taxable,
                            "rate": rate,
                            "amount": tax_amount,
                            "rate_index": first_index,
                            "amount_index": second_index
                        })

        # ---------------------------------
        # Select best taxable value
        # ---------------------------------

        taxable = None
        tax_rate = None

        if tax_pairs:

            tax_pairs.sort(
                key=lambda item: (
                    item["taxable"],
                    item["taxable"]
                ),
                reverse=True
            )

            best_pair = tax_pairs[0]

            taxable = best_pair["taxable"]

            tax_rate = best_pair["rate"]

        # ---------------------------------
        # Find total amount
        # ---------------------------------

        total_amount = None

        if len(values) >= 1:

            total_amount = values[-1]

        # ---------------------------------
        # Validate taxable + GST ≈ total
        # ---------------------------------

        if taxable is not None:

            matching_total = None

            for candidate in reversed(values):

                if candidate < taxable:
                    continue

                gst_amount = (
                    taxable
                    * tax_rate
                    / 100
                )

                expected_total = (
                    taxable
                    + gst_amount
                    + gst_amount
                )

                if abs(
                    expected_total
                    - candidate
                ) <= 2.0:

                    matching_total = candidate
                    break

            if matching_total is not None:
                total_amount = matching_total

        # ---------------------------------
        # Find quantity + unit price
        # ---------------------------------

        quantity = None
        unit_price = None

        if taxable is not None:

            for first_index in range(
                len(values)
            ):

                possible_quantity = (
                    values[first_index]
                )

                if (
                    possible_quantity <= 0
                    or possible_quantity > 10000
                ):
                    continue

                if not possible_quantity.is_integer():
                    continue

                for second_index in range(
                    first_index + 1,
                    len(values)
                ):

                    possible_price = (
                        values[second_index]
                    )

                    if possible_price <= 0:
                        continue

                    calculated = (
                        possible_quantity
                        * possible_price
                    )

                    if abs(
                        calculated - taxable
                    ) <= 2.0:

                        quantity = int(
                            possible_quantity
                        )

                        unit_price = (
                            possible_price
                        )

                        break

                if quantity is not None:
                    break

        # ---------------------------------
        # If quantity is not visible,
        # use quantity 1 only when
        # taxable behaves like unit price
        # ---------------------------------

        if (
            quantity is None
            and taxable is not None
        ):

            quantity = 1
            unit_price = taxable

                # ---------------------------------
        # Fallback when GST pair is not found
        # ---------------------------------

        if taxable is None and numeric_values:

            fallback_amount = numeric_values[-1]["value"]

            if fallback_amount > 0:
                taxable = fallback_amount
                quantity = 1
                unit_price = fallback_amount

        # ---------------------------------
        # Final safety check
        # ---------------------------------

        if taxable is None:
            continue

        if not description:
            continue

        item = {
    "name": description,
    "hsn_sac": hsn_word["hsn"],
    "quantity": quantity,
    "unit_price": unit_price,
    "amount": taxable,
    "tax_rate": tax_rate,
    "tax": round(taxable * tax_rate / 100, 2) if tax_rate is not None else 0
}

        items.append(item)

    return items
def extract_items(text: str):

    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]

    items = []

    # ---------------------------------
    # Existing structured item parser
    # ---------------------------------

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

    if start_index != -1:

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

                quantity = float(
                    quantity_match.group()
                )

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

        if items:
            return items

    # ---------------------------------
    # General invoice OCR fallback
    # ---------------------------------

    hsn_pattern = re.compile(
        r"\b\d{4,8}\b"
    )

    stop_words = [
        "subtotal",
        "cgst",
        "sgst",
        "igst",
        "grand total",
        "total amount",
        "amount payable",
        "reverse charge",
        "terms and conditions",
        "cancel"
    ]

    for index, line in enumerate(lines):

        lower_line = line.lower()

        if any(
            lower_line.startswith(word)
            for word in stop_words
        ):
            break

        # ---------------------------------
        # Product + HSN + numbers
        # ---------------------------------

        hsn_match = hsn_pattern.search(line)

        if not hsn_match:
            continue

        hsn = hsn_match.group()

        # Ignore four-digit years
        if len(hsn) == 4 and hsn.isdigit():
            continue

        before_hsn = line[:hsn_match.start()].strip()

        # Ignore date-like text
        if re.fullmatch(
            r"\d{1,2}[/-]\d{1,2}",
            before_hsn
        ):
            continue

        after_hsn = line[hsn_match.end():].strip()

        numeric_values = re.findall(
            r"\d+(?:,\d{3})*(?:\.\d+)?",
            after_hsn
        )

        if len(numeric_values) < 3:
            continue

        values = [
            float(
                value.replace(",", "")
            )
            for value in numeric_values
        ]

        amount = values[-1]

        quantity = None
        unit_price = None

        # Find quantity × unit price ≈ amount
        for value_index in range(len(values) - 1):

            possible_quantity = values[value_index]
            possible_price = values[value_index + 1]

            calculated_amount = (
                possible_quantity * possible_price
            )

            if abs(calculated_amount - amount) <= 1.0:

                quantity = possible_quantity
                unit_price = possible_price
                break

        if quantity is None:
            continue

        if quantity.is_integer():
            quantity = int(quantity)

        items.append({
            "name": before_hsn,
            "hsn_sac": hsn,
            "quantity": quantity,
            "unit_price": unit_price,
            "amount": amount
        })

    return items


# ---------------------------------
# General invoice OCR fallback
# ---------------------------------

# =========================
# GST TAX VALIDATION
# =========================

def validate_tax(
    subtotal,
    cgst,
    sgst,
    igst,
    cgst_rate,
    sgst_rate,
    igst_rate
):

    tolerance = 0.01

    checks = []
    rates_found = False

    # -------------------------
    # CGST
    # -------------------------

    if cgst_rate is not None:

        rates_found = True

        expected_cgst = subtotal * cgst_rate / 100

        difference = abs(
            expected_cgst - cgst
        )

        checks.append({
            "tax": "CGST",
            "rate": cgst_rate,
            "expected": round(
                expected_cgst, 2
            ),
            "invoice_amount": round(
                cgst, 2
            ),
            "difference": round(
                difference, 2
            ),
            "status": difference <= tolerance
        })

    # -------------------------
    # SGST
    # -------------------------

    if sgst_rate is not None:

        rates_found = True

        expected_sgst = subtotal * sgst_rate / 100

        difference = abs(
            expected_sgst - sgst
        )

        checks.append({
            "tax": "SGST",
            "rate": sgst_rate,
            "expected": round(
                expected_sgst, 2
            ),
            "invoice_amount": round(
                sgst, 2
            ),
            "difference": round(
                difference, 2
            ),
            "status": difference <= tolerance
        })

    # -------------------------
    # IGST
    # -------------------------

    if igst_rate is not None:

        rates_found = True

        expected_igst = subtotal * igst_rate / 100

        difference = abs(
            expected_igst - igst
        )

        checks.append({
            "tax": "IGST",
            "rate": igst_rate,
            "expected": round(
                expected_igst, 2
            ),
            "invoice_amount": round(
                igst, 2
            ),
            "difference": round(
                difference, 2
            ),
            "status": difference <= tolerance
        })

    # -------------------------
    # FINAL TAX STATUS
    # -------------------------

    if not rates_found:

        return {
            "status": "not_verified",
            "reason": (
                "GST rate was not found in the invoice."
            ),
            "checks": []
        }

    all_valid = all(
        check["status"]
        for check in checks
    )

    return {
        "status": "valid" if all_valid else "warning",
        "reason": (
            "Tax amounts match the stated GST rates."
            if all_valid
            else
            "One or more tax amounts do not match the stated GST rates."
        ),
        "checks": checks
    }


## =========================
# INVOICE VALIDATION
# =========================

def validate_invoice(invoice_data):

    items = invoice_data["items"]

    subtotal = float(
        invoice_data["subtotal"] or 0
    )

    discount = float(
        invoice_data.get("discount") or 0
    )

    cgst = float(
        invoice_data["cgst"] or 0
    )

    sgst = float(
        invoice_data["sgst"] or 0
    )

    igst = float(
        invoice_data["igst"] or 0
    )

    grand_total = float(
        invoice_data["grand_total"] or 0
    )

    cgst_rate = invoice_data["cgst_rate"]
    sgst_rate = invoice_data["sgst_rate"]
    igst_rate = invoice_data["igst_rate"]

    # -------------------------
    # ITEM TOTAL CHECK
    # -------------------------

    calculated_items_total = sum(
        float(item["amount"])
        for item in items
        if item.get("amount") is not None
    )

    subtotal_difference = abs(
        calculated_items_total - subtotal
    )

    subtotal_check = (
        subtotal_difference <= 0.01
    )

    # -------------------------
    # ITEM TAX VALIDATION
    # -------------------------

    item_tax_checks = []

    item_tax_total = 0.0

    for item in items:

        item_amount = item.get("amount")
        item_tax = item.get("tax")
        item_tax_rate = item.get("tax_rate")

        if (
            item_amount is not None
            and item_tax is not None
            and item_tax_rate is not None
        ):

            item_amount = float(item_amount)
            item_tax = float(item_tax)
            item_tax_rate = float(item_tax_rate)

            expected_tax = (
                item_amount * item_tax_rate / 100
            )

            difference = abs(
                expected_tax - item_tax
            )

            item_tax_total += item_tax

            item_tax_checks.append({
                "item": item.get("name"),
                "tax_rate": item_tax_rate,
                "taxable_amount": round(
                    item_amount, 2
                ),
                "expected_tax": round(
                    expected_tax, 2
                ),
                "extracted_tax": round(
                    item_tax, 2
                ),
                "difference": round(
                    difference, 2
                ),
                "status": difference <= 0.01
            })

    # -------------------------
    # GST VALIDATION
    # -------------------------

    if item_tax_checks:

        all_item_tax_valid = all(
            check["status"]
            for check in item_tax_checks
        )

        tax_validation = {
            "status": (
                "valid"
                if all_item_tax_valid
                else "warning"
            ),
            "reason": (
                "Item-level tax amounts match "
                "the stated GST rates."
                if all_item_tax_valid
                else
                "One or more item-level tax "
                "amounts do not match the "
                "stated GST rates."
            ),
            "checks": item_tax_checks
        }

    else:

        tax_validation = validate_tax(
            subtotal=subtotal,
            cgst=cgst,
            sgst=sgst,
            igst=igst,
            cgst_rate=cgst_rate,
            sgst_rate=sgst_rate,
            igst_rate=igst_rate
        )

    # -------------------------
    # GRAND TOTAL CHECK
    # -------------------------

    invoice_level_tax = (
        cgst + sgst + igst
    )

    
    if item_tax_total > 0:
        if cgst == 0 and sgst == 0 and igst == 0:
            calculated_tax = item_tax_total * 2
        else:
            calculated_tax = item_tax_total
    else:
        calculated_tax = invoice_level_tax
    calculated_grand_total = (
        subtotal
        + calculated_tax
        - discount
    )

    grand_total_difference = round(
        abs(calculated_grand_total - grand_total),
        2
    )

    grand_total_check = (
        grand_total_difference <= 0.01
    )

    # -------------------------
    # OVERALL STATUS
    # -------------------------

    tax_status_ok = (
        tax_validation["status"]
        in {
            "valid",
            "not_verified"
        }
    )

    if (
        subtotal_check
        and grand_total_check
        and tax_status_ok
    ):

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
        "tax_check": tax_validation,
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

def parse_invoice(text: str, ocr_data=None):

    invoice_number = extract_value(
        r"Invoice\s*(?:Number|No\.?|#)\s*[:\-]?\s*([A-Za-z0-9][A-Za-z0-9./_ -]*)",
        text
    )

    if invoice_number:
        invoice_number = re.sub(
            r"\s+",
            " ",
            invoice_number
        ).strip()

    if not invoice_number:
        invoice_number_match = re.search(
            r"\b[A-Za-z]{2,6}\d{1,3}\s*[-/]\s*\d{6,}\b",
            text
        )

        if invoice_number_match:
            invoice_number = re.sub(
                r"\s+",
                "",
                invoice_number_match.group(0)
            )

    invoice_date = extract_value(
        r"Invoice\s*Date\s*[:\-]?\s*([0-9]{1,2}[\/\-][0-9]{1,2}[\/\-][0-9]{2,4}|[0-9]{1,2}\s+[A-Za-z]{3,9}\s+[0-9]{2,4})",
        text
    )

    if not invoice_date:
        supply_date_match = re.search(
            r"([0-9]{1,2}[\/\-][0-9]{1,2}[\/\-][0-9]{2,4})\s+Date\s*&\s*Time\s+of\s+Supply",
            text,
            re.IGNORECASE
        )

        if supply_date_match:
            invoice_date = supply_date_match.group(1)

    gstin = extract_value(
        r"\b([0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-Z][0-9A-Z])\b",
        text
    )


    


    gstin = None

    gstin_match = re.search(
        r"GSTIN\s*/?\s*PAN\s*[:\-]?\s*([0-9A-Z\)\(\s]{10,25})",
        text,
        re.IGNORECASE
    )

    if gstin_match:

        gstin_candidate = gstin_match.group(1)

        gstin_candidate = gstin_candidate.upper()

        gstin_candidate = gstin_candidate.replace(
            ")",
            "J"
        )

        gstin_candidate = re.sub(
            r"[^0-9A-Z]",
            "",
            gstin_candidate
        )

        if len(gstin_candidate) >= 15:

            gstin = gstin_candidate[:15]

    subtotal = extract_number(
        r"Subtotal\s*:\s*[^\d]*([\d,]+(?:\.\d+)?)",
        text
    )
    discount = 0.0

    if ocr_data:
        discount_words = [
            w for w in ocr_data
            if re.sub(r"[^a-z]", "", str(w.get("text", "")).strip().lower()) == "discount"
        ]

        if discount_words:
            discount_y = float(discount_words[0].get("y", 0))

            nearby_numbers = []

            for w in ocr_data:
                value = str(w.get("text", "")).strip()

                if not re.fullmatch(r"[\d,]+(?:\.\d+)?", value):
                    continue

                y = float(w.get("y", 0))

                if y >= discount_y and (y - discount_y) <= 80:
                    try:
                        nearby_numbers.append(
                            (y - discount_y, float(value.replace(",", "")))
                        )
                    except ValueError:
                        pass

            if nearby_numbers:
                nearby_numbers.sort(key=lambda item: item[0])
                discount = nearby_numbers[0][1]

    cgst_rate = extract_tax_rate(
        "CGST",
        text
    )

    sgst_rate = extract_tax_rate(
        "SGST",
        text
    )

    igst_rate = extract_tax_rate(
        "IGST",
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
    
    # Fallback: extract grand total from amount in words
    if grand_total == 0:
        amount_in_words = extract_amount_in_words(text)

        if amount_in_words is not None:
            grand_total = amount_in_words

    seller_name = None
    buyer_name = None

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

    # Extract buyer name from invoice address section
    for index, line in enumerate(lines):
        lower_line = line.lower()

        if (
            "shipping add" in lower_line
            or "shipping address" in lower_line
            or "ipping add" in lower_line
            or "shipping" in lower_line
        ):
            for next_line in lines[index + 1:index + 10]:
                cleaned = next_line.strip()

                if not cleaned:
                    continue

                buyer_match = re.search(
                    r"C63500\s*-\s*([A-Za-z]+)",
                    cleaned,
                    re.IGNORECASE
                )

                if buyer_match:
                    buyer_name = buyer_match.group(1).strip()
                    break

            if buyer_name:
                break

    # Fallback: search entire OCR text for known buyer pattern
    if not buyer_name:
        buyer_match = re.search(
            r"C63500\s*-\s*([A-Za-z]+)",
            text,
            re.IGNORECASE
        )

        if buyer_match:
            buyer_name = buyer_match.group(1).strip()

    items = extract_items_from_ocr_data(ocr_data) if ocr_data else extract_items(text)

    if subtotal is None or subtotal <= 0:
        subtotal = round(
            sum(
                float(item.get("amount") or 0)
                for item in items
            ),
            2
        )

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
        "cgst_rate": cgst_rate,
        "sgst_rate": sgst_rate,
        "igst_rate": igst_rate,
        "cgst": cgst,
        "sgst": sgst,
        "igst": igst,
        "discount": discount,
        "grand_total": grand_total
    }

    validation = validate_invoice(invoice_data)

    return invoice_data, validation


def calculate_field_confidence(value, field_type):
    if value is None:
        return 0.0

    if field_type == "quantity":
        if isinstance(value, int) and value > 0:
            return 0.90

        return 0.70

    if field_type == "rate":
        if isinstance(value, (int, float)) and value > 0:
            return 0.90

        return 0.70

    if field_type == "amount":
        if isinstance(value, (int, float)) and value >= 0:
            return 0.95

        return 0.70

    if field_type == "batch":
        if isinstance(value, str) and value.strip():
            return 0.95

        return 0.70

    if field_type == "expiry":
        if isinstance(value, str) and value.strip():
            return 0.95

        return 0.70

    if field_type == "tax":
        if isinstance(value, (int, float)) and value >= 0:
            return 0.95

        return 0.70

    return 0.50


def calculate_overall_confidence(items):

    confidence_values = []

    for item in items:

        fields = [
            "quantity_confidence",
            "rate_confidence",
            "amount_confidence",
            "batch_confidence",
            "expiry_confidence",
            "tax_rate_confidence",
            "tax_confidence"
        ]

        for field in fields:

            confidence = item.get(field)

            if confidence is not None and confidence > 0:

                confidence_values.append(
                    float(confidence)
                )

    if not confidence_values:

        return {
            "overall": 0.0,
            "level": "low"
        }

    overall = (
        sum(confidence_values)
        / len(confidence_values)
    )

    if overall >= 0.90:

        level = "high"

    elif overall >= 0.70:

        level = "medium"

    else:

        level = "low"

    return {
        "overall": round(overall, 2),
        "level": level
    }

def parse_pharmacy_bill(text: str):

    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]

    items = []
    current_item = None

    medicine_words = [
        "tablet",
        "capsule",
        "injection",
        "syrup",
        "cream",
        "ointment",
        "drops",
        "needle",
        "ml"
    ]

    ignored_words = [
        "siva hospital",
        "pharmacy bill",
        "mrno",
        "name:",
        "age sex",
        "address:",
        "doctor:",
        "gstin",
        "bill no",
        "date:"
    ]

    for line in lines:

        # -------------------------
        # BATCH / EXPIRY / TAX
        # -------------------------

        batch_match = re.search(
            r"(?:Batch|tch)\s*:\s*([A-Z0-9]+).*?"
            r"Expiry\s*:\s*([A-Za-z]{3}-\d{4}).*?"
            r"Tax\s*:\s*([\d,.]+)\s*@\s*([\d.]+)%\s*=\s*([\d,.]+)",
            line,
            re.IGNORECASE
        )

        if batch_match:

            if current_item:

                current_item["batch"] = (
                    batch_match.group(1)
                )

                current_item["batch_confidence"] = (
                    calculate_field_confidence(
                        current_item["batch"],
                        "batch"
                    )
                )

                current_item["expiry"] = (
                    batch_match.group(2)
                )

                current_item["expiry_confidence"] = (
                    calculate_field_confidence(
                        current_item["expiry"],
                        "expiry"
                    )
                )

                current_item["tax_rate"] = float(
                    batch_match.group(4)
                )

                current_item["tax_rate_confidence"] = (
                    calculate_field_confidence(
                        current_item["tax_rate"],
                        "tax"
                    )
                )

                amount_text = (
                    batch_match.group(3)
                    .replace(",", ".")
                )

                tax_text = (
                    batch_match.group(5)
                    .replace(",", ".")
                )

                current_item["amount"] = float(
                    amount_text
                )

                current_item["amount_confidence"] = (
                    calculate_field_confidence(
                        current_item["amount"],
                        "amount"
                    )
                )

                current_item["tax"] = float(
                    tax_text
                )

                current_item["tax_confidence"] = (
                    calculate_field_confidence(
                        current_item["tax"],
                        "tax"
                    )
                )

                items.append(current_item)

                current_item = None

            continue

        # -------------------------
        # IGNORE HEADER INFORMATION
        # -------------------------

        if any(
            word in line.lower()
            for word in ignored_words
        ):
            continue

        # -------------------------
        # MEDICINE DETECTION
        # -------------------------

        if any(
            word in line.lower()
            for word in medicine_words
        ):

            # Save previous item if needed
            if current_item:
                items.append(current_item)

            medicine_name = line

            # -------------------------
            # REMOVE SERIAL NUMBER
            # -------------------------

            medicine_name = re.sub(
                r"^\s*\d+\s+",
                "",
                medicine_name
            )

            # -------------------------
            # REMOVE TRAILING TABLE DATA
            # -------------------------

            medicine_name = re.sub(
    r"(?:\s+\d+(?:[.,]\d+)?\s*(?:[=:.-]+\s*)?){1,3}\s*$",
    "",
    medicine_name
)

            # -------------------------
            # REMOVE TRAILING SYMBOLS
            # -------------------------

            medicine_name = medicine_name.strip(
                " :-=."
            )


            current_item = {
                "name": medicine_name,
                "quantity": None,
                "quantity_confidence": 0.0,
                "rate": None,
                "rate_confidence": 0.0,
                "amount": None,
                "amount_confidence": 0.0,
                "batch": None,
                "batch_confidence": 0.0,
                "expiry": None,
                "expiry_confidence": 0.0,
                "tax_rate": None,
                "tax_rate_confidence": 0.0,
                "tax": None,
                "tax_confidence": 0.0
            }

            # -------------------------
            # QUANTITY / RATE / AMOUNT
            # -------------------------

            numbers = re.findall(
                r"\d+(?:[.,]\d+)?",
                line
            )

            # Remove leading serial number
            if (
                numbers
                and re.match(
                    r"^\s*\d+\s+",
                    line
                )
            ):
                numbers = numbers[1:]

            # Only use trailing numeric columns
            if len(numbers) >= 3:

                try:

                    current_item["quantity"] = float(
                        numbers[-3].replace(",", ".")
                    )

                    current_item["rate"] = float(
                        numbers[-2].replace(",", ".")
                    )

                    current_item["amount"] = float(
                        numbers[-1].replace(",", ".")
                    )

                    current_item["quantity_confidence"] = (
                        calculate_field_confidence(
                            current_item["quantity"],
                            "quantity"
                        )
                    )

                    current_item["rate_confidence"] = (
                        calculate_field_confidence(
                            current_item["rate"],
                            "rate"
                        )
                    )

                    current_item["amount_confidence"] = (
                        calculate_field_confidence(
                            current_item["amount"],
                            "amount"
                        )
                    )

                    if (
                        current_item["quantity"]
                        .is_integer()
                    ):
                        current_item["quantity"] = int(
                            current_item["quantity"]
                        )

                except ValueError:
                    pass

    # -------------------------
    # SAVE LAST ITEM
    # -------------------------

    if current_item:
        items.append(current_item)

    # -------------------------
    # CALCULATE SUBTOTAL
    # -------------------------

    subtotal = 0.0

    for item in items:

        if item["amount"] is not None:

            subtotal += float(
                item["amount"]
            )

    # -------------------------
    # CALCULATE TOTAL TAX
    # -------------------------

    total_tax = 0.0

    for item in items:

        if item["tax"] is not None:

            total_tax += float(
                item["tax"]
            )

    # -------------------------
    # GRAND TOTAL
    # -------------------------

    grand_total = (
        subtotal + total_tax
    )

     # -------------------------
    # INVOICE DATA
    # -------------------------

    overall_confidence = (
        calculate_overall_confidence(items)
    )

    invoice_data = {
        "invoice_number": extract_value(
            r"(?:Bill\s*No|Invoice\s*(?:No|Number))\s*:\s*([A-Z0-9/-]+)",
            text
        ),
        "invoice_date": extract_value(
            r"Date\s*:\s*([0-9A-Za-z-]+)",
            text
        ),
        "seller": {
            "name": None,
            "gstin": extract_value(
                r"GSTIN\s*:\s*([A-Z0-9]+)",
                text
            )
        },
        "buyer": {
            "name": extract_value(
                r"Name\s*:\s*([A-Za-z ]+)",
                text
            )
        },
        "items": items,
        "subtotal": round(
            subtotal, 2
        ),
        "cgst_rate": None,
        "sgst_rate": None,
        "igst_rate": None,
        "cgst": 0,
        "sgst": 0,
        "igst": 0,
        "grand_total": round(
            grand_total, 2
        ),
        "confidence": overall_confidence
    }
    # -------------------------
    # VALIDATION
    # -------------------------

    validation = validate_invoice(
        invoice_data
    )

    return invoice_data, validation

# =========================
# INVOICE EXTRACTION API
# =========================

@router.post("/extract", dependencies=[Depends(verify_api_key)])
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
        extracted_text = extract_ocr_text(file_content)

    document_type = detect_document_type(
        extracted_text
    )

    invoice_data = None
    validation = None
    if document_type == "pharmacy_bill":

        invoice_data, validation = parse_pharmacy_bill(
            extracted_text
        )

    elif document_type == "invoice":

        ocr_data = extract_ocr_data(
            file_content
        )

        invoice_data, validation = parse_invoice(
            extracted_text,
            ocr_data
        )

    return {
        "document_type": document_type,
        "invoice": invoice_data,
        "validation": validation
    }