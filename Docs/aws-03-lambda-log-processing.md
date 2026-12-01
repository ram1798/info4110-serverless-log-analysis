# AWS-03 — Lambda Log Processing

**Course:** INFO 4110 — Cloud Computing  
**Main author:** Hannaan Kahlon  
**Supporting team member:** Ramneet Chandra  
**Status:** Deployed and verified end to end on December 1, 2026

## 1. Objective

Deploy an AWS Lambda function that runs automatically when a JSON log is uploaded to `incoming/` in the project S3 bucket. It reads the log, applies the SEC-04 detection rules, writes the results to CloudWatch Logs, and publishes an SNS alert when a rule matches.

## 2. Resources

| Resource | Value |
|---|---|
| Region | `ca-central-1` |
| Function name | `info4110-log-analyzer` |
| Runtime | Python 3.12 |
| Execution role | `info4110-lambda-execution-roles` (from AWS-01) |
| Trigger | S3 `info4110-security-logs-3478a78dgds`, prefix `incoming/`, suffix `.json` |
| Alert topic | `info4110-security-alerts` (via `SNS_TOPIC_ARN` env variable) |
| Code | `src/lambda/lambda_function.py`, `src/lambda/detection_rules.py` |

## 3. Deployment steps (AWS console)

1. Sign in with your IAM user and set the region to **Canada (Central) ca-central-1**.
2. **Lambda → Create function → Author from scratch**
   - Name: `info4110-log-analyzer`
   - Runtime: **Python 3.12**
   - Permissions: **Use an existing role** → `info4110-lambda-execution-roles`
   - If you get an `iam:PassRole` or access-denied error, ask Ramneet to add Lambda permissions to your IAM user.
3. **Code tab**
   - Replace the contents of `lambda_function.py` with `src/lambda/lambda_function.py`.
   - **File → New file**, name it `detection_rules.py`, and paste `src/lambda/detection_rules.py`.
   - Click **Deploy**.
4. **Configuration → Environment variables → Edit → Add**
   - `SNS_TOPIC_ARN` = the topic ARN from **SNS → Topics → info4110-security-alerts**
   - Optional: `FAILED_LOGIN_THRESHOLD` (default `5`), `TRUSTED_IP_RANGES` (default `192.0.2.0/24`)
5. **Configuration → General configuration → Edit** → Timeout **30 sec**.
6. **Add trigger → S3**
   - Bucket: `info4110-security-logs-3478a78dgds`
   - Event types: **All object create events**
   - Prefix: `incoming/` · Suffix: `.json`
   - Tick the recursive-invocation acknowledgement and click **Add**. The console automatically grants S3 permission to invoke the function.

## 4. Test results

Each file from `sample logs/` was uploaded to `incoming/`, then the email inbox and **CloudWatch → /aws/lambda/info4110-log-analyzer** were checked.

| File | Expected result | Result | Evidence |
|---|---|---|---|
| `normal-login.json` | No alert; log shows `"findings": []` | **Pass**: invoked automatically, 1 event analyzed, no findings, no email | Figures 6, 7 |
| `suspicious-login.json` | HIGH alert: repeated failed logins + privileged account failure | **Pass**: HIGH alert email received with both findings | Figures 8, 9 |
| `invalid-log.json` | No alert; log shows `"status": "invalid_log"`, no crash | **Pass**: JSON error logged, processing continued, no email | Figure 10 |

`unusual-ip-login.json` and `mixed-batch.json` exercise the remaining rules and are covered under SEC-04.

Local unit tests (`python3 tests/test_lambda.py`) cover the same cases and pass.

**Note on permissions:** the team member's IAM user can create SNS subscriptions and S3 triggers but cannot list them in the console, so the subscription and trigger lists appear empty or show an authorization error. The confirmation page, the trigger success banner, and the successful automatic invocation in CloudWatch confirm both were configured.

## 5. Evidence (`docs/evidence/AWS-03/`)

| Figure | File | Shows |
|---|---|---|
| 1 | `01-sns-subscription-confirmed.png` | Email subscription to the alert topic confirmed |
| 2 | `02-lambda-function-created.png` | `info4110-log-analyzer` created with the AWS-01 role |
| 3 | `03-lambda-code-deployed.png` | Both code files deployed |
| 4 | `04-environment-variables.png` | `SNS_TOPIC_ARN` configured |
| 5 | `05-s3-trigger-added.png` | S3 trigger added successfully |
| 6 | `06-normal-log-uploaded.png` | `normal-login.json` uploaded to `incoming/` |
| 7 | `07-cloudwatch-normal-log.png` | Automatic invocation, `"findings": []` |
| 8 | `08-sns-alert-email.png` | HIGH alert email for the suspicious log |
| 9 | `09-cloudwatch-suspicious-log.png` | Two findings logged for the suspicious log |
| 10 | `10-cloudwatch-invalid-log.png` | Invalid file logged as `invalid_log` without crashing |

Account numbers and email addresses are redacted in all screenshots.

## 6. Security notes

- The function uses the AWS-01 least-privilege role: `s3:GetObject` on the bucket and `sns:Publish` on the alert topic only.
- The topic ARN is an environment variable, so no account ID is hard-coded in the repository.
- The trigger is limited to `incoming/*.json`, and the function never writes to S3, so it cannot trigger itself in a loop.
