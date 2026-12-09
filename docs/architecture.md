# Architecture

The lab is one process. Callers that need a measurement use the pool, gRPC, the cache, JetStream, or PostgreSQL inside that process. Remote systems are gates, not dials.

![Go performance lab: caller, identity, ledger and worker pool, with embedded JetStream, Redis-protocol cache and PostgreSQL, and the remote services that stay blocked.](diagrams/sketch-architecture.svg)

Node ids avoid the reserved word `graph`. The diagrams in `docs/diagrams/` are the pictures for the README. This Mermaid block is a supplement.

Trust boundary: the process, the loopback listeners, and the temporary data directories. Outside that boundary, remote URLs are not contacted.
