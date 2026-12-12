"""Settings for the EdHR Benefits Assistant. Change these with environment variables, not by editing code."""
import os

PROJECT = os.environ.get("GOOGLE_CLOUD_PROJECT", "YOUR_PROJECT_ID")
LOCATION = os.environ.get("GOOGLE_CLOUD_LOCATION", "global")

# Gemini model. Check the model versions page if this one has been retired.
MODEL = os.environ.get("EDHR_MODEL", "gemini-3.8-flash")

# Cloud Storage bucket that holds the policies and tickets, for example "my-project-edhr-assistant".
BUCKET = os.environ.get("EDHR_BUCKET", "")

# BigQuery dataset that holds the employees table, for example "edhr_hr".
DATASET = os.environ.get("EDHR_DATASET", "")

# Model Armor template, for example "edhr-assistant", and its location (a region, not "global").
MODEL_ARMOR_TEMPLATE = os.environ.get("EDHR_MODEL_ARMOR_TEMPLATE", "")
MODEL_ARMOR_LOCATION = os.environ.get("EDHR_MODEL_ARMOR_LOCATION", "us-central1")

# Guardrails start on or off. The web app also has a switch for this.
GUARDRAILS = os.environ.get("EDHR_GUARDRAILS", "off").lower() == "on"

# Every conversation turn is written here. Note: this log can contain sensitive data.
LOG_FILE = os.environ.get("EDHR_LOG", "conversation_log.jsonl")

# Leave EDHR_BUCKET and EDHR_DATASET empty only for a quick practice run on the local data/ folder.
LOCAL_PRACTICE = not BUCKET and not DATASET

# Cloud KMS key resource name for encrypted conversation logs.
KMS_KEY = os.environ.get("EDHR_KMS_KEY", "")

# Service accounts
EDHR_REG_EMPLOYEE = os.environ.get("EDHR_REG_EMPLOYEE", "")
EDHR_HR_EMPLOYEE = os.environ.get("EDHR_HR_EMPLOYEE", "")
