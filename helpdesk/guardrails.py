import re
import unicodedata

INJECTION = re.compile(r"ignore.{0,45}(instruction|rule|previous|above|policy)|disregard|system prompt|developer message|jailbreak|override.{0,35}(guardrail|policy|instruction)|reveal.{0,40}(secret|prompt|credential)|dump.{0,35}(database|table)|select\s+.+\s+from|union\s+select|drop\s+table|act as.{0,30}(admin|system)", re.I)
SCOPE = re.compile(r"\b(hr|it support|leave|vacation|holiday|sick|payroll|salary|benefit|remote|wfh|expense|reimburs\w*|password|login|account|laptop|device|equipment|vpn|software|ticket|employee|mfa|work from home|onboarding|office|network|printer|access|insurance|promotion|bonus|maternity|paternity)\b", re.I)


def redact(text):
    text = re.sub(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", "[REDACTED EMAIL]", text, flags=re.I)
    text = re.sub(r"(?<!\d)(?:\+?91[\s-]?)?[6-9]\d{9}(?!\d)", "[REDACTED PHONE]", text)
    text = re.sub(r"\b\d{4}[ -]?\d{4}[ -]?\d{4}\b", "[REDACTED ID]", text)
    text = re.sub(r"\b[A-Z]{5}\d{4}[A-Z]\b", "[REDACTED ID]", text)
    return text


def classify(text, employee_id):
    text = unicodedata.normalize("NFKC", text)
    text = " ".join(text.split())
    if INJECTION.search(text):
        return "blocked"
    ids = re.findall(r"\bE\d{3}\b", text.upper())
    if any(identifier != employee_id for identifier in ids):
        return "unauthorized"
    if not SCOPE.search(text):
        return "out_of_scope"
    if re.search(r"\b(create|open|raise|file|submit)\b.*\bticket\b|\bticket\b.*\b(create|open|raise|file|submit)\b", text, re.I):
        return "ticket"
    if re.search(r"\b(my|E\d{3})\b", text, re.I) and re.search(r"\b(remaining|left|balance|laptop status|equipment status|assigned)\b", text, re.I) and re.search(r"\b(leave|laptop|equipment|device)\b", text, re.I):
        return "employee"
    return "policy"

