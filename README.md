# FinPilot.AI 2.0 — Privacy-first financial data workspace

A local educational prototype tailored to early-career data engineering. Python, SQLite, Streamlit, Requests. No paid services, no Kafka, no cloud infrastructure.

## Run on macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m streamlit run app.py
```

Generate 300 demo events in the sidebar. Open Pipeline and drain the queue. Explore Overview. To demonstrate failure recovery, generate another batch, enable simulated failure, process one batch, disable failure, replay failed events and drain. In Privacy revoke a member's consent and inspect the aggregate export. The Data sources page accepts synthetic CSV and fetches public exchange rates (not used as transaction inputs). Audit shows operational counts.

## Architecture
CSV / synthetic generator → allowlist and validation → persistent SQLite queue → batch worker → transaction table → SQL analytics and aggregate export. Public exchange rates are a separate read-only reference feed.

## Interview guide
- `connect`: creates five tables and a queue index. Primary keys identify records; foreign keys link members and events.
- `enqueue`: loops over records, checks consent and validates fields. UUID event IDs provide idempotency for repeated imports. SQL placeholders keep input separate from query text. Extra fields never enter the database.
- `process`: selects a limited number of queued records, checks consent again, inserts transactions and updates status in a database transaction. Simulated transient errors retry three times with short exponential delays. Failed records can be replayed. Real SQLite errors roll back the batch and are not automatically retried.
- `consent`: revocation deletes transactions and clears event payloads. It retains opaque identifiers for deduplication; granting consent again does not restore deleted records.
- `aggregate_export`: GROUP BY combines rows by month/category/type; HAVING suppresses groups with fewer than three distinct members. This reduces exposure but does not guarantee anonymity or prevent differencing attacks.
- `runs`: measures elapsed processing time and attempted events per second, not successful throughput. Compare batch sizes using fresh equal-sized demo workloads; do not claim production performance or cloud savings.
- Money is stored as integer cents. Forecast uses a simple mean of the last three available completed months, not ML. Anomaly view flags categories whose maximum exceeds three times the mean.

## Tests
`python -m unittest -v` — duplicate detection, invalid input, retry/replay, revocation, privacy allowlist, batch size and aggregate export.

## Limitations
Single-user local prototype, manually triggered micro-batches, not a real distributed streaming system. No authentication, encryption at rest, secure erasure, multi-worker concurrency, real bank data or formal privacy guarantee. Use synthetic data only. API and browser rendering have not been verified in the build environment. No generative AI model. No production reliability claims.

## Interview questions
1. Why a queue? It separates ingestion from processing and retains pending work.
2. Why batch? Fewer transaction commits can reduce overhead, but larger batches may increase latency.
3. What if the same event arrives twice? Its primary key prevents duplicate storage.
4. What if processing fails? The simulated failure path retries and records failed events; real database errors roll back the batch.
5. What is pseudonymization? Replacing direct identity with an opaque token; it is not anonymity.
6. Why SQLite? Easy local setup and transactions; a distributed system would need different concurrency and scaling choices.

## Resume wording (after reviewing and testing yourself)
Built a local privacy-first financial event pipeline using Python and SQL, with persistent queues, configurable batching, simulated retry/replay, consent revocation, aggregate-only exports and operational metrics. Validated core behavior with seven automated tests.
