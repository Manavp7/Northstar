# northstar-sdk (Python)

Typed client for the ABC Physical-AI Platform. Versioned with the platform
(0.1.0).

## Install
```bash
pip install ./sdk/python      # or: pip install northstar-sdk (private index)
```

## Quickstart
```python
from northstar_sdk import NorthstarClient

ns = NorthstarClient(
    factory="http://localhost:8001",
    brain="http://localhost:8002",
    roles="ml_engineer,operator",   # maps to RBAC headers
    tenant="acme-weld",
)

# 1) Engine #1: seed -> generate -> eval-gated model
samples = [{"uri": f"mem://seed/{i}.png", "defect": i % 3 == 0} for i in range(15)]
ds = ns.factory.create_seed_dataset("acme-weld", "weld-seed", samples)
job = ns.factory.run_generation(ds["id"], tenant_id="acme-weld", n_samples=200)
print("produced", job["produced"], "rejected", job["rejected"])

model = ns.factory.list_models("acme-weld")[-1]
ns.factory.promote(model["name"], "acme-weld", model["version"], "production")

# 2) Engine #2: run the agent
ns.brain.add_knowledge("acme-weld", "Halt only for high-severity porosity.")
result = ns.brain.invoke("acme-weld", "inspect weld for defects",
                         media=["mem://line/defect_01.png"])
for step in result["steps"]:
    print(step["kind"], step.get("model"), step["summary"])

# safety
ns.brain.set_killswitch("acme-weld", True)   # stop all actuation immediately
ns.close()
```

## Auth
Pass `roles=`, `tenant=`, `subject=`; the SDK sends `X-Roles`, `X-Tenant-Id`,
`X-Subject`. On an appliance with `AUTH_ENABLED=true`, RBAC is enforced per call.

## Errors
Non-2xx responses raise `NorthstarError` (with `.status`).
