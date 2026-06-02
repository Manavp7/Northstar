# Northstar Physical-AI Platform Frontend Console Runbook

This runbook describes how to build, run, and interact with the **Northstar Physical-AI Platform Console**, a custom React + Vite + TypeScript + Tailwind CSS application implementing the complete "Industrial Precision" design specification.

## Core Architecture & Features

The frontend serves as the centralized visual control center for the two primary Physical-AI engines:
1. **Cosmos Factory Console (Engine #1)**: Orchestrates synthetic visual augmentations (Nvidia Cosmos 3), curated dataset lifecycles, and Readiness-gated evaluation reporting.
2. **Nemotron Brain Ops Console (Engine #2)**: Monitors edge inference, visualizes real-time perception/reasoning trace timelines, indexes pgvector RAG SOP groundings, and exposes safety actuations.

### Dual Connection Modes (`MODE=mock|real`)

To guarantee frictionless developer onboarding and interactive pitch capabilities out of the box, the frontend has been designed with a stateful **Dual Connection Adapter**:
* **MOCK Mode (Default)**: Runs entirely client-side using robust state-machine simulators (integrated in Zustand). It emulates real-time pipeline job runs, model evaluations, cryptographic SHA-256 ledger transactions, and agent trace invokes—fully playable without running any local servers.
* **REAL Mode**: Interacts directly with the live running FastAPI backends (`:8001` for Factory, `:8002` for Brain) over CORS, sending real inference frames, updating real datasets, and querying actual vector schemas.

---

## Getting Started & Installation

### Prerequisites

* **Node.js**: `v18+`
* **NPM**: `v9+` or Yarn / Pnpm equivalent

### Local Development Setup

1. **Install Dependencies**:
   Navigate to the `frontend/` folder and install NPM packages:
   ```bash
   cd frontend
   npm install
   ```

2. **Run Dev Server**:
   Start the Vite local hot-reloader:
   ```bash
   npm run dev
   ```
   The console will boot on `http://localhost:3000` (or the next available port).

3. **Production Build & Preview**:
   ```bash
   npm run build
   npm run preview
   ```

---

## Console Tour & Guided Walkthroughs

### 1. Central Control & Safety
* **Tenant Switcher**: Dropdown in the top Command Bar instantly re-binds the active context schema.
* **Emergency Killswitch**: Located globally in the upper right. Click the **Power icon** to engage/release the line halt block. When engaged, all physical line actuation steps route into simulated/blocked bypass instantly.
* **Server Status Flags**: Indicators `F` (Factory) and `B` (Brain) flash green when live services are online.

### 2. Guided Weld-QC Sandbox (Playground)
We recommend showing this screen first during pitches. It maps the end-to-end "Golden-Path" Weld-QC story:
* **Step 1 (Curate)**: Demonstrates the cold-start ingest of a 15-frame seed defect dataset.
* **Step 2 (Generate)**: Simulates synthetic dataset scale-up using Cosmos Predict.
* **Step 3 (Promote)**: Passes model quality checks and promotes the candidate weights to active live.
* **Step 4 (Perceive)**: Triggers an edge-perception cycle, demonstrating real-time Nemotron reasoning and tool activation.

### 3. Trace Log Explorer & Timeline
* Go to **Agent Traces** to view full step timelines: `perceive → reason → plan → act`.
* Click `DEBUGPAYLOAD` on any step to open a drawer displaying the raw JSON arguments and outputs.
* Triggers representing ambiguous frames will invoke a haptic review warning, showing how the human-in-the-loop escalation operates under real-world drift.

### 4. Gated Evaluation Reports
* Open **Model Registry** and select any candidate model to review its auto-generated **Model Card**.
* Click **Evaluation & Readiness Gate** to inspect high-precision actual recall, FRR, and FID scores.

### 5. Cryptographic Ledger Verification
* Go to the **Audit Ledger** screen.
* Click **VERIFY LEDGER INTEGRITY** to run sequential SHA-256 block chain verification. The table sequentially checks the parent hash link, asserting ledger state tamper protection.
