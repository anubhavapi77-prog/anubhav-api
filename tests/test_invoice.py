from app.routers.invoice import validate_invoice


def test_rajan_invoice_validation():
    invoice_data = {
        "items": [
            {
                "name": "BOSCH WM WOE701001N",
                "hsn_sac": "84501100",
                "quantity": 1,
                "unit_price": 17795.74,
                "amount": 17795.74,
                "tax_rate": 9,
                "tax": 1601.62,
            },
            {
                "name": "CURRYLEAF NS TAWA XPRO",
                "hsn_sac": "76151021",
                "quantity": 1,
                "unit_price": 276.79,
                "amount": 276.79,
                "tax_rate": 6,
                "tax": 16.61,
            },
        ],
        "subtotal": 18072.53,
        "cgst_rate": None,
        "sgst_rate": None,
        "igst_rate": None,
        "cgst": 0,
        "sgst": 0,
        "igst": 0,
        "discount": 310,
        "grand_total": 20999,
    }

    result = validate_invoice(invoice_data)

    assert result["status"] == "valid"
    assert result["subtotal_check"]["status"] is True
    assert result["tax_check"]["status"] == "valid"
    assert result["grand_total_check"]["status"] is True
    assert result["grand_total_check"]["difference"] == 0.01
def test_wrong_subtotal_is_detected():
    invoice_data = {
        "items": [
            {
                "name": "BOSCH",
                "amount": 17795.74,
                "tax_rate": 9,
                "tax": 1601.62,
            },
            {
                "name": "CURRYLEAF",
                "amount": 276.79,
                "tax_rate": 6,
                "tax": 16.61,
            },
        ],
        "subtotal": 18000.00,
        "cgst_rate": None,
        "sgst_rate": None,
        "igst_rate": None,
        "cgst": 0,
        "sgst": 0,
        "igst": 0,
        "discount": 310,
        "grand_total": 20999,
    }

    result = validate_invoice(invoice_data)

    assert result["subtotal_check"]["status"] is False


def test_wrong_grand_total_is_detected():
    invoice_data = {
        "items": [
            {
                "name": "BOSCH",
                "amount": 17795.74,
                "tax_rate": 9,
                "tax": 1601.62,
            },
            {
                "name": "CURRYLEAF",
                "amount": 276.79,
                "tax_rate": 6,
                "tax": 16.61,
            },
        ],
        "subtotal": 18072.53,
        "cgst_rate": None,
        "sgst_rate": None,
        "igst_rate": None,
        "cgst": 0,
        "sgst": 0,
        "igst": 0,
        "discount": 310,
        "grand_total": 20000,
    }

    result = validate_invoice(invoice_data)

    assert result["grand_total_check"]["status"] is False


def test_wrong_item_tax_is_detected():
    invoice_data = {
        "items": [
            {
                "name": "BOSCH",
                "amount": 17795.74,
                "tax_rate": 9,
                "tax": 1500.00,
            },
        ],
        "subtotal": 17795.74,
        "cgst_rate": None,
        "sgst_rate": None,
        "igst_rate": None,
        "cgst": 0,
        "sgst": 0,
        "igst": 0,
        "discount": 0,
        "grand_total": 19395.74,
    }

    result = validate_invoice(invoice_data)

    assert result["tax_check"]["status"] == "warning"