"""Architecture diagram definitions.

Writes docs/diagrams/sketch-*.svg. Edit the specs here, never the SVGs.
Output is deterministic (seeded jitter).
"""

from pathlib import Path

from sketch import write_all

OUT = Path(__file__).resolve().parent

DIAGRAMS = {
    "sketch-architecture": {
        "title": "Go performance lab: one process, everything on 127.0.0.1",
        "subtitle": "SYN-TENANT-QUORUM. Cache, broker and database are embedded. Remote "
        "PostgreSQL, Redis, NATS and OIDC are not contacted.",
        "rows": [
            {
                "label": "Request path",
                "color": "blue",
                "chain": True,
                "boxes": [
                    ("call", "Caller", "gRPC Submit / Stream\nHTTP POST /v1/jobs", "white"),
                    ("id", "Identity", "Ed25519 lab bearer token", "purple"),
                    ("led", "Ledger", "remembers a success once", "yellow"),
                    ("pool", "Worker pool", "bounded queue · SHA-256\nbackpressure", "blue"),
                ],
            },
            {
                "label": "Embedded dependencies",
                "color": "green",
                "boxes": [
                    ("js", "NATS JetStream", "SYN_STREAM_JOBS\nack after ledger commit",
                     "green"),
                    ("cache", "Redis-protocol cache", "miniredis\ncache_unavailable",
                     "green"),
                    ("pg", "PostgreSQL", "pgx transactions\n8 racers, 1 winner", "green"),
                ],
            },
            {
                "label": "Remote services (blocked, never dialed)",
                "color": "gray",
                "fill": "white",
                "dash": "6 5",
                "boxes": [
                    ("rpg", "Remote PostgreSQL", None),
                    ("rre", "Remote Redis", None),
                    ("rna", "Remote NATS", None),
                    ("oidc", "OIDC issuer", None),
                ],
            },
        ],
        "edges": [
            ("js", "led", "messages"),
            ("pool", "cache", None),
            ("pool", "pg", None),
        ],
        "notes": ["Gates: an unset remote URL stays not-run; a set URL is blocked and not "
                  "printed."],
    },
}

if __name__ == "__main__":
    write_all(DIAGRAMS, OUT)
