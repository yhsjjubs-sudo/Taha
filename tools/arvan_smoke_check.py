"""Read-only HTTP smoke checks for a running ARVAN API.

Usage:
    python tools/arvan_smoke_check.py [base_url]

This script never sends trading commands.
"""
from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request


def check_health(base_url: str, timeout: float = 8.0) -> tuple[bool, str]:
    url = base_url.rstrip("/") + "/health"
    request = urllib.request.Request(url, headers={"Accept": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            status = response.status
            body = response.read().decode("utf-8", errors="replace")
        if status != 200:
            return False, f"HTTP {status}"
        try:
            payload = json.loads(body)
        except json.JSONDecodeError:
            return False, "response is not valid JSON"
        if not isinstance(payload, dict):
            return False, "JSON root is not an object"
        return True, f"HTTP {status}; JSON object received ({len(payload)} keys)"
    except urllib.error.HTTPError as exc:
        return False, f"HTTP {exc.code}"
    except urllib.error.URLError as exc:
        return False, f"connection failed: {exc.reason}"
    except TimeoutError:
        return False, "request timed out"


def main() -> int:
    base_url = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
    ok, detail = check_health(base_url)
    label = "PASS" if ok else "FAIL"
    print(f"[{label}] {base_url.rstrip('/')}/health — {detail}")
    print("Read-only smoke check; no orders or account modifications are performed.")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
