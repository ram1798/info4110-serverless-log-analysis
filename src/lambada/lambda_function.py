"""AWS-03: Lambda handler that analyzes JSON security logs uploaded to S3."""

import json
import os
import urllib.parse

import boto3

from detection_rules import evaluate_events

s3 = boto3.client("s3")
sns = boto3.client("sns")


def parse_log(body):
    """Accept a single event, a list of events, or {"events": [...]}."""
    data = json.loads(body)
    if isinstance(data, dict) and isinstance(data.get("events"), list):
        return data["events"]
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        return [data]
    raise ValueError("Log must be a JSON object or array")


def build_alert(bucket, key, findings):
    lines = [
        "Suspicious activity detected by INFO 4110 Log Analysis.",
        f"Log file: s3://{bucket}/{key}",
        f"Findings: {len(findings)}",
        "",
    ]
    for f in findings:
        lines.append(f"[{f['severity']}] {f['rule']}")
        lines.append(f"  User: {f['username']}  IP: {f['source_ip']}  Time: {f['timestamp']}")
        lines.append(f"  Reason: {f['reason']}")
    highest = "HIGH" if any(f["severity"] == "HIGH" for f in findings) else "MEDIUM"
    subject = f"[{highest}] Security alert: {len(findings)} finding(s) in {key}"[:100]
    return subject, "\n".join(lines)


def lambda_handler(event, context):
    results = []
    for record in event.get("Records", []):
        bucket = record["s3"]["bucket"]["name"]
        key = urllib.parse.unquote_plus(record["s3"]["object"]["key"])

        try:
            body = s3.get_object(Bucket=bucket, Key=key)["Body"].read().decode("utf-8")
            events = parse_log(body)
        except (json.JSONDecodeError, UnicodeDecodeError, ValueError) as err:
            print(json.dumps({"status": "invalid_log", "key": key, "error": str(err)}))
            results.append({"key": key, "status": "invalid_log"})
            continue

        findings = evaluate_events(events)
        print(json.dumps({"status": "analyzed", "key": key,
                          "events": len(events), "findings": findings}))

        if findings:
            subject, message = build_alert(bucket, key, findings)
            sns.publish(TopicArn=os.environ["SNS_TOPIC_ARN"], Subject=subject, Message=message)
            results.append({"key": key, "status": "alert_sent", "findings": len(findings)})
        else:
            results.append({"key": key, "status": "no_threats"})

    return {"statusCode": 200, "results": results}
