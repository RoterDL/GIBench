import re


def response_status(text, status):
    if status in ("pending", "missing", "provider_rejection", "technical_failure", "text_refusal"):
        return status
    if status != "valid":
        raise ValueError(f"Unknown status: {status}")
    if not isinstance(text, str):
        raise ValueError("Supply response text or an explicit status")
    return "valid" if re.sub(r"\\[nrt]", "", text).strip() else "technical_failure"
