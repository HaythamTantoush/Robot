import requests, json
from config import HA_URL, HA_TOKEN

def _hdr():
    if not HA_TOKEN:
        raise RuntimeError("HA_TOKEN missing. Set it in .env")
    return {"Authorization": f"Bearer {HA_TOKEN}",
            "Content-Type": "application/json"}

def test_connection():
    r = requests.get(f"{HA_URL}/api/", headers=_hdr(), timeout=6)
    print("[HA] GET /api ->", r.status_code, r.text[:80])
    return r.status_code == 200

def call_service(domain:str, service:str, entity_id:str, data:dict|None=None):
    url = f"{HA_URL}/api/services/{domain}/{service}"
    payload = {"entity_id": entity_id}
    if data: payload.update(data)
    r = requests.post(url, headers=_hdr(), data=json.dumps(payload), timeout=6)
    print(f"[HA] {domain}.{service} ->", r.status_code)
    return r.ok

def get_state(entity_id:str):
    r = requests.get(f"{HA_URL}/api/states/{entity_id}", headers=_hdr(), timeout=6)
    return (r.status_code, r.json() if r.ok else r.text)
import requests

def ha_get(path: str, timeout: int = 8):
    """
    Simple GET helper for Home Assistant REST API.
    Example: ha_get("/api/states/input_boolean.neo_test_switch")
    Returns: response.json() on 200, otherwise a string with the error/status.
    """
    base = HA_URL.rstrip("/")
    url = f"{base}{path}"
    try:
        r = requests.get(
            url,
            headers={
                "Authorization": f"Bearer {HA_TOKEN}",
                "Content-Type": "application/json",
            },
            timeout=timeout,
        )
        if r.status_code == 200:
            return r.json()
        return f"{r.status_code}: {r.text}"
    except Exception as e:
        return f"GET error: {e}"
