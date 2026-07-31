"""
Status-code coverage for routes not already exercised in depth by
test_auth.py / test_insights.py / test_analytics.py: the health check, the
/instagram/* Graph API passthroughs (mocked - see mock_ig_api in conftest.py),
and error paths that should map to specific HTTP codes.
"""
from app.services import instagram_client


class FakeIGResponse:
    def __init__(self, json_data: dict, status_code: int = 200):
        self._json = json_data
        self.status_code = status_code
        self.text = str(json_data)

    def json(self):
        return self._json


def test_health_returns_ok(client):
    resp = client.get("/health")

    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_instagram_profile_returns_the_mocked_profile(client, mock_ig_api):
    resp = client.get("/instagram/profile")

    assert resp.status_code == 200
    assert resp.json() == mock_ig_api["profile"]


def test_instagram_media_returns_the_mocked_posts(client, mock_ig_api):
    resp = client.get("/instagram/media")

    assert resp.status_code == 200
    assert resp.json() == mock_ig_api["media"]


def test_instagram_audience_returns_empty_lists_when_the_account_has_no_data(client, mock_ig_api):
    resp = client.get("/instagram/audience")

    assert resp.status_code == 200
    assert resp.json() == {"age": [], "gender": [], "city": [], "country": []}


def test_instagram_profile_returns_502_when_the_graph_api_errors(client, monkeypatch):
    def fake_get(url, params=None, timeout=None):
        return FakeIGResponse({"error": {"message": "bad token"}}, status_code=400)

    monkeypatch.setattr(instagram_client.requests, "get", fake_get)

    resp = client.get("/instagram/profile")

    assert resp.status_code == 502


def test_instagram_audience_degrades_to_empty_lists_on_a_network_error(client, monkeypatch):
    def fake_get(url, params=None, timeout=None):
        raise instagram_client.requests.RequestException("network down")

    monkeypatch.setattr(instagram_client.requests, "get", fake_get)

    # Unlike /instagram/profile, /instagram/audience never surfaces a 502 -
    # it falls back to an empty structure (see app/routers/instagram.py).
    resp = client.get("/instagram/audience")

    assert resp.status_code == 200
    assert resp.json() == {"age": [], "gender": [], "city": [], "country": []}


def test_collect_route_returns_502_when_the_graph_api_is_unreachable(client, monkeypatch):
    def fake_get(url, params=None, timeout=None):
        raise instagram_client.requests.RequestException("network down")

    monkeypatch.setattr(instagram_client.requests, "get", fake_get)

    resp = client.post("/collect")

    assert resp.status_code == 502


def test_connect_status_requires_authentication(client):
    resp = client.get("/connect/instagram/status")

    assert resp.status_code == 401


def test_ml_insights_returns_404_when_no_model_has_been_trained(client, tmp_path, monkeypatch):
    from app.ml import engagement_model

    monkeypatch.setattr(engagement_model, "MODEL_PATH", tmp_path / "engagement_model.joblib")

    resp = client.get("/ml/insights")

    assert resp.status_code == 404
