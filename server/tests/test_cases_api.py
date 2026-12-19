import copy

from app.catalog import sample_cases

from .conftest import headers

ALICE, BOB = headers("alice"), headers("bob")


def valid_case(title="My case"):
    case = copy.deepcopy(sample_cases()[0])
    case["title"] = title
    return case


async def test_health_and_catalog_are_public(client):
    assert (await client.get("/api/health")).json() == {"status": "ok"}
    catalog = (await client.get("/api/catalog")).json()
    assert catalog["scenes"] and catalog["props"]


async def test_auth_required_and_tokens_verified(client):
    assert (await client.get("/api/me")).status_code == 401
    assert (await client.get("/api/me", headers={"Authorization": "Bearer bad-token"})).status_code == 401
    me = await client.get("/api/me", headers=ALICE)
    assert me.status_code == 200 and me.json()["email"] == "alice@example.com"


async def test_guests_see_published_samples_first_but_cannot_write(client):
    listing = (await client.get("/api/cases/published")).json()
    assert [c["id"] for c in listing][:2] == ["missing-analyst", "silent-frequency"]
    assert all("ownerUid" not in c for c in listing)
    assert (await client.post("/api/cases", json=valid_case())).status_code == 401


async def test_create_update_with_version_check(client):
    created = (await client.post("/api/cases", json=valid_case(), headers=ALICE)).json()
    assert created["mine"] and not created["published"] and created["version"] == 1
    body = {**valid_case("Renamed"), "version": 1}
    updated = await client.put(f"/api/cases/{created['id']}", json=body, headers=ALICE)
    assert updated.status_code == 200 and updated.json()["version"] == 2 and updated.json()["title"] == "Renamed"
    stale = await client.put(f"/api/cases/{created['id']}", json=body, headers=ALICE)
    assert stale.status_code == 409


async def test_private_cases_are_isolated_between_users(client):
    case = (await client.post("/api/cases", json=valid_case(), headers=ALICE)).json()
    url = f"/api/cases/{case['id']}"
    assert (await client.get(url)).status_code == 404
    assert (await client.get(url, headers=BOB)).status_code == 404
    assert (await client.put(url, json={**valid_case(), "version": 1}, headers=BOB)).status_code == 404
    assert (await client.delete(url, headers=BOB)).status_code == 404
    assert (await client.get(url, headers=ALICE)).status_code == 200
    mine_bob = (await client.get("/api/cases/mine", headers=BOB)).json()
    assert mine_bob == []


async def test_sample_cases_are_read_only_but_can_be_duplicated(client):
    put = await client.put("/api/cases/missing-analyst", json={**valid_case(), "version": 1}, headers=ALICE)
    assert put.status_code == 403
    assert (await client.delete("/api/cases/missing-analyst", headers=ALICE)).status_code == 403
    copy_ = await client.post("/api/cases/missing-analyst/duplicate", headers=ALICE)
    assert copy_.status_code == 201 and copy_.json()["title"].endswith("(copy)") and copy_.json()["mine"]


async def test_publish_requires_verified_email_and_valid_case(client):
    case = (await client.post("/api/cases", json=valid_case(), headers=ALICE)).json()
    url = f"/api/cases/{case['id']}/publish"
    assert (await client.post(url, headers=headers("alice", verified=False))).status_code == 403

    broken = (await client.post("/api/cases", json={**valid_case(), "title": ""}, headers=ALICE)).json()
    resp = await client.post(f"/api/cases/{broken['id']}/publish", headers=ALICE)
    assert resp.status_code == 422 and "Give the case a title." in resp.json()["detail"]["issues"]

    published = await client.post(url, headers=ALICE)
    assert published.status_code == 200 and published.json()["published"]
    assert any(c["id"] == case["id"] for c in (await client.get("/api/cases/published")).json())
    assert (await client.get(f"/api/cases/{case['id']}")).status_code == 200  # guests can play it


async def test_editing_a_published_case_into_an_invalid_state_unpublishes_it(client):
    case = (await client.post("/api/cases", json=valid_case(), headers=ALICE)).json()
    await client.post(f"/api/cases/{case['id']}/publish", headers=ALICE)
    resp = await client.put(f"/api/cases/{case['id']}", json={**valid_case(""), "version": 2}, headers=ALICE)
    assert resp.status_code == 200 and resp.json()["published"] is False


async def test_oversized_or_unsafe_payloads_are_rejected(client):
    bad_image = valid_case()
    bad_image["scenes"][0]["image"] = "javascript:alert(1)"
    assert (await client.post("/api/cases", json=bad_image, headers=ALICE)).status_code == 422
    too_many = valid_case()
    too_many["scenes"] = too_many["scenes"] * 13
    assert (await client.post("/api/cases", json=too_many, headers=ALICE)).status_code == 422


async def test_local_import_happens_once(client):
    resp = await client.post("/api/cases/import-local", json={"cases": [valid_case("A"), valid_case("B")]}, headers=ALICE)
    assert resp.status_code == 201 and len(resp.json()) == 2 and not any(c["published"] for c in resp.json())
    assert (await client.get("/api/me", headers=ALICE)).json()["localImportDone"] is True
    again = await client.post("/api/cases/import-local", json={"cases": [valid_case()]}, headers=ALICE)
    assert again.status_code == 409


async def test_profile_update_and_account_deletion(client):
    me = await client.patch("/api/me", json={"displayName": "Detective A"}, headers=ALICE)
    assert me.json()["displayName"] == "Detective A"
    await client.post("/api/cases", json=valid_case(), headers=ALICE)
    assert (await client.delete("/api/me", headers=ALICE)).status_code == 204
    assert (await client.get("/api/cases/mine", headers=ALICE)).json() == []
