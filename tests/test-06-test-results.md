# TEST-06: System Testing and Validation Results

**Project:** INFO 4110 Automated Serverless Log Analysis \& Security Alerting
**Tester:** Harmanjit Shinh (Testing \& Documentation Lead)
**Supporting member:** Hannaan Kahlon (alert email screenshots)
**Test date:** December 3, 2026
**Region:** Canada (Central) ca-central-1
**Bucket / prefix:** `info4110-security-logs-3478a78dgds` / `incoming/`
**Lambda function:** `info4110-log-analyzer` (Python 3.12)

## Summary

|Total tests|Passed|Failed|
|-|-|-|
|18|18|0|

All test files contain fake data only. Alert emails were received by the administrator inbox and screenshots were provided by Hannaan.

## Results

|ID|Test|File uploaded|Expected|Actual|Result|Evidence|
|-|-|-|-|-|-|-|
|T1|Upload and storage|`normal\_activity.json`|File stored in `incoming/`|File stored in `incoming/`|Pass|T3\_upload.png|
|T2|Automatic trigger|`normal\_activity.json`|Lambda runs with no manual start|Lambda ran automatically after upload; new CloudWatch entry|Pass|T3\_cloudwatch.png|
|T3|Normal activity gives no alert|`normal\_activity.json`|No findings, no email|`findings: \[]`, no email|Pass|T3\_upload.png, T3\_cloudwatch.png|
|T4|Repeated failed logins (5 attempts)|`failed\_logins\_5.json`|`REPEATED\_FAILED\_LOGINS` (HIGH), email|1 finding, email received|Pass|T4\_upload.png, T4\_cloudwatch.png, T4\_email.png|
|T5|Below threshold (4 attempts)|`failed\_logins\_4.json`|No findings, no email|`findings: \[]`, no email|Pass|T5\_upload.png, T5\_cloudwatch.png|
|T6|Failed login on privileged account|`privileged\_failed\_login.json`|`PRIVILEGED\_ACCOUNT\_LOGIN\_FAILURE` (HIGH), email|1 finding, email received|Pass|T6\_upload.png, T6\_cloudwatch.png, T6\_email.png|
|T7|Login from untrusted IP|`unusual\_ip\_login.json`|`LOGIN\_FROM\_UNUSUAL\_IP` (MEDIUM), email|1 finding, email received|Pass|T7\_upload.png, T7\_cloudwatch.png, T7\_email.png|
|T8|Permission, policy and role changes|`permission\_changes.json`|3 x `PERMISSION\_CHANGE` (MEDIUM), email|3 events, 3 findings, email received|Pass|T8\_upload.png, T8\_cloudwatch.png, T8\_email.png|
|T9|Restricted resource access|`restricted\_access.json`|`RESTRICTED\_RESOURCE\_ACCESS` (HIGH), email|1 finding, email received|Pass|T9\_upload.png, T9\_cloudwatch.png, T9\_email.png|
|T10|Mixed normal and suspicious events|`mixed\_events.json`|4 events, 1 finding, email|Only the suspicious event flagged, email received|Pass|T10-T15\_upload.png, T10\_cloudwatch.png, T10\_email.png|
|T11|Empty file|`empty.json`|`invalid\_log`, no crash, no email|Logged `invalid\_log` (Expecting value: line 1 column 1), no email|Pass|T10-T15\_upload.png, T11\_cloudwatch.png|
|T12|Malformed JSON|`malformed.json`|`invalid\_log`, no crash, no email|Logged `invalid\_log` (Expecting ',' delimiter: line 1 column 102), no email|Pass|T10-T15\_upload.png, T12\_cloudwatch.png|
|T13|Valid JSON, not a log structure|`not\_a\_log.json`|`invalid\_log`, no crash, no email|Logged `invalid\_log` (Log must be a JSON object or array), no email|Pass|T10-T15\_upload.png, T13\_cloudwatch.png|
|T14|Wrong file type|`wrong\_type.txt`|Lambda not invoked (trigger accepts `.json` only)|No log entry found; Lambda not invoked|Pass|T10-T15\_upload.png, T14\_evidence.png|
|T15|Failed-attempt count written as text|`string\_attempts.json`|No finding (per current code)|`findings: \[]`, no email|Pass (defect noted)|T15\_upload.png, T15\_cloudwatch.png|
|T16|Monitoring records|all files above|One structured log entry per run|CloudWatch shows status, key, events, findings per run|Pass|T4\_cloudwatch.png, T10\_cloudwatch.png|
|T17|Access control|object URL, no credentials|Access denied|`AccessDenied` returned|Pass|T17\_denied.png|
|T18|End to end: upload, detect, alert|`failed\_logins\_5.json`|Alert email after upload|Alert email received|Pass|T4\_upload.png, T4\_cloudwatch.png, T4\_email.png|

## Charter success criteria covered

|Success criterion|Tests|
|-|-|
|Logs can be uploaded and remain available|T1, T17|
|Upload triggers Lambda automatically|T2|
|Suspicious events identified by the rules|T4 to T10|
|Normal activity produces no alert|T3, T5, T10|
|SNS delivers alerts for suspicious activity|T4, T6 to T10, T18|
|Results and monitoring records show success and errors|T11 to T14, T16|
|Complete upload-to-alert process works|T18|

## Defects and observations

|Item|Severity|Detail|Status|
|-|-|-|-|
|||||
|First `permission\_changes.json` upload went to the bucket root (T8)|Info|File was not in `incoming/`, so Lambda did not run. Re-uploaded to `incoming/` and it passed. Confirms the trigger only watches `incoming/`.|Resolved; stray root copy to be deleted after grading|
|||||

No retests were required.

