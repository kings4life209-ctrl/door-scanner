"""
scanner_local.py
Educational, local-only scanner script for testing with a local simulator.

USAGE & SAFETY:
- FOR EDUCATIONAL USE ONLY. This script is intended to be used against a local simulator
  (for example, simulate_garage.py listening on http://localhost:8000/open).
- By default this script ONLY allows requests to localhost (127.0.0.1 / ::1 / localhost).
  Attempts to target non-local hosts are blocked unless you explicitly override with
  the environment variable ALLOW_REMOTE=yes AND the flag --allow-remote (this double-confirm
  is intentionally strict).
- Do NOT use this against real devices or services you do not have permission to test.

What it does:
- Iterates candidate numeric codes (configurable width and range), posts them to the
  configured target URL, respects a per-request delay to avoid excessive load, and
  reports when the simulator accepts a code.

"""

from __future__ import annotations
import argparse
import os
import sys
import time
import requests
from urllib.parse import urlparse
from typing import Iterable

# Defaults
DEFAULT_URL = "http://localhost:8000/open"
DEFAULT_WIDTH = 4
DEFAULT_DELAY = 0.01  # seconds between attempts (adjust for your local test)


def is_local_url(url: str) -> bool:
    p = urlparse(url)
    host = p.hostname or ""
    return host in ("localhost", "127.0.0.1", "::1")


def generate_numeric_codes(width: int) -> Iterable[str]:
    """Yield zero-padded numeric codes from 0..(10**width - 1).
    For example width=4 yields '0000'..'9999'.
    """
    max_val = 10 ** width
    for i in range(max_val):
        yield f"{i:0{width}d}"


def load_candidates_from_file(path: str) -> Iterable[str]:
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            code = line.strip()
            if code:
                yield code


def attempt_scan(url: str, candidates: Iterable[str], delay: float) -> str | None:
    session = requests.Session()
    headers = {"Content-Type": "application/json"}
    for idx, code in enumerate(candidates, start=1):
        try:
            resp = session.post(url, json={"code": code}, headers=headers, timeout=5)
        except requests.RequestException as e:
            print(f"[{idx}] ERROR connecting to {url}: {e}")
            return None

        status = None
        try:
            status = resp.json() if resp.content else {}
        except Exception:
            status = {}

        ok = resp.status_code == 200 and (isinstance(status, dict) and status.get("status") in ("open", "ok", "accepted"))
        print(f"[{idx}] tried {code} -> HTTP {resp.status_code}", end="")
        if isinstance(status, dict) and status:
            print(f" json={status}", end="")
        print()

        if ok:
            print(f"SUCCESS: code {code} accepted by {url}")
            return code

        time.sleep(delay)

    return None


def main(argv: list[str] | None = None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    parser = argparse.ArgumentParser(description="Educational local-only scanner (targets local simulator only)")
    parser.add_argument("--url", "-u", default=DEFAULT_URL, help="Target URL (default: http://localhost:8000/open)")
    parser.add_argument("--width", "-w", type=int, default=DEFAULT_WIDTH, help="Numeric code width (default: 4)")
    parser.add_argument("--delay", "-d", type=float, default=DEFAULT_DELAY, help="Delay between attempts in seconds (default: 0.01)")
    parser.add_argument("--candidates-file", "-c", help="Optional: path to newline-separated candidate codes to try instead of numeric range")
    parser.add_argument("--allow-remote", action="store_true", help="Allow targeting non-localhost hosts (REQUIRES env ALLOW_REMOTE=yes)")
    args = parser.parse_args(argv)

    url = args.url

    # Safety checks: require local host unless override is explicit
    if not is_local_url(url):
        env_ok = os.environ.get("ALLOW_REMOTE", "no").lower() == "yes"
        if not (args.allow_remote and env_ok):
            print("REFUSING to target non-local host. To override: set ALLOW_REMOTE=yes and pass --allow-remote")
            return 2
        else:
            print("WARNING: remote targeting enabled by user override (ALLOWED). Ensure you have permission to test the target.")

    # Build candidates iterable
    if args.candidates_file:
        if not os.path.isfile(args.candidates_file):
            print(f"Candidates file not found: {args.candidates_file}")
            return 2
        candidates_iter = load_candidates_from_file(args.candidates_file)
    else:
        if args.width <= 0 or args.width > 8:
            print("Width must be between 1 and 8")
            return 2
        candidates_iter = generate_numeric_codes(args.width)

    print(f"Starting local-only scan against {url}")
    print("Note: This script is for educational use only and should be used only against a local simulator.")

    found = attempt_scan(url, candidates_iter, args.delay)
    if found:
        print("Done: found code:", found)
        return 0
    else:
        print("Completed scan: no matching code found in the candidate set.")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
