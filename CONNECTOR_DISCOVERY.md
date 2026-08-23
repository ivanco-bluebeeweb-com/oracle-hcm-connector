# Oracle HCM Connector — Connector Discovery

**Discovery date:** 2026-08-23  
**Status:** complete for the first implementation increment. The user explicitly requested Oracle HCM in maximum form with all available provider-side and Imperal efficiency functions; per `CONNECTOR_DISCOVERY_STANDARD.md`, this authorises Tier 1 + Tier 2 + Tier 3 without a second scope question.

## 1. Target service and authoritative sources

This connector targets **Oracle Fusion Cloud Human Capital Management** through its tenant-specific REST API, normally exposed beneath:

```text
https://<customer-host>/hcmRestApi/resources/latest/
```

It does not target Oracle E-Business Suite, Oracle PeopleSoft, Oracle Cloud Infrastructure IAM, Oracle HCM Extracts, or the browser UI. Oracle release, enabled offerings, data roles, REST privileges, Flexfields and the customer pod hostname determine the resources actually available to a caller.

Official sources reviewed on 2026-08-23:

- https://docs.oracle.com/en/cloud/saas/human-resources/25b/farws/api-human-resources.html
- https://docs.oracle.com/en/cloud/saas/human-resources/25b/farws/Authentication.html
- https://docs.oracle.com/en/cloud/saas/human-resources/25b/farws/op-workers-get.html
- https://docs.oracle.com/en/cloud/saas/human-resources/25b/farws/op-workers-post.html
- https://docs.oracle.com/en/cloud/saas/human-resources/25b/farws/op-workers-workersuniqid-get.html
- https://docs.oracle.com/en/cloud/saas/human-resources/25b/farws/op-workers-workersuniqid-patch.html
- https://docs.oracle.com/en/cloud/saas/human-resources/25b/farws/op-workers-workersuniqid-workrelationships-get.html
- https://docs.oracle.com/en/cloud/saas/human-resources/25b/farws/op-workers-workersuniqid-assignments-get.html
- https://docs.oracle.com/en/cloud/saas/human-resources/25b/farws/op-locations-get.html
- https://docs.oracle.com/en/cloud/saas/human-resources/25b/farws/op-departments-get.html
- https://docs.oracle.com/en/cloud/saas/human-resources/25b/farws/op-jobs-get.html

## 2. Critical integration facts

1. **Every customer has a different base URL.** The connector accepts an HTTPS Fusion HCM host/path as a secret-backed connection setting and normalizes it to the HCM REST resource root. It never assumes a universal production hostname.
2. **Authorization is tenant- and role-specific.** Oracle’s REST endpoints enforce the authenticated user’s data roles and REST privileges. A 403 or a missing resource is reported as unavailable to that connection; the connector never attempts privilege escalation.
3. **Authentication is configurable.** Fusion tenants can use HTTP Basic authentication for an integration user and may use OAuth 2.0 bearer tokens. The first implementation supports either explicit Basic credentials or a ready-issued bearer token; no token is returned after storage.
4. **Resources and child resources are effective-dated.** Worker and workforce-structure changes may require `Effective-Of` context and supplied effective dates. The connector exposes this context explicitly rather than silently changing an HR record “as of now”.
5. **HCM payloads are heterogeneous.** Oracle REST collections commonly use `items`, `count`, `hasMore` and `links`; a provider response can also vary by resource/release. A normalizer preserves provider records and pagination metadata rather than hard-coding a brittle model.
6. **Personal and employment data are sensitive.** National IDs, banking, medical/absence information, compensation and demographic fields are not requested by default. Tools expose only fields returned under the caller’s Oracle permissions and do not make employment decisions.
7. **Destructive actions need a platform confirmation.** Delete and irreversible employment lifecycle actions are not invented. Native actions such as terminate, cancel work relationship, or delete depend on exact Oracle resource availability and are intentionally excluded unless the tenant’s reference exposes a verifiable action URI.

## 3. Capability map

| Oracle HCM domain | Direction | API capability | This connector |
|---|---|---|---|
| Connection and identity | Both | authenticate; inspect accessible REST context | connect, verify, list, disconnect |
| Workers | Both | list, query, get, create, patch worker records | included, bounded fields and explicit effective date |
| Work relationships / assignments | Ingress | list worker relationships, assignments and managers | included |
| Workforce structures | Ingress | departments, locations, jobs, grades, positions, business units, legal employers | included through generic safe resource catalogue |
| Employment lists | Ingress | work schedules, persons of interest and other enabled collections | included through generic safe resource catalogue |
| Absence / leave | Ingress | absence resources where exposed and permitted | read-only generic collection access in this release |
| Talent / goals / performance | Ingress | enabled talent resources where exposed | read-only generic collection access in this release |
| Recruiting | Ingress | enabled recruiting resources where exposed | read-only generic collection access in this release |
| Workforce analytics | Ingress | data returned by permitted REST collections | Imperal snapshots, data-quality and approval-risk indicators |

## 4. Tier 1 — key workflows

1. Securely connect to a specific Oracle Fusion HCM REST host and verify it without exposing credentials.
2. List/search workers using Oracle query parameters and cursor-style offsets; fetch a single worker.
3. Create and update a worker only with explicit business fields and an explicit effective date where needed.
4. Read work relationships, assignments and manager data for a worker.
5. Browse high-value workforce structure collections: departments, locations, jobs, grades, positions, business units and legal employers.
6. Run a bounded workforce snapshot and an HR data-completeness review using only caller-visible fields.

## 5. Tier 2 — complete supported REST coverage

| Capability | Status | Implementation policy |
|---|---|---|
| Workers collection/detail/create/patch | included | typed tools plus generic response normalization |
| Worker work relationships and assignments | included | direct nested-resource readers |
| Worker child collections (names, emails, phones, addresses) | included | explicit read tool against an allow-listed child name |
| Departments, locations, jobs, grades, positions | included | allow-listed resource collection/detail readers |
| Business units, legal employers, organizations | included | allow-listed resource collection/detail readers |
| Absence, goals, performance, recruiting resources | included where tenant exposes them | allow-listed read-only resource reader, never a guessed write path |
| Arbitrary REST resource/path execution | not applicable | would allow traversal beyond intended HCM surfaces and makes least-privilege review impossible |
| Payroll, compensation, benefits, security administration write operations | deferred | sensitive/product- and entitlement-dependent; add only after per-resource Oracle action references are verified |
| Termination, deletion, mass lifecycle actions | deferred | no generic destructive wrapper; requires confirmed tenant-specific native action endpoints |
| Bulk import/export and HCM Data Loader | deferred | job/file lifecycle is distinct from normal HCM REST and needs documented asynchronous workflow coverage |

## 6. Tier 3 — Imperal value-add

| Tool | Value | Safety |
|---|---|---|
| `get_workforce_snapshot` | Summarizes visible headcount by department, location, job and status from paged worker data | read-only; reports limitations when records/fields are restricted |
| `find_workforce_data_gaps` | Flags missing values for an explicit allow-list of non-sensitive fields | excludes sensitive fields by default; no automatic changes |
| `audit_oracle_hcm_connection` | Checks connection availability, visible workforce-structure catalogue and paging/permission anomalies | read-only; does not infer compliance |
| `get_manager_span_of_control` | Calculates direct-report counts from caller-visible assignment/manager records | reports only returned records, not an organizational truth claim |
| `get_upcoming_effective_changes` | Surfaces supplied effective-dated worker records in a requested horizon when available in response data | read-only; no personnel action is taken |

## 7. Release decision and validation

The requested scope is **Tier 1 + Tier 2 + Tier 3**, based on the user’s 2026-08-23 instruction to build Oracle HCM “в максимальной форме ... со всеми возможными функциями”. The implementation will expose every safely verified core REST surface and clearly mark entitlement- or resource-dependent capabilities as unavailable instead of fabricating support.

Validation gates: compile all modules; import `main`; run `imperal validate .`; inspect handler/type/price coverage; run static secret-leak and destructive-action checks. Pricing is assigned before any review submission. The application remains unpublished if a validation or provider-surface blocker remains.
