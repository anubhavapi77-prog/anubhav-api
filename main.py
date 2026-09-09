from fastapi import FastAPI, HTTPException, Depends, Header
from pydantic import BaseModel, Field

from app.routers.invoice import router as invoice_router
from app.security import verify_api_key

from app.usage import get_usage


app = FastAPI(
    title="ANUBHAV API",
    version="1.0.0"
)


# =========================
# GST CONFIGURATION
# =========================

VALID_GST_RATES = {0, 5, 12, 18, 28}


# =========================
# GST REQUEST
# =========================

class GSTRequest(BaseModel):
    amount: float = Field(..., gt=0)
    gst_rate: float
    tax_type: str


# =========================
# GST INCLUSIVE REQUEST
# =========================

class GSTInclusiveRequest(BaseModel):
    total_amount: float = Field(..., gt=0)
    gst_rate: float


# =========================
# HOME
# =========================

@app.get("/")
def home():
    return {
        "message": "ANUBHAV API is running",
        "status": "success"
    }

# =========================
# USAGE
# =========================

@app.get("/v1/usage", dependencies=[Depends(verify_api_key)])
def usage(x_api_key: str = Header(...)):
    return {
        "usage_count": get_usage(x_api_key)
    }


# =========================
# GST CALCULATE
# =========================

@app.post("/v1/gst/calculate", dependencies=[Depends(verify_api_key)])

def calculate_gst(data: GSTRequest):

    if data.gst_rate not in VALID_GST_RATES:
        raise HTTPException(
            status_code=400,
            detail="Invalid GST rate. Use 0, 5, 12, 18 or 28."
        )

    if data.tax_type not in {"intra_state", "inter_state"}:
        raise HTTPException(
            status_code=400,
            detail="Invalid tax_type. Use intra_state or inter_state."
        )

    gst_amount = data.amount * data.gst_rate / 100

    if data.tax_type == "intra_state":
        cgst = gst_amount / 2
        sgst = gst_amount / 2
        igst = 0
    else:
        cgst = 0
        sgst = 0
        igst = gst_amount

    total_amount = data.amount + gst_amount

    return {
        "taxable_amount": round(data.amount, 2),
        "gst_rate": data.gst_rate,
        "tax_type": data.tax_type,
        "gst_amount": round(gst_amount, 2),
        "cgst": round(cgst, 2),
        "sgst": round(sgst, 2),
        "igst": round(igst, 2),
        "total_amount": round(total_amount, 2)
    }


# =========================
# GST INCLUSIVE
# =========================

@app.post("/v1/gst/inclusive", dependencies=[Depends(verify_api_key)])
def calculate_gst_inclusive(data: GSTInclusiveRequest):

    if data.gst_rate not in VALID_GST_RATES:
        raise HTTPException(
            status_code=400,
            detail="Invalid GST rate. Use 0, 5, 12, 18 or 28."
        )

    taxable_amount = data.total_amount / (
        1 + data.gst_rate / 100
    )

    gst_amount = data.total_amount - taxable_amount

    return {
        "total_amount": round(data.total_amount, 2),
        "gst_rate": data.gst_rate,
        "taxable_amount": round(taxable_amount, 2),
        "gst_amount": round(gst_amount, 2)
    }


# =========================
# INVOICE API
# =========================

app.include_router(invoice_router)