"""Pydantic schemas for the Pyrenex Risk API."""
from __future__ import annotations

from typing import Annotated
from pydantic import BaseModel, Field, StringConstraints

NonEmptyStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]

class LoanApplication(BaseModel):
    """Input schema for /predict aligned with pyrenex_risk_v2.json feature_columns."""

    # Numeric features
    loan_amnt: float = Field(..., ge=500, le=40_000, description="Loan amount (USD)")
    installment: float = Field(..., ge=0, description="Monthly payment owed by the borrower (USD)")
    int_rate: float = Field(..., ge=0, le=50, description="Interest rate (%)")
    annual_inc: float = Field(..., ge=0, le=10_000_000, description="Annual income (USD)")
    dti: float = Field(..., ge=0, description="Debt-to-income ratio (%)")
    delinq_2yrs: float = Field(..., ge=0, description="Number of 30+ days past-due delinquencies in the past 2 years")
    fico_range_low: float = Field(..., ge=300, le=850, description="Lower boundary of the borrower's FICO score range")
    revol_util: float = Field(..., ge=0, le=200, description="Revolving line utilization rate (%)")

    # Categorical features
    term: NonEmptyStr = Field(..., description="Loan term, e.g. '36 months' or '60 months'")
    grade: NonEmptyStr = Field(..., description="LC assigned loan grade, e.g. 'A' through 'G'")
    emp_length: NonEmptyStr = Field(..., description="Employment length, e.g. '10+ years', '< 1 year'")
    home_ownership: NonEmptyStr = Field(..., description="Home ownership status, e.g. 'RENT', 'MORTGAGE', 'OWN'")
    verification_status: NonEmptyStr = Field(..., description="Income verification status, e.g. 'Verified', 'Not Verified'")
    purpose: NonEmptyStr = Field(..., description="Purpose of the loan")


class Prediction(BaseModel):
    """Output schema for /predict."""

    prediction: int = Field(..., description="0 = Fully Paid, 1 = Charged Off")
    probability: float = Field(..., ge=0.0, le=1.0)
    model_version: NonEmptyStr
    request_id: NonEmptyStr


class HealthResponse(BaseModel):
    status: NonEmptyStr
