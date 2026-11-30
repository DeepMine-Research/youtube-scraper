#!/usr/bin/env python3
"""Run the hosted Actor and print its dataset as JSON."""
import argparse
import json
import os
from pathlib import Path
from urllib.error import URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

DEFAULT_INPUT = Path(__file__).resolve().parents[1] / "input.json"
ENDPOINT = "https://api.apify.com/v2/acts/deepmine~youtube-scraper/run-sync-get-dataset-items"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def run_actor(payload, token):
    request = Request(
        ENDPOINT,
        data=json.dumps(payload, allow_nan=False).encode(),
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    request.add_unredirected_header("Authorization", f"Bearer {token}")
    with build_opener(NoRedirect()).open(request, timeout=310) as response:
        items = json.load(response)
    if not isinstance(items, list):
        raise TypeError("Apify did not return a dataset array")
    return items


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="Print the JSON input without an API call")
    parser.add_argument("input", type=Path, nargs="?", default=DEFAULT_INPUT)
    args = parser.parse_args()
    try:
        payload = json.loads(args.input.read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            raise TypeError("Actor input must be a JSON object")
        if args.dry_run:
            print(json.dumps(payload, indent=2, allow_nan=False))
            return
        token = os.environ.get("APIFY_TOKEN")
        if not token:
            parser.error("Set APIFY_TOKEN to run the Actor")
        print(json.dumps(run_actor(payload, token), indent=2, ensure_ascii=False))
    except (OSError, URLError, TypeError, ValueError) as err:
        parser.exit(1, f"Run failed: {err}\n")


if __name__ == "__main__":
    main()
