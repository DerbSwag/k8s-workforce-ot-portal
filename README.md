# Kubernetes Workforce Attendance & Executive OT Analytics Portal

> **Sanitized Portfolio & Reference Architecture** — A two-tier Workforce Attendance & Overtime Cost Intelligence platform deployed on **K3s** via **GitOps (Argo CD)**, featuring hardened non-root containers, timezone-safe payroll cycle analytics (`26–25`), and deterministic attendance rules.

![Architecture Blueprint](docs/assets/architecture.png)

---

## 1. Overview

This repository demonstrates a production-inspired architecture for transforming raw biometric time-clock punches into audited attendance records and executive overtime (OT) cost dashboards.

All hostnames, IP addresses (`192.0.2.0/24` per RFC 5737), database schemas, department codes, and sample payloads are **100% synthetic**.

### Core Capabilities
- **Two-Tier Application Split:**
  - **Workforce Attendance Portal (`:8795` / NodePort `30895`):** Shift matching (Day & Night crossover), 15-minute punch deduplication, 30-minute floor rounding, and multi-tier approval (`DRAFT -> CONFIRMED -> HR_APPROVED`) with chained SHA-256 revision hashes.
  - **Executive OT Cost Analytics (`:8796` / NodePort `30896`):** Converts approved OT hours into financial cost (`1.5x` regular / `3.0x` holiday), ranks top cost-center departments, tracks `26–25` payroll cycle accumulation, and exports UTF-8-safe `.xlsx` / `.csv` reports.
- **Hardened K3s Runtime:**
  - Non-root `UID/GID 10001`, `readOnlyRootFilesystem: true`, `allowPrivilegeEscalation: false`, `capabilities: drop: [ALL]`, `seccompProfile: RuntimeDefault`, and `automountServiceAccountToken: false`.
  - `initContainers` validate persistent user/state stores before starting application pods.
  - `startupProbe`, `readinessProbe`, and `livenessProbe` on `/health`.
- **Resilient Container & DB Integration:**
  - Python 3.11 slim image with Microsoft ODBC Driver 18 and `/etc/odbcinst.ini` Driver 17 alias for backward-compatible SQL Server connections.
  - Timezone-safe `26–25` payroll period calculation pinned to local calendar dates (`Asia/Bangkok`) to prevent off-by-one UTC `toISOString()` drift.

---

## 2. Service & Port Matrix (Sanitized)

| Service | Namespace | Container Port | K3s NodePort | Primary Responsibility |
| :--- | :--- | :--- | :--- | :--- |
| `workforce-portal-svc` | `workforce-apps` | `8795/TCP` | `30895/TCP` | Shift matching, punch normalization, supervisor confirmation |
| `exec-ot-analytics-svc` | `workforce-apps` | `8796/TCP` | `30896/TCP` | Financial OT cost ranking, `26–25` cycle trends, Excel/CSV export |
| `demo-mssql` (External VM) | — | `1433/TCP` | — | Synthetic `demo_hr_db` read-only attendance & employee master |

---

## 3. Repository Structure

```text
k8s-workforce-ot-portal/
├── README.md
├── LICENSE
├── .gitignore
├── docs/
│   ├── architecture.md               # Detailed K3s, domain rules, and security baseline
│   └── assets/
│       ├── architecture.html         # Self-contained 1800x820 blueprint source
│       └── architecture.png          # Rendered architecture diagram
├── k8s/
│   ├── deployment-portal.yaml        # Hardened K3s Deployment + Service (:8795 / 30895)
│   └── deployment-exec-ot.yaml       # Hardened K3s Deployment + Service (:8796 / 30896)
├── examples/
│   └── Dockerfile.example            # Python 3.11 + ODBC 18 (Driver 17 alias) + non-root
└── demo/
    ├── ot_engine.py                  # Sanitized attendance, 26-25 cycle & OT cost engine
    └── test_ot_engine.py             # Pytest suite (dedup, rounding, leap-year boundaries)
```

---

## 4. Quick Local Verification (Demo Engine)

Run the self-contained Python unit tests without any external database:

```bash
python -m pytest demo/test_ot_engine.py -v
```
