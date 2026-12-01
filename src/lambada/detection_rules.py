"""SEC-04: security detection rules for INFO 4110 log analysis."""

import ipaddress
import os

FAILED_LOGIN_THRESHOLD = int(os.environ.get("FAILED_LOGIN_THRESHOLD", "5"))
PRIVILEGED_USERS = {"admin", "root", "administrator"}
PERMISSION_EVENTS = {"permission_change", "policy_change", "role_change"}
RESTRICTED_RESOURCES = {"/admin", "/etc/shadow", "/finance/payroll", "/backups"}
TRUSTED_IP_RANGES = [
    ipaddress.ip_network(r.strip())
    for r in os.environ.get("TRUSTED_IP_RANGES", "192.0.2.0/24").split(",")
    if r.strip()
]


def _is_trusted_ip(ip):
    try:
        addr = ipaddress.ip_address(ip)
    except ValueError:
        return False
    return any(addr in net for net in TRUSTED_IP_RANGES)


def _finding(rule, severity, event, reason):
    return {
        "rule": rule,
        "severity": severity,
        "username": event.get("username", "unknown"),
        "source_ip": event.get("source_ip", "unknown"),
        "timestamp": event.get("timestamp", "unknown"),
        "reason": reason,
    }


def evaluate_event(event):
    """Return a list of findings for one log event (empty if normal)."""
    findings = []
    event_type = str(event.get("event_type", "")).lower()
    status = str(event.get("status", "")).lower()
    username = str(event.get("username", "")).lower()
    source_ip = event.get("source_ip")

    if event_type == "login":
        attempts = event.get("failed_attempts", 0)
        if isinstance(attempts, int) and attempts >= FAILED_LOGIN_THRESHOLD:
            findings.append(_finding(
                "REPEATED_FAILED_LOGINS", "HIGH", event,
                f"{attempts} failed login attempts (threshold {FAILED_LOGIN_THRESHOLD})"))

        if status == "failed" and username in PRIVILEGED_USERS:
            findings.append(_finding(
                "PRIVILEGED_ACCOUNT_LOGIN_FAILURE", "HIGH", event,
                f"Failed login on privileged account '{username}'"))

        if status == "success" and source_ip and not _is_trusted_ip(source_ip):
            findings.append(_finding(
                "LOGIN_FROM_UNUSUAL_IP", "MEDIUM", event,
                f"Successful login from untrusted IP {source_ip}"))

    if event_type in PERMISSION_EVENTS:
        findings.append(_finding(
            "PERMISSION_CHANGE", "MEDIUM", event,
            f"{event_type} on '{event.get('target', 'unknown')}'"))

    if event_type == "resource_access" and event.get("resource") in RESTRICTED_RESOURCES:
        findings.append(_finding(
            "RESTRICTED_RESOURCE_ACCESS", "HIGH", event,
            f"Access to restricted resource {event.get('resource')}"))

    return findings


def evaluate_events(events):
    findings = []
    for event in events:
        if isinstance(event, dict):
            findings.extend(evaluate_event(event))
    return findings
