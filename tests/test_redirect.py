import pytest
from httpx import AsyncClient

from tests.conftest import API_HEADERS

pytestmark = pytest.mark.asyncio


async def test_redirect_to_original(client: AsyncClient):
    created = await client.post(
        "/links", json={"original_url": "https://example.com/dest"}, headers=API_HEADERS
    )
    code = created.json()["code"]

    resp = await client.get(f"/{code}", follow_redirects=False)
    assert resp.status_code == 307
    assert resp.headers["location"] == "https://example.com/dest"


async def test_redirect_unknown_code(client: AsyncClient):
    resp = await client.get("/nonexistent", follow_redirects=False)
    assert resp.status_code == 404


async def test_redirect_inactive_link(client: AsyncClient):
    created = await client.post(
        "/links", json={"original_url": "https://example.com"}, headers=API_HEADERS
    )
    link_id = created.json()["id"]
    code = created.json()["code"]
    await client.patch(f"/links/{link_id}", json={"is_active": False}, headers=API_HEADERS)

    resp = await client.get(f"/{code}", follow_redirects=False)
    assert resp.status_code == 404
