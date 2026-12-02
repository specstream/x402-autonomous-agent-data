// Ask each of the eight x402 data calls for its price, with no wallet and no key. Nothing is paid. Node 18+.
//   npx tsx typescript/challenge.ts
import { readFileSync } from "node:fs";

const API = "https://api.specstream.ai";
const NETWORKS: Record<string, string> = { "eip155:8453": "Base", "eip155:42161": "Arbitrum", "eip155:137": "Polygon" };

interface Endpoint {
  path: string;
  usdc: string;
  body: Record<string, unknown>;
}

interface Offer {
  scheme: string;
  network: string;
  amount: string;
}

const endpoints = JSON.parse(readFileSync(new URL("../endpoints.json", import.meta.url), "utf8")) as Endpoint[];

export async function challenge(path: string, body: Record<string, unknown>): Promise<Offer[]> {
  const response = await fetch(API + path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  if (response.status !== 402) throw new Error(`${path}: expected 402, got ${response.status}`);
  const terms = JSON.parse(Buffer.from(response.headers.get("PAYMENT-REQUIRED") ?? "", "base64").toString("utf8")) as { accepts: Offer[] };
  return terms.accepts;
}

for (const endpoint of endpoints) {
  const offers = await challenge(endpoint.path, endpoint.body);
  const prices = offers.map((o) => `${NETWORKS[o.network] ?? o.network} ${(Number(o.amount) / 1e6).toFixed(2)}`).join(", ");
  console.log(`${endpoint.path.padEnd(32)} ${offers[0].scheme}  USDC ${prices}`);
}
