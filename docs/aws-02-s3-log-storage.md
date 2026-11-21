# AWS-02 — Amazon S3 Log Storage and Ingestion

**Course:** INFO 4110 — Cloud Computing  
**Project:** Serverless Log Analysis and Security Alerting  
**Main author:** Ramneet Chandra  
**Supporting team member:** Sam  
**Documentation date:** November 21, 2026  
**Status:** S3 storage and manual log ingestion verified; documentation and integration handoff pending

## 1. Objective

Configure and verify Amazon S3 storage for synthetic security logs, establishing the input layer for the project's serverless log analysis workflow. This phase covers the existing bucket, an `incoming/` object prefix, sample JSON logs, manual upload and retrieval, and review of the Lambda execution role's relevant permissions.

Automatic S3-to-Lambda invocation and detection/alert delivery are **not** demonstrated by the storage tests in this phase; they require subsequent integration testing.

## 2. AWS resources

| Resource | Configuration / observation |
| --- | --- |
| AWS service | Amazon Simple Storage Service (Amazon S3) |
| Bucket | `info4110-security-logs-3478a78dgds` |
| Region | Canada (Central), `ca-central-1` |
| Bucket type | General purpose |
| Object prefix | `incoming/` |
| Sample objects | `incoming/normal-login.json` and `incoming/suspicious-login.json` |
| IAM policy reviewed | `INFO4110-Lambda-S3-SNS-Policy` |
| Public-access blocking | Audited; exact settings to be inserted from console evidence |
| Object Ownership | Audited; exact setting to be inserted from console evidence |
| Default encryption | Audited; encryption method to be inserted from console evidence |

The bucket already existed at the beginning of AWS-02, so an additional bucket was not created.

## 3. Implementation

### 3.1 Verify the existing bucket

1. Opened the Amazon S3 console.
2. Located the project bucket, `info4110-security-logs-3478a78dgds`.
3. Confirmed that it is located in `ca-central-1`.
4. Completed an audit of the bucket settings. The exact public-access, ownership and encryption values still need to be transcribed into the table above from the audit evidence.

**Evidence:** Figure 1 (bucket listing), Figure 5 (security configuration).

### 3.2 Create the log input prefix

Created the `incoming/` prefix inside the project bucket. This provides a defined location for JSON security-log objects and can be used to filter future S3 event notifications.

**Evidence:** Figure 2 (prefix visible in S3).

### 3.3 Prepare sample authentication logs

Prepared two synthetic JSON files for manual ingestion and later testing of the detection logic. The source IP addresses below belong to ranges reserved for documentation and examples.

**Normal log — `normal-login.json`:**

```json
{
  "timestamp": "2026-11-21T18:30:00Z",
  "event_type": "login",
  "username": "test_user",
  "source_ip": "192.0.2.10",
  "status": "success",
  "failed_attempts": 0,
  "message": "User successfully authenticated"
}
```

**Suspicious test log — `suspicious-login.json`:**

```json
{
  "timestamp": "2026-11-21T18:35:00Z",
  "event_type": "login",
  "username": "admin",
  "source_ip": "198.51.100.25",
  "status": "failed",
  "failed_attempts": 8,
  "message": "Multiple failed authentication attempts detected"
}
```

The suspicious sample is designed to exercise a future repeated-failed-login detection rule. No automated detection result is claimed at this stage.

### 3.4 Upload and retrieve test objects

1. Uploaded both JSON files to the `incoming/` prefix using the S3 console.
2. Confirmed that both objects appeared in the prefix.
3. Retrieved the uploaded files successfully and verified their contents.

This establishes that the current console identity can upload and retrieve sample objects. It does **not** by itself establish runtime access by the Lambda execution role.

**Evidence:** Figure 3 (both objects in S3), Figure 6 (retrieval evidence).

### 3.5 Review Lambda execution permissions

Reviewed customer-managed IAM policy `INFO4110-Lambda-S3-SNS-Policy` and its relevant permissions:

| Action | Scope / intent |
| --- | --- |
| `s3:GetObject` | Read objects from `arn:aws:s3:::info4110-security-logs-3478a78dgds/*` |
| `sns:Publish` | Publish to the designated INFO 4110 SNS alert topic |

The `s3:GetObject` permission is sufficient for direct object retrieval when the Lambda function receives a specific object key from an S3 event. `s3:ListBucket` is not required for that access pattern.

No policy edit was necessary during this review. Effective access must still be tested by executing the Lambda function; S3-to-Lambda invocation also requires separate permission for the S3 service to invoke the function.

**Evidence:** Figure 4 (policy JSON; redact unnecessary account identifiers when sharing).

## 4. Verification results

| Test | Result | Evidence / limitation |
| --- | --- | --- |
| Project S3 bucket located | **Pass** | S3 bucket listing |
| Region identified | **Pass** | S3 bucket listing |
| `incoming/` prefix created | **Pass** | S3 Objects tab |
| Normal JSON uploaded | **Pass** | S3 Objects tab |
| Suspicious JSON uploaded | **Pass** | S3 Objects tab |
| Uploaded objects retrieved | **Pass** | Manual console retrieval |
| IAM policy actions and S3 object ARN reviewed | **Pass** | IAM policy JSON |
| Bucket security settings documented with exact values | **Pending evidence transcription** | Use bucket audit screenshots |
| Lambda runtime reads an S3 object | **Not yet tested** | AWS-03 / integration |
| S3 ObjectCreated event invokes Lambda | **Not yet tested** | AWS-03 / integration |
| Lambda detects suspicious events | **Not yet tested** | Detection implementation |
| SNS alert received | **Not yet tested** | Alert integration |

## 5. Security considerations

- The bucket's public-access, ownership and default-encryption settings were audited. Record their exact values from the AWS console before claiming a specific control is enabled.
- The execution role's S3 statement grants object **read** access, not S3 object deletion or modification.
- The policy currently covers objects throughout the project bucket (`/*`). A narrower `incoming/*` scope is possible if the application will only read incoming logs, but is not required to finish the present storage verification.
- Teammates should use separate AWS identities and appropriately scoped permissions. The Lambda execution policy must not be treated as a human-user permission policy.
- Sample data must remain synthetic; do not upload production credentials or sensitive organizational logs.

## 6. Integration handoff

**Planned event-driven flow:**

```text
Synthetic JSON log
       |
       v
S3: incoming/*.json
       |
       v
S3 ObjectCreated notification (to be configured)
       |
       v
AWS Lambda (to be developed/tested)
       |
       v
Log analysis and suspicious-event detection
       |
       v
Amazon SNS alert (when a rule triggers)
```

Before enabling the event notification, coordinate with the Lambda developer and verify:

- The Lambda function exists in an appropriate region and has a valid execution role.
- S3 has resource-based permission to invoke the Lambda function.
- The S3 notification is filtered to prefix `incoming/` and suffix `.json`.
- The function does not write output back to the same triggering prefix, avoiding unintended invocation loops.
- An end-to-end test confirms invocation, object retrieval, parsing, and expected alert behavior.

**Coordination owner and handoff confirmation:** _To be recorded in the GitHub issue._

## 7. Screenshots and evidence

Store the screenshots under `docs/screenshots/aws-02/` and replace these placeholders with the actual repository-relative filenames when available.

| Figure | Evidence | Suggested filename |
| --- | --- | --- |
| 1 | S3 bucket name and region | `s3-bucket.png` |
| 2 | `incoming/` prefix | `s3-incoming-prefix.png` |
| 3 | Both uploaded JSON objects | `s3-uploaded-logs.png` |
| 4 | Customer-managed IAM policy JSON | `iam-policy.png` |
| 5 | Public-access and encryption settings | `s3-security-settings.png` |
| 6 | Successful object retrieval | `s3-retrieval.png` |

<!-- Uncomment each line after uploading the corresponding file. -->
<!-- ![Figure 1: Project S3 bucket](screenshots/aws-02/s3-bucket.png) -->
<!-- ![Figure 2: Incoming prefix](screenshots/aws-02/s3-incoming-prefix.png) -->
<!-- ![Figure 3: Uploaded JSON logs](screenshots/aws-02/s3-uploaded-logs.png) -->
<!-- ![Figure 4: IAM permissions](screenshots/aws-02/iam-policy.png) -->
<!-- ![Figure 5: Bucket security settings](screenshots/aws-02/s3-security-settings.png) -->
<!-- ![Figure 6: Object retrieval](screenshots/aws-02/s3-retrieval.png) -->

## 8. Conclusion

AWS-02 has established and verified the project's S3 storage layer for manual log ingestion. The existing bucket was reused, the `incoming/` prefix was created, and two synthetic JSON login records were uploaded and retrieved. The relevant S3-read and SNS-publish permissions in the Lambda execution policy were reviewed.

The remaining work is to attach the evidence, record exact bucket-security values and confirm the Lambda integration handoff. Automatic log processing and alert delivery are later implementation and integration tests, not completed AWS-02 results.

## 9. GitHub issue closure checklist

- [x] Confirm existing S3 bucket and region
- [x] Create `incoming/` prefix
- [x] Upload normal and suspicious JSON sample logs
- [x] Verify object retrieval
- [x] Review the relevant Lambda execution-role permissions
- [ ] Record exact bucket access and encryption configuration
- [ ] Add screenshots and link them in this document
- [ ] Confirm S3 event notification responsibilities with Lambda developer
- [ ] Commit documentation and update AWS-02 GitHub issue

**Estimated documentation wrap-up:** 15–25 minutes after the required screenshots are available.
