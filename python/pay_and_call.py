"""An agent with a USDC wallet and no SpecStream account pays for one data call and reads the rows.

    pip install "x402[evm,httpx]" httpx eth-account
    export PAYER_KEY=...          # private key of a wallet that holds USDC on Base. Never commit it.
    python python/pay_and_call.py /v1/x402/companies-using '{"vendor": "Anthropic"}'

The script reads the price from the 402 first and refuses a call priced above MAX_USDC_PER_CALL (default 0.10).
Then any x402 v2 client signs the exact amount, and the reply carries a PAYMENT-RESPONSE header naming the
transaction. Each row carries its source URL.
"""
import asyncio
import base64
import json
import os
import sys

import httpx
from eth_account import Account
from x402 import x402Client
from x402.http.clients import wrapHttpxWithPayment
from x402.mechanisms.evm.exact import register_exact_evm_client
from x402.mechanisms.evm.signers import EthAccountSigner

API = "https://api.specstream.ai"
BASE = "eip155:8453"
MAX_USDC_PER_CALL = float(os.environ.get("MAX_USDC_PER_CALL", "0.10"))


async def price(path: str, body: dict) -> float:
    async with httpx.AsyncClient(timeout=30) as plain:
        answer = await plain.post(API + path, json=body)
    if answer.status_code != 402:
        raise RuntimeError(f"expected 402, got {answer.status_code}")
    header = answer.headers["PAYMENT-REQUIRED"]
    terms = json.loads(base64.b64decode(header + "=" * (-len(header) % 4)))
    return int(next(a for a in terms["accepts"] if a["network"] == BASE)["amount"]) / 1_000_000


async def main(path: str, body: dict) -> None:
    cost = await price(path, body)
    if cost > MAX_USDC_PER_CALL:
        raise SystemExit(f"{path} costs {cost:.2f} USDC, above the cap of {MAX_USDC_PER_CALL:.2f}")
    client = x402Client()
    register_exact_evm_client(client, EthAccountSigner(Account.from_key(os.environ["PAYER_KEY"])), networks=BASE)
    async with wrapHttpxWithPayment(client, timeout=60) as http:
        reply = await http.post(API + path, json=body)
    reply.raise_for_status()
    print(f"paid {cost:.2f} USDC, settlement {reply.headers.get('PAYMENT-RESPONSE', '')[:60]}", file=sys.stderr)
    print(json.dumps(reply.json(), indent=2)[:4000])


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "/v1/x402/companies-using"
    body = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {"vendor": "Anthropic"}
    asyncio.run(main(path, body))
