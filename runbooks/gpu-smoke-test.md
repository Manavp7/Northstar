# Runbook: GPU smoke test (mock -> real)

Goal: prove the platform talks to real NVIDIA NIMs on a rented GPU with a
single env flip, then run one real generation + one real perception.

## 0. Prereqs
- A GPU host (e.g. 1x H100/H200/L40S) reachable from where the platform runs.
- NVIDIA NGC API key with access to the Cosmos + Nemotron NIMs.
- `make install` already run locally.

## 1. Deploy the NIMs on the GPU host
Pull and run the NIM microservices (one per model you need). Minimum for smoke:

```bash
export NGC_API_KEY=...   # your NGC key
docker login nvcr.io -u '$oauthtoken' -p "$NGC_API_KEY"

# Nemotron Nano Omni (perception) on :9201
docker run --gpus all -p 9201:8000 -e NGC_API_KEY \
  nvcr.io/nim/nvidia/nemotron-nano-3-omni:latest

# Cosmos Predict 2.5 (generation) on :9101
docker run --gpus all -p 9101:8000 -e NGC_API_KEY \
  nvcr.io/nim/nvidia/cosmos-predict-2.5:latest
```

> Exact image tags depend on your NGC entitlement; check the NGC catalog.
> Add Super/Ultra/Transfer/Reason NIMs the same way on their ports.

## 2. Point the platform at them
In `.env`:

```bash
NORTHSTAR_MODE=real
NVIDIA_API_KEY=...                       # used as Bearer for chat endpoints
NIM_NEMOTRON_NANO_ENDPOINT=http://GPU_HOST:9201/v1
NIM_COSMOS_PREDICT_ENDPOINT=http://GPU_HOST:9101/v1
# ...set the rest as you bring them up
```

## 3. Run the smoke test
```bash
make gpu-smoke
# or: NORTHSTAR_MODE=real .venv/bin/python -m runbooks.gpu_smoke
```

Expected: health `ready: true` for Nano Omni, one perception with detections,
one Cosmos Predict artifact URI, and `RESULT: PASS`.

## 4. Flip everything on
Once smoke passes, the Factory and Brain use the real NIMs automatically - no
code change. Run `make golden-path` and `make demo` against real models.

## Rollback
Set `NORTHSTAR_MODE=mock` to return to deterministic local behavior instantly.

## Troubleshooting
- `not ready`: NIM still loading weights (can take minutes on first start), or
  the port/endpoint is wrong. `curl http://GPU_HOST:9201/v1/health/ready`.
- `401/403`: `NVIDIA_API_KEY` missing or lacks entitlement for that model.
- Timeouts: large generations exceed the 120s client timeout; lower `n_samples`
  or raise the timeout in `libs/modeladapters/base.py`.
