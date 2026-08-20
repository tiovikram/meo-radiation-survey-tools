import fastapi.testclient

from test_api_integration import app  # reuse the fixture module's app fixture

import pytest


@pytest.fixture
def client(app):
    return fastapi.testclient.TestClient(app)


def test_survey_exact_part_joins_tid_and_see(client):
    response = client.post(
        "/v1/parts/survey",
        json={
            "part_number": "TESTPART-1",
            "altitude_km": 500.0,
            "inclination_deg": 0.0,
            "shielding_mm": 4.0,
            "lifetime_years": 5.0,
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["resolution"]["tier"] == "exact"
    assert body["tid"]["tolerance"]["qualified_to_krad"] == 50.0
    assert body["tid"]["survives"] in (True, False)
    assert body["see"]["soft_error"]["events_per_day"] > 0


def test_survey_unknown_part_returns_comparables_without_llm(client):
    response = client.post(
        "/v1/parts/survey",
        json={
            "part_number": "TESTPART-2X",
            "altitude_km": 500.0,
            "inclination_deg": 0.0,
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["resolution"]["tier"] == "comparable"
    assert body["resolution"]["matched"] == "TESTPART-1"
    assert "COMPARABLE" in body["resolution"]["note"]


def test_search_returns_exact_and_candidates(client):
    response = client.get("/v1/parts/search", params={"q": "TESTPART-1"})
    assert response.status_code == 200
    assert response.json()["exact"]["part_number"] == "TESTPART-1"
