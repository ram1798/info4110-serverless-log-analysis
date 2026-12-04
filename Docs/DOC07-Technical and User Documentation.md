# DOC-07: Technical Documentation

INFO 4110 Automated Serverless Log Analysis \& Security Alerting · December 3, 2026 · Harmanjit Shinh

## 1\. Overview

This system scans security logs automatically: a log file uploaded to Amazon S3 is analyzed by AWS Lambda against fixed detection rules, and Amazon SNS emails an administrator when something looks suspicious. No servers are run or maintained, and normal activity produces no alert.

**The problem.** Applications and user accounts produce security logs (logins, file access, permission changes, failed sign-ins) that usually sit in storage unread. A small IT team cannot review hundreds of repetitive lines by hand, so an attacker can go unnoticed for hours or days.

**The solution.** Upload a JSON log file to a private S3 bucket and everything after that is automatic:

1. S3 triggers a Lambda function when a `.json` file lands in the `incoming/` folder.
2. Lambda reads the file and checks every event against five detection rules.
3. If any rule matches, Lambda publishes one alert to an SNS topic, which emails the administrator.
4. CloudWatch Logs records every run, including files that could not be processed.

**In scope.** Private log storage, event-driven processing, rule-based detection, email alerting, monitoring and error handling, and documented testing (18 tests, all passed).

**Out of scope.** Advanced AI analysis and automated incident response, as stated in the project charter. Email is the alert channel tested here.



## 2\. Architecture

The system chains four AWS services by events: S3 stores the log, Lambda analyzes it, SNS delivers the alert, and CloudWatch records the run.

```mermaid
flowchart LR
    A\["Amazon S3<br/>private log bucket<br/>incoming/ folder"] -->|triggers on upload| B\["AWS Lambda<br/>log analyzer<br/>5 detection rules"]
    B -->|publishes alert| C\["Amazon SNS<br/>alert topic<br/>email subscription"]
    C -->|sends email| D\["Administrator<br/>receives the<br/>security alert email"]
    B -->|records every run, including invalid files| E\["CloudWatch Logs<br/>one entry per run"]
```

An upload to `incoming/` triggers Lambda. Lambda reads the file, applies the detection rules, and publishes one SNS message when a rule matches, and SNS emails the subscribed administrator. Lambda writes a CloudWatch entry for every run, including files it cannot read. No servers are managed.

## 3\. Setup and deployment

The system runs in the AWS region **Canada (Central) ca-central-1**, and all four services must be created in that same region. The deployed resources are:

|Resource|Name / setting|
|-|-|
|S3 bucket|`info4110-security-logs-3478a78dgds`, with an `incoming/` folder for log uploads|
|S3 event notification|All object create events, prefix `incoming/`, suffix `.json`, destination: Lambda function|
|Lambda function|`info4110-log-analyzer`, Python 3.12, 128 MB memory, zip package|
|Lambda code|`lambda\_function.py` (handler) and `detection\_rules.py` (rules)|
|SNS topic|One topic with a confirmed email subscription for the administrator|
|Monitoring|CloudWatch log group `/aws/lambda/info4110-log-analyzer`, created automatically on the first run|

**Lambda environment variables**

|Variable|Purpose|Default|
|-|-|-|
|`SNS\_TOPIC\_ARN`|Topic that receives alerts (required)|none|
|`TRUSTED\_IP\_RANGES`|Comma-separated trusted networks (CIDR)|`192.0.2.0/24`|

The test results in section 6 match these defaults.

**Deployment steps**

1. Create the S3 bucket in ca-central-1 and add an `incoming/` folder. Keep Block all public access turned on.
2. Create the SNS topic, add an email subscription for the administrator, and confirm it from the confirmation email. An unconfirmed subscription delivers nothing.
3. Create an IAM execution role for Lambda with permission to read objects from the bucket, publish to the SNS topic, and write to CloudWatch Logs, and nothing more.
4. Create the Lambda function (Python 3.12) with that role, upload `lambda\_function.py` and `detection\_rules.py`, and set the environment variables above.
5. On the bucket, add an event notification for all object create events with prefix `incoming/` and suffix `.json`, sending to the Lambda function.
6. Upload a sample log to `incoming/` and check that a log stream appears in CloudWatch and that the alert email arrives.

## 4\. Security and IAM

Log files are not publicly readable, and each component has only the access it needs. Opening a log file's URL without credentials returned `AccessDenied` (test T17).

* **Private storage.** The bucket is meant to keep Block all public access turned on. Unauthenticated requests to an object URL are rejected.
* **Least privilege.** The Lambda execution role is limited to reading from the log bucket, publishing to the SNS topic, and writing CloudWatch Logs. This follows the IAM material taught in Week 8 of the course.
* **Separate team logins.** Each team member signs in with an individual IAM user, and permissions differ by user. Some services (for example SNS subscriptions and CloudWatch alarms) were not visible to the tester's user.
* **Test data only.** All sample logs contain invented users, resources, and documentation-range IP addresses. No real log data is used, which addresses the data-exposure risk named in the charter.
* **Restricted trigger.** Only `.json` files in `incoming/` start the function. Files placed elsewhere in the bucket are ignored.



## 5\. Detection rules

Five rules run on every event in an uploaded file, and one alert is sent per file when any rule matches. The rules live in `detection\_rules.py`.

|Rule|Severity|Triggers when|Example event|
|-|-|-|-|
|`REPEATED\_FAILED\_LOGINS`|HIGH|A login event has `failed\_attempts` of 5 or more (an integer)|login by `bob` with `failed\_attempts` 5|
|`PRIVILEGED\_ACCOUNT\_LOGIN\_FAILURE`|HIGH|A login event has status `failed` and the user is `admin`, `root` or `administrator`|failed login by `admin`|
|`LOGIN\_FROM\_UNUSUAL\_IP`|MEDIUM|A login event has status `success` from an IP outside the trusted ranges (or an invalid IP)|successful login from `203.0.113.50`|
|`PERMISSION\_CHANGE`|MEDIUM|Event type is `permission\_change`, `policy\_change` or `role\_change`|`policy\_change` on `s3-bucket-policy`|
|`RESTRICTED\_RESOURCE\_ACCESS`|HIGH|A `resource\_access` event targets `/admin`, `/etc/shadow`, `/finance/payroll` or `/backups`|access to `/etc/shadow`|

The threshold (default 5) and the trusted IP ranges (default `192.0.2.0/24`) are set through Lambda environment variables, so they can be changed without editing code.

**Accepted log format.** A log file is JSON: a single event, an array of events, or an object with an `events` array. Each event can use these fields:

```json
{
  "timestamp": "2026-12-03T10:00:00Z",
  "event\_type": "login",
  "username": "bob",
  "source\_ip": "192.0.2.30",
  "status": "failed",
  "failed\_attempts": 5
}
```

Permission events use `target`, and resource events use `resource`.

**The alert.** The email subject shows the highest severity, the number of findings and the file name, for example `\[HIGH] Security alert: 1 finding(s) in incoming/failed\_logins\_5.json`. The body lists the file location and, for each finding, the severity, rule, user, IP address, time and reason.

**Invalid files.** A file that is empty, is not valid JSON, or is not a JSON object or array is logged as `invalid\_log` with the error message. It does not crash the function and does not send an alert.

## 6\. Testing and results

All 18 tests passed on December 3, 2026, in ca-central-1. Each test uploaded a sample file to `incoming/`, then checked the CloudWatch log entry and, where an alert was expected, the alert email. Files used were fake data only.

|ID|What was tested|File uploaded|Result|
|-|-|-|-|
|T1|Upload and storage|`normal\_activity.json`|Pass: file stored in `incoming/`|
|T2|Automatic trigger|`normal\_activity.json`|Pass: Lambda ran with no manual start|
|T3|Normal activity gives no alert|`normal\_activity.json`|Pass: no findings, no email|
|T4|Repeated failed logins (5 attempts)|`failed\_logins\_5.json`|Pass: `REPEATED\_FAILED\_LOGINS` (HIGH), email received|
|T5|Below threshold (4 attempts)|`failed\_logins\_4.json`|Pass: no findings, no email|
|T6|Failed login on privileged account|`privileged\_failed\_login.json`|Pass: `PRIVILEGED\_ACCOUNT\_LOGIN\_FAILURE` (HIGH), email received|
|T7|Login from untrusted IP|`unusual\_ip\_login.json`|Pass: `LOGIN\_FROM\_UNUSUAL\_IP` (MEDIUM), email received|
|T8|Permission, policy and role changes|`permission\_changes.json`|Pass: 3 `PERMISSION\_CHANGE` findings, email received|
|T9|Restricted resource access|`restricted\_access.json`|Pass: `RESTRICTED\_RESOURCE\_ACCESS` (HIGH), email received|
|T10|Mixed normal and suspicious events|`mixed\_events.json`|Pass: only the suspicious event flagged, email received|
|T11|Empty file|`empty.json`|Pass: logged `invalid\_log`, no crash, no email|
|T12|Malformed JSON|`malformed.json`|Pass: logged `invalid\_log`, no crash, no email|
|T13|Valid JSON, not a log structure|`not\_a\_log.json`|Pass: logged `invalid\_log`, no crash, no email|
|T14|Wrong file type|`wrong\_type.txt`|Pass: Lambda not invoked (trigger accepts `.json` only)|
|T15|Failed-attempt count written as text|`string\_attempts.json`|Pass: behaves as coded, but no alert (see section 9)|
|T16|Monitoring records|all files above|Pass: one structured log entry per run in CloudWatch|
|T17|Access control|object URL, no credentials|Pass: `AccessDenied`|
|T18|End to end: upload, detect, alert|`failed\_logins\_5.json`|Pass: alert email received after upload|

**Charter success criteria covered**

|Success criterion|Tests|
|-|-|
|Logs can be uploaded and remain available|T1, T17|
|Upload triggers Lambda automatically|T2|
|Suspicious events identified by the rules|T4 to T10|
|Normal activity produces no alert|T3, T5, T10|
|SNS delivers alerts for suspicious activity|T4, T6 to T10, T18|
|Results and monitoring records show success and errors|T11 to T14, T16|
|Complete upload-to-alert process works|T18|

**Observations during testing**

* A first upload of `permission\_changes.json` landed in the bucket root instead of `incoming/`. Lambda did not run, which confirmed the trigger only watches `incoming/`. The file was re-uploaded to the correct folder and passed.

## 7\. Monitoring and troubleshooting

Every run writes to CloudWatch Logs, so the first place to look is the log group `/aws/lambda/info4110-log-analyzer`.

**How to check a run**

1. Open CloudWatch, then Logs, then Log management, and click the log group.
2. Open the log stream with the newest last-event time. Lambda sometimes adds new runs to a recent stream, so refresh the page.
3. To find one file, use Search all log streams and filter for `incoming/` or the file name.
4. Read the line that starts with `{"status"`. Times are shown in UTC.

A normal run logs `"status": "analyzed"` with the file key, the number of events and a list of findings (empty when nothing matched). A bad file logs `"status": "invalid\_log"` with the error text.

**Common problems**

|Symptom|Likely cause|Fix|
|-|-|-|
|No log entry after an upload|File is not in `incoming/`, or its name does not end in `.json`, or the S3 trigger is missing|Check the upload destination and the bucket's event notification|
|Log says `analyzed` with findings, but no email|SNS subscription not confirmed, wrong `SNS\_TOPIC\_ARN`, or the role cannot publish to SNS|Confirm the subscription, check the variable, check the role|
|`invalid\_log` entry|Empty file, broken JSON, or not an object or array|Fix the file and upload it again|
|Expected an alert but findings are empty|Value below the threshold, IP inside the trusted range, or `failed\_attempts` written as text|Check the event values and the environment variables|
|Access denied in the AWS console|The IAM user lacks permission for that service|Ask the account owner to grant read access|

Re-uploading a file with the same name triggers Lambda again and sends another alert if it still matches a rule.

## 8\. Cost considerations

The design is pay-per-use: there are no servers to run, and cost grows only with the number of files, runs and alerts. In testing, each Lambda run lasted under 0.6 seconds, with a billed duration under 1 second at 128 MB of memory.

The risks named in the charter are the ones to watch:

* **Repeated executions.** Every `.json` file in `incoming/` starts one run, including re-uploads.
* **Excessive logging.** Each run writes several CloudWatch lines. A retention period on the log group keeps storage from growing.
* **Storage growth.** Test files stay in the bucket until they are deleted.
* **Notification volume.** One alert email is sent per file that matches a rule.

Current prices and free-tier limits are on the AWS pricing pages for Lambda, S3, SNS and CloudWatch.

## 9\. Limitations, defects found and future work

**Limitations**

* **JSON only.** Other formats, such as plain text or CSV, are logged as `invalid\_log`.
* **Trigger scope.** Only `.json` files in `incoming/` are processed. Anything else is ignored without a message.
* **Counts come from the log, not the system.** The failed-login rule reads the `failed\_attempts` field of one event. It does not add up separate failed-login events across a file or over time.
* **One alert per file, no de-duplication.** Re-uploading the same file sends the same alert again, and there is no cooldown.
* **Fixed rules.** The five rules, the privileged users and the restricted resources are written in code. Only the threshold and trusted IP ranges are set through environment variables.
* **Sample data only.** Testing used small, invented log files, not real production logs.

**Future work**

* Read AWS CloudTrail and VPC Flow Logs directly, and query them with Amazon Athena.
* Count events across a file or time window, and add alert de-duplication and cooldowns.
* Add SMS and Teams channels.
* Add automated responses, such as isolating a resource, which the charter placed out of scope.

## 10\. Team contributions

|Task|Main author|Supporting member|
|-|-|-|
|AWS-01: Infrastructure and IAM|Ramneet Chandra|Hannaan Kahlon|
|AWS-02: S3 log storage|Ramneet Chandra|Sam Waraich|
|AWS-03: Lambda log processing|Hannaan Kahlon|Ramneet Chandra|
|AWS-05: SNS security alerts|Sam Waraich|Ramneet Chandra|
|SEC-04: Security detection rules|Hannaan Kahlon|Sam Waraich|
|TEST-06: Testing and validation|Harmanjit Shinh|Hannaan Kahlon|
|DOC-07: Technical documentation|Harmanjit Shinh|Sam Waraich|
|DEMO-08: Final demonstration|Sam Waraich|Harmanjit Shinh|

**Roles.** Ramneet Chandra is project manager, Hannaan Kahlon is cloud developer, Sam Waraich is communications coordinator, and Harmanjit Shinh is testing and documentation lead.

