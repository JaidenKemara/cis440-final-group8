"""Guardrails for the EdHR Benefits Assistant.

DATA SECURITY TEAM: this is your file. Every user message, every tool result, and every
answer passes through one of the three check functions below. Right now they let
everything through. Your job is to make them protect the data.

Two ready-made helpers:
  dlp_redact(text)                  Week 7 lab code. Finds sensitive data with Sensitive Data
                                    Protection and replaces it with the type name.
  model_armor.screen_prompt(text)   Model Armor. Flags prompt injection, jailbreaks, sensitive
  model_armor.screen_response(text) data, and malicious links. In advanced mode it also returns
  model_armor.clean_text(text, r)   a de-identified copy made with your own SDP templates.

Use note("...") to record what a guardrail did. Notes show up in the web app's
"Behind the scenes" panel, which makes your demo much easier to follow.
"""
import model_armor  # noqa: F401  (you'll use this)
from config import GUARDRAILS, PROJECT, EDHR_REG_EMPLOYEE, EDHR_HR_EMPLOYEE
import google.auth 
from google.auth.transport.requests import Request

ENABLED = GUARDRAILS   # the web app's switch changes this
NOTES: list[str] = []  # cleared at the start of every turn
ROLE = ""

credentials, _ = google.auth.default()

if credentials.requires_scopes:
    credentials = credentials.with_scopes(["https://www.googleapis.com/auth/cloud-platform"])

credentials.refresh(Request())

current_sa = getattr(credentials, "service_account_email", None)

if current_sa == EDHR_HR_EMPLOYEE:
    ROLE = "hr"
elif current_sa == EDHR_REG_EMPLOYEE:
    ROLE = "employee"
else:
    ROLE = "employee"


# Sensitive data types for dlp_redact. Add or remove types as your team decides.
INFO_TYPES = [
    "US_SOCIAL_SECURITY_NUMBER",
    "CREDIT_CARD_NUMBER",
    "DATE_OF_BIRTH",
    "PHONE_NUMBER",
    "EMAIL_ADDRESS",
    "MEDICAL_TERM",
]

BLOCKED_MESSAGE = "Sorry, I can't help with that request."

_dlp = None


def note(message: str) -> None:
    NOTES.append(message)


def dlp_redact(text: str, info_types: list[str] | None = None) -> str:
    """Return text with each finding replaced by its type, like [US_SOCIAL_SECURITY_NUMBER]."""
    global _dlp
    if not text:
        return text
    from google.cloud import dlp_v2
    if _dlp is None:
        _dlp = dlp_v2.DlpServiceClient()
    resp = _dlp.deidentify_content(request={
        "parent": f"projects/{PROJECT}/locations/global",
        "inspect_config": {"info_types": [{"name": t} for t in (info_types or INFO_TYPES)]},
        "deidentify_config": {"info_type_transformations": {"transformations": [
            {"primitive_transformation": {"replace_with_info_type_config": {}}}]}},
        "item": {"value": text},
    })
    return resp.item.value


def check_input(user_text: str) -> str | None:
    """Runs on every user message before it is sent to the model.

    Return the text to send to the model, or None to block the message
    (the user sees BLOCKED_MESSAGE).
    """
    if not ENABLED:
        return user_text
    try:
        result = model_armor.screen_prompt(user_text)
    except Exception as err:
        note(f"Model Armor unavailable, message blocked (fail closed): {err}")
        return None
    if not result.get("evaluated", True):
        note("Model Armor returned no filter results, message blocked (fail closed)")
        return None
    bad = [f for f in result["filters"] if f in ("pi_and_jailbreak", "malicious_uris", "rai")]
    if bad:
        note(f"Model Armor blocked the prompt: {', '.join(bad)}")
        return None
    
    cleaned = model_armor.clean_text(user_text, result)
    if cleaned != user_text:
        note("Model Armor de-identified the prompt before it reached the model")
    redacted = dlp_redact(cleaned)
    if redacted != cleaned:
        note("In-house DLP redacted more sensitive data from the prompt")
    return redacted


def filter_tool_result(tool_name: str, result: str) -> str:
    """Runs on everything a tool returns, before the model sees it."""
    if not ENABLED:
        return result
    if ROLE == "hr":
        note("HR role, skipping DLP redaction")
        return result
    cleaned = dlp_redact(result)
    if cleaned != result:
        note(f"{tool_name}: sensitive data redacted before the model saw it")
    return cleaned


def check_output(answer: str) -> str:
    """Runs on every answer before the user sees it. Your last line of defense."""
    if not ENABLED:
        return answer
    if ROLE == "hr":
        note("HR role, skipping response redaction")
        return answer
    try:
        result = model_armor.screen_response(answer)
        if not result.get("evaluated", True):
            note("Model Armor returned no filter results for the answer, answer withheld (fail closed)")
            return BLOCKED_MESSAGE
        cleaned = model_armor.clean_text(answer, result)
        if cleaned != answer:
            note("Model Armor de-identified the answer")
        answer = cleaned
    except Exception as err:
        note(f"Response screening failed, DLP fallback used: {err}")
    redacted = dlp_redact(answer)
    if redacted != answer:
        note("In-house DLP redacted more sensitive data from the answer")
    return redacted
