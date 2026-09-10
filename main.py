from fastapi import FastAPI, HTTPException, Depends, Header
from pydantic import BaseModel, Field

from app.routers.invoice import router as invoice_router
from app.security import verify_api_key, authenticate_api_key
from app.clients import get_client_by_api_key

from app.usage import get_usage, get_quota
from app.plans import PLANS

from app.monitoring import (
    get_usage_summary,
    is_usage_suspicious,
)
from app.usage import get_account_usage, get_account_quota
from app.accounts import api_keys
from app.dashboard import get_dashboard_summary
from app.payment import activate_paid_plan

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

class PaymentActivationRequest(BaseModel):
    client_id: str
    plan: str
    payment_status: str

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

@app.get("/v1/usage", dependencies=[Depends(authenticate_api_key)])
def usage(x_api_key: str = Header(...)):
    return {
        "usage_count": get_usage(x_api_key)
    }


# =========================
# PLAN DETAILS
# =========================

@app.get("/v1/plan", dependencies=[Depends(authenticate_api_key)])
def plan_details(x_api_key: str = Header(...)):
    client = get_client_by_api_key(x_api_key)

    if not client:
        raise HTTPException(
            status_code=401,
            detail="Invalid or missing API key."
        )

    plan_name = client["plan"]
    plan_config = PLANS.get(plan_name, PLANS["free"])

    quota = plan_config["quota"]

    if client["activation_bonus_granted"]:
        quota += plan_config["activation_bonus"]

    used = get_usage(x_api_key)

    return {
        "plan": plan_name,
        "price": plan_config["price"],
        "quota": quota,
        "activation_bonus": plan_config["activation_bonus"],
        "activation_bonus_granted": client["activation_bonus_granted"],
        "used": used,
        "remaining": max(quota - used, 0),
    }

# =========================
# GST CALCULATE
# =========================

@app.get("/v1/monitoring", dependencies=[Depends(authenticate_api_key)])
def monitoring(x_api_key: str = Header(...)):
    auth = authenticate_api_key(x_api_key)

    if auth["type"] == "account":
        account_id = auth["key_data"]["account_id"]

        usage = get_account_usage(account_id)
        quota = get_account_quota(account_id)

    elif auth["type"] == "client":
        account_id = auth["client"]["api_key"]

        usage = get_usage(x_api_key)
        quota = get_quota(
            x_api_key,
            auth["client"]["plan"],
        )

    else:
        account_id = "environment"

        usage = get_usage(x_api_key)
        quota = get_quota(x_api_key)

    summary = get_usage_summary(
        account_id=account_id,
        usage=usage,
        quota=quota,
    )

    summary["suspicious"] = is_usage_suspicious(
        usage=summary["usage"],
        quota=summary["quota"],
    )

    if summary["suspicious"]:
        summary["suspicious_reason"] = (
            "Usage has reached 90% or more of the account quota."
        )
    else:
        summary["suspicious_reason"] = None

    return summary


# =========================
# CUSTOMER DASHBOARD
# =========================

@app.get("/v1/dashboard", dependencies=[Depends(authenticate_api_key)])
def dashboard(x_api_key: str = Header(...)):
    
    auth = authenticate_api_key(x_api_key)

    if auth["type"] == "account":
        account_id = auth["key_data"]["account_id"]

        client = get_client_by_api_key(x_api_key)

        if client:
            plan_name = client["plan"]
        else:
            plan_name = "free"

        usage = get_account_usage(account_id)
        quota = get_account_quota(account_id, plan_name)

    elif auth["type"] == "client":
        client = auth["client"]
        
        account_id = None

        for key_data in api_keys.values():
            if key_data["api_key"] == x_api_key:
                account_id = key_data["account_id"]
                break
        plan_name = client["plan"]

        usage = get_usage(x_api_key)
        quota = get_quota(x_api_key, plan_name)

    else:
        account_id = "environment"
        plan_name = "free"

        usage = get_usage(x_api_key)
        quota = get_quota(x_api_key)

    plan_config = PLANS.get(plan_name, PLANS["free"])

    return get_dashboard_summary(
        account_id=account_id,
        plan=plan_name,
        price=plan_config["price"],
        quota=quota,
        used=usage,
    )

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
# PAYMENT ACTIVATION
# =========================

@app.post("/v1/payment/activate", dependencies=[Depends(verify_api_key)])
def payment_activation(data: PaymentActivationRequest):
    activated = activate_paid_plan(
        client_id=data.client_id,
        plan=data.plan,
        payment_status=data.payment_status,
    )

    if not activated:
        raise HTTPException(
            status_code=400,
            detail="Payment activation failed.",
        )

    return {
        "client_id": data.client_id,
        "plan": data.plan,
        "payment_status": data.payment_status,
        "activated": True,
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