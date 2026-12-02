// An agent with a USDC wallet and no SpecStream account pays for one data call and reads the rows.
//   npm install @x402/fetch @x402/evm viem
//   PAYER_KEY=0x... npx tsx typescript/payAndCall.ts /v1/x402/companies-using '{"vendor": "Anthropic"}'
// The price is read from the 402 first, and a call above MAX_USDC_PER_CALL (default 0.10) is refused.
import { registerExactEvmScheme } from "@x402/evm/exact/client";
import { wrapFetchWithPayment, x402Client } from "@x402/fetch";
import { privateKeyToAccount } from "viem/accounts";

const API = "https://api.specstream.ai";
const BASE = "eip155:8453";
const cap = Number(process.env.MAX_USDC_PER_CALL ?? "0.10");
const path = process.argv[2] ?? "/v1/x402/companies-using";
const body = process.argv[3] ?? JSON.stringify({ vendor: "Anthropic" });
const init = { method: "POST", headers: { "Content-Type": "application/json" }, body };

const challenge = await fetch(API + path, init);
if (challenge.status !== 402) throw new Error(`expected 402, got ${challenge.status}`);
const terms = JSON.parse(Buffer.from(challenge.headers.get("PAYMENT-REQUIRED") ?? "", "base64").toString("utf8")) as {
  accepts: { network: string; amount: string }[];
};
const usdc = Number(terms.accepts.find((a) => a.network === BASE)?.amount ?? Infinity) / 1e6;
if (usdc > cap) throw new Error(`${path} costs ${usdc} USDC, above the cap of ${cap}`);

const client = new x402Client();
registerExactEvmScheme(client, { signer: privateKeyToAccount(process.env.PAYER_KEY as `0x${string}`), networks: [BASE] });
const pay = wrapFetchWithPayment(fetch, client);

const reply = await pay(API + path, init);
if (!reply.ok) throw new Error(`${path} ${reply.status}: ${await reply.text()}`);
console.error(`paid ${usdc} USDC, settlement ${(reply.headers.get("PAYMENT-RESPONSE") ?? "").slice(0, 60)}`);
console.log(JSON.stringify(await reply.json(), null, 2).slice(0, 4000));
