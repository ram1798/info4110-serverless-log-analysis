# SEC-04 — Security Detection Rules

**Course:** INFO 4110 — Cloud Computing  
**Main author:** Hannaan Kahlon  
**Supporting team member:** Sam  
**Status:** All five rules implemented and verified in AWS on December 1, 2026

## 1. Objective

Define the rules the Lambda function uses to decide whether a log event is suspicious. Normal activity must not produce an alert.

## 2. Supported log format

A file can contain a single event, a JSON array of events, or `{"events": [...]}`. Fields used:

| Field | Example |
|---|---|
| `timestamp` | `2026-11-21T18:35:00Z` |
| `event_type` | `login`, `policy_change`, `resource_access` |
| `username` | `admin` |
| `source_ip` | `198.51.100.25` |
| `status` | `success` / `failed` |
| `failed_attempts` | `8` |
| `target` / `resource` | `/finance/payroll` |

## 3. Rules

| Rule | Severity | Triggers when |
|---|---|---|
| `REPEATED_FAILED_LOGINS` | HIGH | Login with `failed_attempts` ≥ 5 (configurable) |
| `PRIVILEGED_ACCOUNT_LOGIN_FAILURE` | HIGH | Failed login on `admin`, `root` or `administrator` |
| `LOGIN_FROM_UNUSUAL_IP` | MEDIUM | Successful login from an IP outside the trusted range (default `192.0.2.0/24`) |
| `PERMISSION_CHANGE` | MEDIUM | `permission_change`, `policy_change` or `role_change` event |
| `RESTRICTED_RESOURCE_ACCESS` | HIGH | `resource_access` to `/admin`, `/etc/shadow`, `/finance/payroll` or `/backups` |

The alert subject uses the highest severity found, e.g. `[HIGH] Security alert: 2 finding(s) in incoming/suspicious-login.json`.

## 4. Error handling

Files that are not valid JSON are logged to CloudWatch as `invalid_log` and skipped. Processing continues and no alert is sent.

## 5. Validation

Each rule was tested locally (`python3 tests/test_lambda.py`) and in AWS by uploading the sample file to `incoming/` and checking the SNS email and CloudWatch log.

| Test | Sample file | Expected | Local | AWS | Evidence |
|---|---|---|---|---|---|
| Normal login from trusted IP | `normal-login.json` | No findings, no email | Pass | **Pass** | AWS-03 Figs 6–7 |
| 8 failed attempts on `admin` | `suspicious-login.json` | `REPEATED_FAILED_LOGINS` + `PRIVILEGED_ACCOUNT_LOGIN_FAILURE`, both HIGH | Pass | **Pass** | AWS-03 Figs 8–9 |
| 2 failed attempts (below threshold) | unit test only | No findings | Pass | n/a | — |
| Successful login from `203.0.113.77` | `unusual-ip-login.json` | `LOGIN_FROM_UNUSUAL_IP`, MEDIUM | Pass | **Pass** | SEC-04 Figs 1–2 |
| Batch of 4 events (2 normal, 2 suspicious) | `mixed-batch.json` | `PERMISSION_CHANGE` (MEDIUM) + `RESTRICTED_RESOURCE_ACCESS` (HIGH); normal events not flagged | Pass | **Pass**: `"events": 4`, exactly 2 findings, email subject HIGH | SEC-04 Figs 3–4 |
| Malformed JSON | `invalid-log.json` | Logged as `invalid_log`, no crash, no email | Pass | **Pass** | AWS-03 Fig 10 |

All five rules fired in AWS, and normal events produced no alerts.

## Evidence (`docs/evidence/SEC-04/`)

| Figure | File | Shows |
|---|---|---|
| 1 | `01-unusual-ip-alert-email.png` | MEDIUM alert for login from an untrusted IP |
| 2 | `02-cloudwatch-unusual-ip.png` | `LOGIN_FROM_UNUSUAL_IP` finding in CloudWatch |
| 3 | `03-mixed-batch-alert-email.png` | HIGH alert listing policy change and restricted resource access |
| 4 | `04-cloudwatch-mixed-batch.png` | 4 events analyzed, only the 2 suspicious events flagged |

## 6. Limitations

- Rules are stateless: each file is analyzed alone, so failed logins spread across several files are not combined.
- The trusted IP range and restricted resources are example values using reserved documentation addresses. A real deployment would set them to the organization's own ranges and paths.
