"""Ask each of the eight x402 data calls for its price, with no wallet and no key. Nothing is paid.

    python python/challenge.py

Each call answers 402 Payment Required with a PAYMENT-REQUIRED header: x402's exact scheme, the price in USDC
(6 decimals) on Base, Arbitrum and Polygon. Standard library only.
"""
import base64
import json
import urllib.error
import urllib.request
from pathlib import Path

API = "https://api.specstream.ai"
NETWORKS = {"eip155:8453": "Base", "eip155:42161": "Arbitrum", "eip155:137": "Polygon"}
ENDPOINTS = json.loads((Path(__file__).resolve().parent.parent / "endpoints.json").read_text())


def challenge(path: str, body: dict) -> dict:
    request = urllib.request.Request(API + path, data=json.dumps(body).encode(), method="POST",
                                     headers={"Content-Type": "application/json"})
    try:
        urllib.request.urlopen(request, timeout=30)
    except urllib.error.HTTPError as answer:
        if answer.code != 402:
            raise
        header = answer.headers.get("PAYMENT-REQUIRED") or ""
        return json.loads(base64.b64decode(header + "=" * (-len(header) % 4)))
    raise RuntimeError(f"{path}: expected 402 Payment Required")


if __name__ == "__main__":
    for endpoint in ENDPOINTS:
        terms = challenge(endpoint["path"], endpoint["body"])
        offers = ", ".join(f"{NETWORKS.get(a['network'], a['network'])} {int(a['amount']) / 1_000_000:.2f}"
                           for a in terms["accepts"])
        print(f"{endpoint['path']:32} {terms['accepts'][0]['scheme']:6} USDC {offers}")
