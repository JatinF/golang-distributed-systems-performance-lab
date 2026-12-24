# Architecture

`golang-distributed-systems-performance-lab` runs as a single Go process on `127.0.0.1` for synthetic tenant `SYN-TENANT-QUORUM`. All hot-path dependencies (Redis-protocol cache, NATS JetStream, and PostgreSQL) are embedded inside the process trust boundary. Remote systems are represented as fail-closed gates (`internal/gates`), never dialed.

## Visual Overview

![Components, data flow, and trust boundary](diagrams/components.svg)

![Hand-drawn architecture overview](diagrams/sketch-architecture.svg)

```mermaid
flowchart TB
    subgraph Boundary["Process Trust Boundary · Single Go Process (127.0.0.1)"]
        direction TB
        subgraph Entry["Entry & Harness"]
            http["HTTP API (:8096)<br/>/health · /v1/gates · /v1/jobs"]
            grpc["gRPC (ephemeral)<br/>Work.Submit · Work.Stream"]
            cli["cmd/lab Harness<br/>bench · demo · check · pprof"]
            fault["Faults & Redact<br/>drop · dup · delay · slow"]
        end

        subgraph HotPath["Request Hot Path"]
            id["1. Identity<br/>Ed25519 in-memory · fail-closed"]
            led["2. Ledger<br/>1 success per id · retry on fail"]
            pool["3. Worker Pool<br/>bounded queue · SHA-256 · 429"]
            ack["4. Commit & Ack<br/>cache fill · pgx tx · JS ack"]
            id --> led --> pool --> ack
        end

        subgraph Embedded["Embedded Loopback Dependencies (127.0.0.1)"]
            cache["miniredis Cache<br/>hit · miss · cache_unavailable"]
            js["NATS JetStream<br/>SYN_STREAM_JOBS · SYN-DURABLE-POOL"]
            pg["Embedded PostgreSQL<br/>pgx tx · 8 racers -> 1 winner"]
        end

        gates["internal/gates<br/>unset: not-run · set: blocked, never dialed"]

        http -->|Bearer JWT| id
        grpc -->|Metadata JWT| id
        cli -.->|load matrix| pool
        fault -.->|inject| js
        js -->|deliver / replay| led
        pool -->|get / set| cache
        ack -->|tx commit| pg
        ack -.->|ack after commit| js
    end

    subgraph Outside["Outside Trust Boundary · Not Contacted"]
        rpg["Remote PostgreSQL"]
        rre["Remote Redis"]
        rna["Remote NATS"]
        oidc["OIDC / Docker / K8s"]
    end

    gates -.->|blocked · no dial| Outside
```

## Trust Boundary

- **Inside:** The Go process, `127.0.0.1` loopback listeners (HTTP `:8096`, ephemeral gRPC, `miniredis`, embedded NATS JetStream, embedded PostgreSQL), and temporary runtime/file-store directories.
- **Outside:** Remote PostgreSQL, Redis, NATS, external OIDC issuers, Docker, and Kubernetes. If a remote URL environment variable is unset, its gate reports `not-run`. If set, `internal/gates` blocks it—the value is neither dialed nor printed.
- **Secrets & Redaction:** Ed25519 signing keys stay in memory only. Bearer tokens and database DSNs are redacted from logs via `internal/redact`.

## Request Hot Path & Failure Semantics

Every job passes four deterministic stages:

1. **Identity (`internal/identity`)** — Verifies the Ed25519 lab bearer token (`iss: https://syn.lab/perf-lab`, `aud: lab://SYN-TENANT-QUORUM`, `sub: SYN-WORKER-INTAKE`). OPA is intentionally kept off the hot path ([ADR 006](adr/006-opa.md)). Verification fails closed with `unauthenticated`, `token_expired`, `signature_invalid`, `audience_mismatch`, or `token_invalid`.
2. **Idempotency Ledger (`internal/ledger`)** — Remembers a successful job ID once. Concurrent callers for the same ID share the in-flight result; subsequent callers receive `duplicate`. Failed attempts are not recorded, preserving safe retries.
3. **Worker Pool (`internal/pool`, `internal/work`)** — Bounded queue guarded by a mutex and condition variable, executing SHA-256 work across configurable worker counts (`1`, `8`, `32`, `128`). Stops cleanly with `backpressure` (HTTP 429 / gRPC `ResourceExhausted`), `deadline_exceeded`, `cancelled`, or `shutting_down` while draining admitted work.
4. **Commit & Ack (`internal/cache`, `internal/store`, `internal/stream`)** — Fills cache, commits PostgreSQL `pgx` transactions (8 concurrent `Complete` racers produce 1 winner with `applies = 1`), and acknowledges JetStream messages only after the ledger commits. Store or broker outages return `store_unavailable` / `messaging_unavailable` (HTTP 503 / gRPC `Unavailable`) without acking success.

## Component Map

| Layer | Packages | Responsibility |
| --- | --- | --- |
| Entry & Transport | `internal/httpapi`, `internal/rpc` | HTTP (`:8096`, 1 MiB body limit) and gRPC (`Work.Submit` unary, `Work.Stream` bidi) on `127.0.0.1`. |
| Auth & Safety | `internal/identity`, `internal/redact`, `internal/gates` | In-memory Ed25519 JWT validation, bearer/DSN log redaction, fail-closed remote URL gates. |
| Execution Core | `internal/ledger`, `internal/pool`, `internal/work`, `internal/reason` | Idempotency tracking, bounded goroutine pool, SHA-256 workload, canonical reason codes. |
| Embedded Data Plane | `internal/cache`, `internal/stream`, `internal/store` | `miniredis` cache, embedded NATS JetStream (`SYN_STREAM_JOBS` / `SYN-DURABLE-POOL`), embedded PostgreSQL (`pgx`). |
| Harness & Faults | `cmd/lab`, `internal/bench`, `internal/fault`, `internal/profile` | `bench`/`demo`/`check`/`serve` runner, fault injection (drop/dup/delay/slow/restart), `pprof` CPU/heap/alloc/goroutine capture. |

## Related Documents

- [Request flow & reason codes](diagrams/request-flow.svg)
- [Localhost topology](diagrams/topology.svg)
- [Benchmark report](benchmark-report.md)
- [Threat model](threat-model.md)
- [Limitations & production delta](limitations.md)
