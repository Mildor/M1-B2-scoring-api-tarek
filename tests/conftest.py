"""Shared fixtures for M1-B2 tests."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    """Run the model contract test first, before any API test."""
    items.sort(key=lambda item: "test_model_contract" not in item.nodeid)


@pytest.fixture(scope="module")
def client() -> TestClient:
    """TestClient with lifespan triggered (model loaded)."""
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def valid_payload() -> dict:
    """Valid loan application payload."""
    return {
        "loan_amnt": 7600,
        "installment": 250.22,
        "int_rate": 11.39,
        "annual_inc": 72500,
        "dti": 13.12,
        "delinq_2yrs": 1,
        "fico_range_low": 725,
        "revol_util": 48.0,
        "term": "36 months",
        "grade": "B",
        "emp_length": "3 years",
        "home_ownership": "MORTGAGE",
        "verification_status": "Verified",
        "purpose": "debt_consolidation",
    }


@pytest.fixture
def wrong_type_payload() -> dict:
    """Wrong type loan application payload."""
    return {
        "loan_amnt": "string instead of int",
        "installment": 250.22,
        "int_rate": 11.39,
        "annual_inc": 72500,
        "dti": 13.12,
        "delinq_2yrs": 1,
        "fico_range_low": 725,
        "revol_util": 48.0,
        "term": "36 months",
        "grade": "B",
        "emp_length": "3 years",
        "home_ownership": "MORTGAGE",
        "verification_status": "Verified",
        "purpose": "debt_consolidation",
    }
    
    
@pytest.fixture
def out_of_bounds_payload() -> dict:
    """Wrong type loan application payload."""
    return {
        "loan_amnt": -100,
        "installment": 250.22,
        "int_rate": 11.39,
        "annual_inc": 72500,
        "dti": 13.12,
        "delinq_2yrs": 1,
        "fico_range_low": 725,
        "revol_util": 48.0,
        "term": "36 months",
        "grade": "B",
        "emp_length": "3 years",
        "home_ownership": "MORTGAGE",
        "verification_status": "Verified",
        "purpose": "debt_consolidation",
    }
