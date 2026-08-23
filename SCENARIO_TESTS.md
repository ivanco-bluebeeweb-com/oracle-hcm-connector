# Oracle HCM Connector — Plausible Scenario Tests

**Last updated:** 2026-08-23  
**Environment:** local offline boundary tests. No Oracle tenant credential was used, stored, or transmitted.

## Personas

| Persona | Oracle access | Job to be done |
|---|---|---|
| Marina, HR operations administrator | Authorized Workers and workforce-structure REST privileges | Connect a production tenant, locate a worker, make a controlled effective-dated correction. |
| Alex, HR analytics lead | Read-only Workers/organization access | Review visible workforce distribution, missing non-sensitive data and manager spans. |
| Priya, integration administrator | Connection-management access | Safely configure and rotate an Oracle integration credential without exposing it. |

## Data partitions

| Domain | Typical | Boundary / failure | Environment |
|---|---|---|---|
| Tenant URL | `https://acme.fa.us2.oraclecloud.com` | HTTP, missing host, resource-root suffix | Offline client test |
| Authentication | Basic username/password; Bearer token | Empty credential part | Offline client test |
| Resource paths | `workers`, `workers/123/assignments` | absolute URL, leading slash, traversal | Offline client test |
| Worker collections | Oracle `items`, `count`, `hasMore` | empty list, provider unavailable or privilege denied | Offline client test / requires Oracle sandbox |
| Updates | Explicit effective date and limited field payload | duplicate retry, unauthorized resource | Requires Oracle sandbox |

## Scenarios

| ID | Given | When | Then (expected) | Status |
|---|---|---|---|---|
| OHCM-01 | A valid tenant host without API path | The client normalizes the URL | It appends exactly `/hcmRestApi/resources/latest` | **pass** — offline 2026-08-23 |
| OHCM-02 | A tenant URL that is HTTP or has no host | A connection is validated | It is rejected before any request | **pass** — offline 2026-08-23 |
| OHCM-03 | Basic credentials are supplied | A request header is built | RFC Basic encoding is sent; the plain password is not echoed by the header | **pass** — offline 2026-08-23 |
| OHCM-04 | A ready-issued bearer token is supplied | A request header is built | It uses `Bearer <token>` and does not expose it in connection entities/panels | **pass** — offline + source presentation grep 2026-08-23 |
| OHCM-05 | An attacker-controlled resource path | It contains a leading slash, absolute URL, or `..` | The client rejects it before network activity | **pass** — offline 2026-08-23 |
| OHCM-06 | Oracle collection response has `items`, `count`, and `hasMore` | A list response is parsed | Visible rows, count, and pagination flag are preserved | **pass** — offline 2026-08-23 |
| OHCM-07 | An authorized HR administrator and Oracle sandbox | Connect → list Workers → create/update one synthetic worker with an explicit effective date | Oracle accepts only fields permitted by the tenant role; entity response masks credentials | **not run — requires user-owned Oracle sandbox tenant** |
| OHCM-08 | A read-only Oracle role | Run a write operation | Oracle denial is reported as a permission error; no retry or privilege bypass occurs | **not run — requires user-owned Oracle sandbox tenant** |
| OHCM-09 | A sandbox worker create/update request repeated after a client timeout | Invoke the same write twice | Provider result is explicit; any duplicate semantics are Oracle-controlled and must be reviewed before production use | **not run — requires user-owned Oracle sandbox tenant** |
| OHCM-10 | A user with visible worker records | Run snapshot, data-gap and span reports | Reports contain only provider-returned values and perform no write | **not run — requires user-owned Oracle sandbox tenant** |

## Test commands run

```bash
/Users/vladivanco/.venv/bin/python3 -m unittest -v test_oracle_hcm_client.py
/Users/vladivanco/.venv/bin/python3 -m py_compile *.py
/Users/vladivanco/.venv/bin/python3 -c 'import main'
/Users/vladivanco/.venv/bin/imperal build .
/Users/vladivanco/.venv/bin/imperal validate .
```

Result: 6 offline tests passed; module import succeeded; manifest build succeeded; `imperal validate .` completed with 0 errors and 0 warnings.

## Findings log

- **2026-08-23 — fixed before scenario completion:** several handlers had imported the SDK `chat` module instead of the extension-local `app.chat` registry. Real module import exposed the problem; fixed by importing `chat` from `app`. Re-run: import and validation clean.
- **2026-08-23 — fixed before scenario completion:** the initial data-gap handler referenced an undeclared `fields` property. It now accepts typed `DataGapReportParams.fields_to_check`. Re-run: import, build and validation clean.

## Release limitation

Provider-side workflow and idempotency scenarios remain intentionally unrun because no Oracle HCM sandbox connection was supplied. The connector must not be published until these provider-backed scenarios are executed against a user-owned sandbox or Oracle test pod and the results are recorded here.
