import pytest
from httpx import AsyncClient

from tests.conftest import API_HEADERS

pytestmark = pytest.mark.asyncio


async def test_create_requires_valid_key(client: AsyncClient):
    resp = await client.post(
        "/links", json={"original_url": "https://example.com"}, headers={"X-API-Key": "wrong"}
    )
    assert resp.status_code == 401


async def test_create_and_get_link(client: AsyncClient):
    resp = await client.post(
        "/links", json={"original_url": "https://example.com/page"}, headers=API_HEADERS
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["code"]
    assert body["short_url"].endswith(body["code"])
    assert body["original_url"] == "https://example.com/page"

    link_id = body["id"]
    get_resp = await client.get(f"/links/{link_id}", headers=API_HEADERS)
    assert get_resp.status_code == 200
    assert get_resp.json()["id"] == link_id


async def test_custom_alias_and_conflict(client: AsyncClient):
    payload = {"original_url": "https://example.com", "alias": "my-alias"}
    first = await client.post("/links", json=payload, headers=API_HEADERS)
    assert first.status_code == 201
    assert first.json()["code"] == "my-alias"

    second = await client.post("/links", json=payload, headers=API_HEADERS)
    assert second.status_code == 409


async def test_list_links(client: AsyncClient):
    for i in range(3):
        await client.post(
            "/links", json={"original_url": f"https://example.com/{i}"}, headers=API_HEADERS
        )
    resp = await client.get("/links", headers=API_HEADERS)
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == 3
    assert len(body["items"]) == 3


async def test_deactivate_link(client: AsyncClient):
    created = await client.post(
        "/links", json={"original_url": "https://example.com"}, headers=API_HEADERS
    )
    link_id = created.json()["id"]
    patched = await client.patch(
        f"/links/{link_id}", json={"is_active": False}, headers=API_HEADERS
    )
    assert patched.status_code == 200
    assert patched.json()["is_active"] is False
