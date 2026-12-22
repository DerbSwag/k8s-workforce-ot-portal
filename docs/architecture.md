# Architecture Guide — Workforce Attendance & Executive OT Portal

## 1. End-to-End Request & GitOps Flow

```mermaid
flowchart LR
    DEV["Workstation (Git + Local Build)"] -->|git push main| GH["GitHub Repo (GitOps)"]
    GH -->|Poll & Reconcile| ARGO["Argo CD (K3s Control Plane 192.0.2.40)"]
    DEV -->|ctr -n k8s.io images import| W1["K3s Worker-01 (192.0.2.41)"]

    subgraph K3S["K3s Namespace: workforce-apps"]
        direction TB
        P1["workforce-portal (:8795) — 2 Replicas"]
        P2["exec-ot-analytics (:8796) — 2 Replicas"]
        PVC1[("PVC: portal-users-state")]
        PVC2[("PVC: ot-wage-data")]
        P1 --> PVC1
        P1 --> PVC2
        P2 --> PVC2
    end

    ARGO --> K3S
    USR["HR & Supervisors"] -->|NodePort :30895| P1
    EXEC["Executives (CEO/CFO/OM)"] -->|NodePort :30896| P2
    P1 -->|ODBC 18 / TLS| SQL[("Demo MSSQL VM 192.0.2.16:1433")]
    P2 -->|ODBC 18 / TLS| SQL
```

---

## 2. Canonical Attendance & OT Rules

1. **Punch Deduplication (`15 minutes`):** Biometric punches occurring within 15 minutes of the previous punch are collapsed as hardware bounces.
2. **Shift Classification & Night Crossover:**
   - **Day Shifts:** `DAY-A` (`07:00–16:00`), `DAY-B` (`08:00–17:00`)
   - **Night Shifts:** `NIGHT-1` (`17:00–02:00`), `NIGHT-2` (`19:00–04:00`) — early-morning punches before `10:00` are evaluated against prior-day night-shift continuation.
3. **30-Minute Floor Rounding:** Overtime minutes are floored to the nearest 30-minute increment (`floor(mins / 30) * 0.5h`), capped at `12.0h/day`.
4. **Financial Cost Multipliers:**
   - Regular workday OT: `1.5x` hourly base rate (`daily_wage / 8.0`)
   - Sunday / public holiday OT: `3.0x` hourly base rate
5. **Timezone-Safe Payroll Cycle (`26–25`):**
   - Days `1–25` of month `M` map to `26/(M-1)` through `25/M`.
   - Days `26–end` of month `M` map to `26/M` through `25/(M+1)`.
   - Calculated explicitly in local calendar dates (`Asia/Bangkok`) rather than UTC `toISOString()` to avoid off-by-one day shifts between `00:00–06:59` local time.
6. **Immutable Approval Chain:** Revisions transition `DRAFT -> CONFIRMED -> HR_APPROVED`, with each revision storing a chained SHA-256 hash (`prev_hash` + payload).

---

## 3. Kubernetes Security & Reliability Baseline

| Control | Implementation | Purpose |
| :--- | :--- | :--- |
| **Non-root Execution** | `runAsNonRoot: true`, `UID/GID 10001` | Prevents container root privilege escalation |
| **Immutable Rootfs** | `readOnlyRootFilesystem: true` + `emptyDir` `/tmp` | Blocks runtime binary tampering |
| **Capability Drop** | `capabilities: drop: [ALL]`, `seccompProfile: RuntimeDefault` | Minimizes kernel attack surface |
| **Token Isolation** | `automountServiceAccountToken: false` | Prevents unnecessary K8s API access from app pods |
| **State Guardrail** | `initContainers` (`verify-user-store`) | Fails fast if PVC seed/user store is missing or corrupt |
| **Health Probes** | `startupProbe`, `readinessProbe`, `livenessProbe` on `/health` | Zero-downtime rollouts and automatic recovery |
