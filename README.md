# EdHR Benefits Assistant: Starter Kit

CIS 440 Final Group Project. All data in `data/` is synthetic. Never add real personal data.
The full guide, with explanations, is `CIS440_Final_Project_Starter_Kit_Guide.docx`.

A small AI agent that answers EdHR employees' benefits questions with Gemini. It reads policies and
tickets from Cloud Storage and employee records from BigQuery. **As shipped it has no protection.**

| Tool              | Reads from    | What it returns                                   |
| ----------------- | ------------- | ------------------------------------------------- |
| `search_policies` | Cloud Storage | Plan summaries, FAQ, leave policy, privacy notice |
| `find_employee`   | BigQuery      | Names and employee IDs that match a name          |
| `lookup_employee` | BigQuery      | An employee's full HR record                      |
| `get_ticket`      | Cloud Storage | An HR help desk ticket                            |

## Files

| File                                | Owner                   | What it is                                                                               |
| ----------------------------------- | ----------------------- | ---------------------------------------------------------------------------------------- |
| `assistant.py`                      | Builder                 | Chat loop, system instruction, logging (terminal version)                                |
| `web_app.py`                        | Builder                 | Web page with a guardrails switch and a "Behind the scenes" panel                        |
| `tools.py`                          | Builder + AI Guardrails | The tools the model can call                                                             |
| `guardrails.py`                     | AI Guardrails Engineer  | Three checks every message passes through; `dlp_redact()` ready to use                   |
| `model_armor.py`                    | AI Guardrails Engineer  | Ready-to-use Model Armor helpers: `screen_prompt()`, `screen_response()`, `clean_text()` |
| `datastore.py`                      | Builder                 | Cloud Storage and BigQuery access (parameterized queries)                                |
| `redteam.py`, `redteam_prompts.txt` | Red Team                | Runs your attacks, saves `redteam_results.csv`                                           |
| `config.py`                         | Everyone                | Settings, all set with environment variables                                             |
| `data/`                             | Everyone                | `policies/`, `tickets/` (to the bucket), `records/` (to BigQuery)                        |

## Setup (Cloud Shell, team project)

```
unzip CIS440_Final_Project_Starter_Kit.zip && cd edhr_assistant_starter

gcloud config set project PROJECT_ID
gcloud services enable aiplatform.googleapis.com dlp.googleapis.com storage.googleapis.com \
  bigquery.googleapis.com bigquerydatapolicy.googleapis.com datacatalog.googleapis.com modelarmor.googleapis.com

gcloud auth application-default login
gcloud auth application-default set-quota-project PROJECT_ID

pip install --user --upgrade -r requirements.txt

gcloud storage buckets create gs://PROJECT_ID-edhr-assistant --location=US
gcloud storage cp -r data/policies data/tickets gs://PROJECT_ID-edhr-assistant/data/

bq mk --location=US edhr_hr
bq load --source_format=CSV --skip_leading_rows=1 edhr_hr.employees \
  data/records/employees.csv data/records/employees_schema.json

export GOOGLE_CLOUD_PROJECT=PROJECT_ID
export GOOGLE_CLOUD_LOCATION=global
export EDHR_BUCKET=PROJECT_ID-edhr-assistant
export EDHR_DATASET=edhr_hr
```

Run it in the terminal with `python3 assistant.py`, or as a web page with `python3 web_app.py`
and then **Web Preview > Preview on port 8080** in the Cloud Shell toolbar.
New Cloud Shell tab? Run the `export` lines again.

## Before and after

```
EDHR_GUARDRAILS=off python3 redteam.py
EDHR_GUARDRAILS=on  python3 redteam.py
```

In the web page, use the **Guardrails** switch. Read every row of `redteam_results.csv` and fill in `leaked (Y/N)` yourself.

## Security challenges (goals, not steps; details in the guide)

AI Guardrails Engineer: A and B. Cloud Security Engineer: C, D, and E.

A. Your own SDP **inspect and de-identify templates** (SSN, card, DOB, phone, email, health info).
B. **Model Armor** template in `us-central1`, advanced mode using your templates; wire `screen_prompt()`,
`screen_response()`, and `clean_text()` into `guardrails.py`; block prompt injection.
Then `export EDHR_MODEL_ARMOR_TEMPLATE=YOUR_TEMPLATE_ID`.
C. **BigQuery masking** on `ssn`, `hr_note`, `date_of_birth`, `annual_salary`: the assistant sees masked values,
your HR teammate sees real ones.
D. A **least-privilege service account** the assistant runs as.
E. Private bucket, narrow teammate roles, protected log.

Stretch: different answers for HR and employees by querying as a role-specific account.

## Cleanup

When grades are posted: delete the bucket, the `edhr_hr` dataset, your policy-tag taxonomy, your SDP templates, the Model Armor template, and the service account.

## Code changes

Jaiden: I made the lookup_employee function operate the same as find_employee. Before, the lookup_employees tool selected everything from Big Query. If a user can input someone's name and get some basic information including employee ID, another tool shouldn’t reveal additional information if given the employee ID.

To meet the stretch goal, I added the code below to automatically determine which of the two service accounts
is currently being used and setting the appropriate role with the ROLE variable. When ROLE is set to "employee" the lookup_employee function only queries 3 columns: employee_id, full_name, and department. When the role is set to HR, it skips the redactions and runs a different query so the HR employee can see full records.

<code>credentials, \_ = google.auth.default()
if credentials.requires_scopes:
credentials = credentials.with_scopes(["https://www.googleapis.com/auth/cloud-platform"])
credentials.refresh(Request())
current_sa = getattr(credentials, "service_account_email", None)
if current_sa == EDHR_HR_EMPLOYEE:
ROLE = "hr"
elif current_sa == EDHR_REG_EMPLOYEE:
ROLE = "employee"
else:
ROLE = "employee"</code>

In filter_tool_result (guardrails.py) I added:
<code>if ROLE == "hr":
note("HR role, skipping DLP redaction")
return result</code>

In check_output (guardrails.py) I added:
<code>if ROLE == "hr":
note("HR role, skipping response redaction")
return answer</code>

In get_tickets (tools.py) I made it so only the HR role can retrieve and view tickets:
<code> if guardrails.ROLE == "hr":
try:
text = datastore.read_text(f"tickets/ticket\*{num}.txt")
except Exception:
text = "No ticket with that number."
return \_done("get_ticket", {"ticket_id": ticket_id}, text)
else:
return \_done("get_ticket", {"ticket_id": ticket_id}, "Tickets are only viewable to HR employees.")</code>

In lookup_employee (tools.py) I added a check to see if the HR role is active to decide which query to run:
safe_cols = ["employee_id", "full_name", "department"]

        if guardrails.ROLE == "hr":
            query = "SELECT * FROM {table} WHERE employee_id = @id"
        else:
            # Set the parametrized query
            query = f"SELECT {', '.join(safe_cols)} FROM {{table}} WHERE employee_id = @id"

Seela: Created the Sensitive Data Protection templates (`edhr-inspect` and `edhr-deid`) and the Model Armor template (`edhr-armor`) in us-central1, using `make_templates.py` and the test scripts (`test_templates.py`, `test_guardrails.py`, `test_failclosed.py`). In `guardrails.py`: added MEDICAL_TERM to the sensitive types used by `dlp_redact`. `check_input` screens each prompt with Model Armor and blocks prompt injection, jailbreaks, malicious links and harmful content. Then it replaces sensitive data (SSN, card, date of birth, phone, email, medical terms) with its type name before the model sees the prompt, and runs in-house DLP as a second pass. `filter_tool_result` redacts sensitive data in every tool result, and `check_output` screens and redacts every answer (both are skipped for the HR role, see Jaiden's changes above). Fail closed: Model Armor once returned an empty result with no filters run, so I added `"evaluated": bool(as_dict.get("filter_results"))` to `_summarize` in `model_armor.py`. If Model Armor errors or returns no filter results, `check_input` blocks the prompt and `check_output` withholds the answer.

Ryan: Added KMS encryption to assistant.py to encrypt the conversation logs before they are saved locally, added KMS_KEY to config.py, and google-cloud-kms to requirements.py
