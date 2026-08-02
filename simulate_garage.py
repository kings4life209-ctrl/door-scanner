"""
simulate_garage.py
Simple local simulator for educational testing with scanner_local.py.

FEATURES
- POST /open accepts JSON {"code": "<value>"} and returns 200 + {"status":"open"}
  when the submitted code matches the configured correct code.
- Default correct code: 0420. Override with env var SIM_CORRECT_CODE or command-line --code.
- Runs only on localhost by default (host 127.0.0.1, port 8000). Use --host/--port to change,
  but be careful — it's intended for local testing only.

USAGE (local only)
- Install dependencies: pip install flask
- Run default:
    python simulate_garage.py
- Change correct code with env:
    SIM_CORRECT_CODE=9999 python simulate_garage.py
- Or pass on command line:
    python simulate_garage.py --code 9999

SAFETY
- FOR EDUCATIONAL USE ONLY. Do not expose this simulator to public networks.
"""

from __future__ import annotations
import argparse
import os
from flask import Flask, request, jsonify

app = Flask(__name__)

# Default correct code; can be overridden by environment variable or CLI arg
DEFAULT_CODE = os.environ.get("SIM_CORRECT_CODE", "0420")
CORRECT_CODE = DEFAULT_CODE


@app.route("/", methods=["GET"])
def index():
    return (
        "<html><body><h2>Garage Simulator</h2>"
        f"<p>Accepts POST /open with JSON {{'code': 'XXXX'}}. Current correct code (server-side): <strong>{CORRECT_CODE}</strong></p>"
        "</body></html>",
        200,
    )


@app.route("/open", methods=["POST"])
def open_door():
    data = request.get_json(force=True, silent=True) or {}
    code = str(data.get("code", ""))
    app.logger.info("Attempt to open with code=%s", code)

    if code == CORRECT_CODE:
        app.logger.info("Correct code used; door opened")
        return jsonify({"status": "open"}), 200

    # Optionally, you can change this to 403 or 401 to simulate different behaviors
    return jsonify({"status": "failed"}), 401


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Simple local garage simulator for testing scanner_local.py")
    parser.add_argument("--code", help="Correct code (overrides SIM_CORRECT_CODE env) if provided")
    parser.add_argument("--host", default="127.0.0.1", help="Host to bind to (default 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000, help="Port to serve on (default 8000)")
    parser.add_argument("--debug", action="store_true", help="Run Flask in debug mode")
    return parser.parse_args(argv)


if __name__ == "__main__":
    args = parse_args()
    if args.code:
        CORRECT_CODE = args.code
    else:
        # ensure CORRECT_CODE picks up the env var default
        CORRECT_CODE = os.environ.get("SIM_CORRECT_CODE", DEFAULT_CODE)

    # Update displayed correct code on the index route (closure capture)
    # We set a simple app config key for convenience
    app.config["CORRECT_CODE"] = CORRECT_CODE

    # Informational log
    app.logger.info("Starting simulator on %s:%d with correct code=%s", args.host, args.port, CORRECT_CODE)

    # Run only on the requested host/port. Default is 127.0.0.1:8000
    app.run(host=args.host, port=args.port, debug=args.debug)
