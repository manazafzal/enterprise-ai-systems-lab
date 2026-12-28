import sys, json, urllib.request, urllib.error, http.cookiejar, hashlib

base = sys.argv[1]
client = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))


def call(p, body=None, status=200):
    req = urllib.request.Request(
        base + p,
        data=None if body is None else json.dumps(body).encode(),
        headers={"Content-Type": "application/json", "Origin": base},
    )
    try:
        r = client.open(req, timeout=50)
    except urllib.error.HTTPError as e:
        r = e
    raw = r.read()
    assert r.status == status, (p, r.status, raw[:300])
    return json.loads(raw)


def post(case):
    return call("/apps/incident-atlas/api/multifault", {"case_id": case})


r = post("chain-masked-failure")
assert (
    r["status"] == "REPRODUCED_INTERVENTION_SET"
    and r["baseline"]["leaf"] == ["identity"]
    and r["minimal_repairs"] == [["catalog", "dispatch", "identity"]]
)
r = post("multi-route")
assert set(r["minimal_repairs"][0]) == {"ledger-db", "inventory"}
for case in ["missing-success-span", "healthy-partial"]:
    assert post(case)["status"] == "REVIEW"
assert post("healthy-complete")["status"] == "NO_FAILURE_OBSERVED"
for req in [
    {"case_id": "unknown"},
    {"case_id": "chain-masked-failure", "substitutions": ["external"]},
    {"spans": []},
]:
    call("/apps/incident-atlas/api/multifault", req, 400)
r = call("/apps/labscope/api/recorded-llm-v1")
assert (
    r["model"]["metrics"]["exact"] == 0
    and r["model"]["metrics"]["invalid"] == 16
    and r["baseline"]["metrics"]["exact"] == 16
)
r = call("/apps/labscope/api/recorded-uci-v1")
assert len(r["results"]) == 3 and all(m["release_gate"]["decision"] == "BLOCK" for m in r["results"].values())
r = call("/apps/labscope/api/recorded-provenance-v1")
assert r["llm"]["license"] == "Apache-2.0" and r["uci"]["license"] == "CC BY 4.0"
call("/apps/labscope/api/recorded-llm-v1", {}, 404)
call("/apps/labscope/recorded/repro/llm/acquire.sh", status=404)
print(
    "PASS V2 full repair/partial capture/unknown fixture, static evidence, denial of arbitrary action and"
    " script exposure"
)
print("HEALTH", call("/health"))
