"""Tests for CORS: which websites may call the API from a browser. All products here are made up."""

WEBSITE = "http://localhost:3000"


def test_our_website_may_read_the_trending_list(client):
    response = client.get("/trending", headers={"Origin": WEBSITE})

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == WEBSITE


def test_another_website_is_not_allowed(client):
    response = client.get("/trending", headers={"Origin": "https://evil.example"})

    assert "access-control-allow-origin" not in response.headers


def test_the_browser_preflight_check_passes_for_our_website(client):
    response = client.options(
        "/trending",
        headers={"Origin": WEBSITE, "Access-Control-Request-Method": "GET"},
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == WEBSITE
