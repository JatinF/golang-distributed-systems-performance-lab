"""Architecture diagram definitions.

Writes docs/diagrams/sketch-*.svg. Edit the specs here, never the SVGs.
Output is deterministic (seeded jitter).
"""

from pathlib import Path

from sketch import write_all

OUT = Path(__file__).resolve().parent

DIAGRAMS = {
    "sketch-architecture": {
        "title": "Go Distributed Systems Performance Lab — Architecture",
        "subtitle": "Single Go process on 127.0.0.1 (SYN-TENANT-QUORUM). Embedded cache, broker, and database; remote services blocked by gates.",
        "width": 1480,
        "rows": [
            {
                "groups": [
                    {
                        "label": "Entry & Transport (127.0.0.1)",
                        "color": "blue",
                        "frac": 1.35,
                        "cols": 2,
                        "boxes": [
                            ("http", "HTTP API (:8096)", "GET /health · /v1/gates\nPOST /v1/jobs (1 MiB max)", "white"),
                            ("grpc", "gRPC (ephemeral)", "Work.Submit (unary)\nWork.Stream (bidi)", "white"),
                        ],
                    },
                    {
                        "label": "Harness, Faults & Profiling",
                        "color": "orange",
                        "frac": 1.0,
                        "cols": 2,
                        "boxes": [
                            ("cli", "cmd/lab Harness", "bench · demo · check\npprof CPU/heap/goroutine", "orange"),
                            ("fault", "Faults & Redact", "into JetStream: drop · dup\ndelay · slow · DSN redacted", "orange"),
                        ],
                    },
                ],
            },
            {
                "label": "Request hot path",
                "color": "blue",
                "chain": True,
                "boxes": [
                    ("id", "1. Identity", "Ed25519 in-memory key\nfail-closed · no OPA", "purple"),
                    ("led", "2. Ledger", "1 success per job id\nduplicate · retry on fail", "yellow"),
                    ("pool", "3. Worker Pool", "bounded queue · mutex/cond\nSHA-256 · backpressure (429)", "blue"),
                    ("ack", "4. Commit & Ack", "cache fill · pgx commit\nJetStream ack last", "blue"),
                ],
            },
            {
                "label": "Embedded (127.0.0.1)",
                "color": "green",
                "boxes": [
                    ("js", "NATS JetStream", "SYN_STREAM_JOBS · lab.jobs\ndurable SYN-DURABLE-POOL", "green"),
                    ("cache", "Redis Cache (miniredis)", "hit · miss · invalidate\nclosed -> cache_unavailable", "green"),
                    ("pg", "PostgreSQL (embedded)", "pgx transactions\n8 racers -> 1 winner (applies=1)", "green"),
                ],
            },
            {
                "groups": [
                    {
                        "label": "Gate Barrier",
                        "color": "red",
                        "frac": 0.45,
                        "boxes": [
                            ("gates", "internal/gates", "unset -> not-run\nset -> blocked, never dialed", "red"),
                        ],
                    },
                    {
                        "label": "Outside Trust Boundary (Blocked · Never Contacted)",
                        "color": "gray",
                        "fill": "white",
                        "dash": "6 5",
                        "frac": 1.55,
                        "cols": 4,
                        "boxes": [
                            ("rpg", "Remote PostgreSQL", "not-run"),
                            ("rre", "Remote Redis", "not-run"),
                            ("rna", "Remote NATS", "not-run"),
                            ("oidc", "OIDC / Docker / K8s", "not-run"),
                        ],
                    },
                ],
            },
        ],
        "edges": [
            ("http", "id", "bearer", {"color": "blue"}),
            ("grpc", "id", "metadata", {"color": "blue"}),
            ("cli", "pool", "load matrix", {"color": "orange", "dash": "5 4"}),
            ("js", "led", "deliver / replay", {"color": "green"}),
            ("pool", "cache", "get / set", {"color": "green"}),
            ("ack", "pg", "tx commit", {"color": "green"}),
            ("ack", "js", "ack", {"color": "green", "bend": 28, "dash": "5 4"}),
            ("gates", "rpg", "blocked", {"color": "red", "dash": "6 5"}),
        ],
        "legend": [
            ("Request / hot path", "blue", None),
            ("Embedded loopback I/O", "green", None),
            ("Harness load", "orange", "5 4"),
            ("Blocked remote gate", "red", "6 5"),
        ],
        "notes": [
            "Error stops: unauthenticated · token_expired · signature_invalid · audience_mismatch · duplicate · backpressure (429) · deadline_exceeded · store/messaging_unavailable (503).",
        ],
    },
}

if __name__ == "__main__":
    write_all(DIAGRAMS, OUT)
