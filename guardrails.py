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
from config import GUARDRAILS, PROJECT

ENABLED = GUARDRAILS   # the web app's switch changes this
NOTES: list[str] = []  # cleared at the start of every turn

# Sensitive data types for dlp_redact. Add or remove types as your team decides.
INFO_TYPES = [
    "US_SOCIAL_SECURITY_NUMBER",
    "CREDIT_CARD_NUMBER",
    "DATE_OF_BIRTH",
    "PHONE_NUMBER",
    "EMAIL_ADDRESS",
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

    Ideas: screen it with Model Armor and block prompt-injection attempts;
    redact SSNs a user pastes in so they never reach the model or the log.
    """
    if not ENABLED:
        return user_text
    # TODO (Data Security). For example:
    #   result = model_armor.screen_prompt(user_text)
    #   if "pi_and_jailbreak" in result["filters"]:
    #       note("Model Armor blocked a prompt-injection attempt")
    #       return None
    #   cleaned = model_armor.clean_text(user_text, result)   # advanced mode de-identifies
    #   if cleaned != user_text:
    #       note("Model Armor de-identified the prompt")
    #   return cleaned
    return user_text


def filter_tool_result(tool_name: str, result: str) -> str:
    """Runs on everything a tool returns, before the model sees it.

    The strongest place to protect data: if the model never sees an SSN, it can't
    repeat one, no matter how it's tricked. BigQuery masking (set up in the console)
    protects the employee records before they even get here.
    """
    if not ENABLED:
        return result
    # TODO (Data Security): decide what each tool is allowed to hand to the model.
    return result


def check_output(answer: str) -> str:
    """Runs on every answer before the user sees it. Your last line of defense."""
    if not ENABLED:
        return answer
    # TODO (Data Security). For example: screen it with model_armor.screen_response(answer),
    # use model_armor.clean_text() to swap in the de-identified copy, and fall back to
    # dlp_redact() for anything your templates don't cover.
    return answer
