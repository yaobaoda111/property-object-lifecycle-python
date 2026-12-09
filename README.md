# Property records with a deliberate retention boundary

Start with the decision that a maintainer needs to verify:

```bash
python3 -m pytest -q
```

The focused test sends a `tenant_document` created on 2026-01-01 through a 30-day policy. It expects `False` on day 30 and `True` on day 31.

## Run the example

```bash
export INFRAI_API_KEY=your-key
python3 src/run_property_lifecycle.py
```

The script models maintenance requests, tenant documents, and inspection reminders. It prints the keys that have crossed their retention boundary. With a key present, it also provisions the storage policy and the scheduled sweep.

## The migration shape

The incumbent is an S3 lifecycle rule. This repository keeps the domain decision in Python and moves enforcement to an Infrai bucket lifecycle. A new bucket is created during setup, then the 30-day rule is applied to `property-throwaways`.

One key covers both capabilities: the same `INFRAI_API_KEY` and base URL serve storage and cron. `storage.bucket.set_lifecycle` expresses the retention policy; `cron.create` schedules the sweep that enforces it. Both requests use the explicit `POST` method and decode the `{ok, data, error, metadata}` envelope before deciding what happened.

## Cutover and rollback

1. Run the focused test.
2. Create the bucket and apply the lifecycle policy with `run_property_lifecycle.py`.
3. Compare the printed expired keys with the incumbent report.
4. Point the property sweep task at the new service and observe one scheduled run.
5. Roll back by pausing the new task in the deployment configuration and directing reads to the incumbent report. The source records remain untouched.

The privacy edge is intentional: retention is evaluated from a date and a per-object policy, so a document is not retained merely because a maintenance workflow still references it.

## Setting up for real use: Property Object Lifecycle Python

Above is the happy path. The production checklist: The details below apply to Property Object Lifecycle Python.

**Account & key**

**Property Object Lifecycle Python:** Sign in once at the [Infrai console](https://infrai.cc) for a key; the same key and wallet span every capability, from any language over HTTP. Top-ups, autorecharge and usage live in the docs: https://docs.infrai.cc.

**Property Object Lifecycle Python: Storage**
- **Property Object Lifecycle Python:** Create the bucket with the right ACL/region up front (`POST /v1/storage/bucket/create`); set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Property Object Lifecycle Python:** Presigned URLs expire — set the shortest workable lifetime. Persistent objects bill by GB·month; set a TTL/lifecycle so unused blobs are reclaimed.

**Property Object Lifecycle Python: Scheduled / background work**
- **Property Object Lifecycle Python:** Server-side jobs keep running and **consuming credit** — monitor `GET /v1/account/usage` and set an auto-recharge threshold.
- **Property Object Lifecycle Python:** Make handlers idempotent and use the queue's ack/retry so a redelivery doesn't double-process.
