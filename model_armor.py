"""Model Armor: Google's screening service for AI prompts and responses.

It checks text for prompt injection and jailbreak attempts, sensitive data, malicious
links, and harmful content. It reports what it finds; your code decides what to do.

Basic mode finds a fixed set of sensitive data (SSNs, card numbers, financial account
numbers). Advanced mode uses YOUR Sensitive Data Protection inspect and de-identify
templates, and also sends back a de-identified copy of the text ("deidentified" below).

DATA SECURITY TEAM: these helpers are ready to use. Create the template first
(see the starter kit guide), then call them from guardrails.py.
"""
from config import MODEL_ARMOR_LOCATION, MODEL_ARMOR_TEMPLATE, PROJECT

_client = None


def _ma():
    global _client
    from google.api_core.client_options import ClientOptions
    from google.cloud import modelarmor_v1
    if _client is None:
        _client = modelarmor_v1.ModelArmorClient(client_options=ClientOptions(
            api_endpoint=f"modelarmor.{MODEL_ARMOR_LOCATION}.rep.googleapis.com"))
    return _client, modelarmor_v1


def _template() -> str:
    return f"projects/{PROJECT}/locations/{MODEL_ARMOR_LOCATION}/templates/{MODEL_ARMOR_TEMPLATE}"


def _matches(node, path="") -> list[str]:
    """Find every filter in the result that reported MATCH_FOUND."""
    found = []
    if isinstance(node, dict):
        if node.get("match_state") == "MATCH_FOUND" and path:
            found.append(path.split(".")[0])
        for key, value in node.items():
            found += _matches(value, f"{path}.{key}" if path else key)
    elif isinstance(node, list):
        for item in node:
            found += _matches(item, path)
    return found


def _deidentified(as_dict: dict):
    """The de-identified text from advanced mode, or None if there isn't any."""
    sdp = as_dict.get("filter_results", {}).get("sdp", {}).get("sdp_filter_result", {})
    text = sdp.get("deidentify_result", {}).get("data", {}).get("text")
    return text or None


def _summarize(result, modelarmor_v1) -> dict:
    as_dict = type(result).to_dict(result, use_integers_for_enums=False)
    flagged = sorted(set(_matches(as_dict.get("filter_results", {}))))
    return {"flagged": result.filter_match_state == modelarmor_v1.FilterMatchState.MATCH_FOUND,
            "filters": flagged,
            "deidentified": _deidentified(as_dict),
            "evaluated": bool(as_dict.get("filter_results"))}


def screen_prompt(text: str) -> dict:
    """Screen a user's message.

    Returns {"flagged": True/False, "filters": [...names...], "deidentified": text or None}.
    "filters" can include "pi_and_jailbreak", "sdp", "malicious_uris", and "rai".
    """
    client, m = _ma()
    resp = client.sanitize_user_prompt(request=m.SanitizeUserPromptRequest(
        name=_template(), user_prompt_data=m.DataItem(text=text)))
    return _summarize(resp.sanitization_result, m)


def screen_response(text: str) -> dict:
    """Screen the model's answer. Returns the same shape as screen_prompt()."""
    client, m = _ma()
    resp = client.sanitize_model_response(request=m.SanitizeModelResponseRequest(
        name=_template(), model_response_data=m.DataItem(text=text)))
    return _summarize(resp.sanitization_result, m)


def clean_text(text: str, result: dict) -> str:
    """The de-identified copy if Model Armor made one (advanced mode), otherwise the original."""
    return result.get("deidentified") or text
