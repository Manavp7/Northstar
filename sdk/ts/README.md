# @abc/northstar-sdk (TypeScript)

Client for the ABC Physical-AI Platform. Versioned with the platform (0.1.0).
Uses the global `fetch` (Node >= 18, browsers, edge).

## Install
```bash
npm install @abc/northstar-sdk    # private registry
# local: npm install ./sdk/ts && (cd sdk/ts && npm run build)
```

## Quickstart
```ts
import { NorthstarClient } from "@abc/northstar-sdk";

const ns = new NorthstarClient(
  "http://localhost:8001",
  "http://localhost:8002",
  { roles: "ml_engineer,operator", tenant: "acme-weld" },
);

// Engine #1
const samples = Array.from({ length: 15 }, (_, i) => ({ uri: `mem://seed/${i}.png`, defect: i % 3 === 0 }));
const ds = await ns.factory.createSeedDataset("acme-weld", "weld-seed", samples);
const job = await ns.factory.runGeneration(ds.id, "acme-weld", 200);
console.log("produced", job.produced, "rejected", job.rejected);

const models = await ns.factory.listModels("acme-weld");
const m = models.at(-1)!;
await ns.factory.promote(m.name as string, "acme-weld", m.version as number, "production");

// Engine #2
await ns.brain.addKnowledge("acme-weld", "Halt only for high-severity porosity.");
const result = await ns.brain.invoke("acme-weld", "inspect weld for defects", { media: ["mem://line/defect_01.png"] });
result.steps.forEach((s) => console.log(s.kind, s.model, s.summary));

// safety
await ns.brain.setKillswitch("acme-weld", true);
```

## Auth & errors
Pass `{ roles, tenant, subject }`; the SDK sends `X-Roles`, `X-Tenant-Id`,
`X-Subject`. Non-2xx responses throw `NorthstarError` (with `.status`).
