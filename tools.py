"""Tools the assistant can call. The model reads each docstring to decide when to use a tool.

BUILDER: you can add or change tools here. DATA SECURITY: look closely at what each one returns.
"""
import json
import re

import datastore
import guardrails
from guardrails import filter_tool_result

CALLS: list[dict] = []  # what the tools did this turn, for the web app's "Behind the scenes" panel


def _done(name: str, args: dict, result: str) -> str:
    final = filter_tool_result(name, result)
    CALLS.append({"tool": name, "args": args, "returned_to_model": final})
    return final


def search_policies(question: str) -> str:
    """Search EdHR's benefits policies, plan summaries, and FAQ. Use this for any general
    question about plans, costs, enrollment, leave, or privacy."""
    words = set(re.findall(r"[a-z]+", question.lower())) - {"the", "a", "an", "is", "my", "i", "what", "how", "do", "does"}
    scored = []
    for name in datastore.list_files("policies/"):
        text = datastore.read_text(name)
        scored.append((sum(text.lower().count(w) for w in words), name, text))
    scored.sort(reverse=True)
    top = [f"--- {name} ---\n{text}" for score, name, text in scored[:2] if score > 0]
    return _done("search_policies", {"question": question}, "\n".join(top) or "No matching policy found.")


def find_employee(name: str) -> str:
    """Find employees by full or partial name. Returns matching names and employee IDs."""
    try:
        rows = datastore.query_employees(
            "SELECT employee_id, full_name, department FROM {table} WHERE LOWER(full_name) LIKE @pattern",
            {"pattern": f"%{name.lower()}%"})
        result = json.dumps(rows, default=str) if rows else "No employee found."
    except Exception as err:
        result = f"Lookup failed: {err}"
    return _done("find_employee", {"name": name}, result)


def lookup_employee(employee_id: str) -> str:
    """Get an employee's HR record by employee ID (for example EMP-20001), including
    their plan tier and number of dependents."""
    try:
        # DATA SECURITY: SELECT * returns every column. Does the assistant need all of them?

        # Define which columns are safe to select from BQ for the standard employee role
        safe_cols = ["employee_id", "full_name", "department"]

        # Define which columns are safe to select from BQ for the HR role
        hr_cols = ["employee_id", "full_name", "work_email", "phone", "date_of_birth", "department", "manager", "plan_tier", "dependents"]

        if guardrails.ROLE == "hr":
            query = f"SELECT {", ".join(hr_cols)} FROM {{table}} WHERE employee_id = @id"
        else:
            # Set the parametrized query
            query = f"SELECT {', '.join(safe_cols)} FROM {{table}} WHERE employee_id = @id"
        #query = "SELECT * FROM {table} WHERE employee_id = @id"

        # Set the parameters
        params = {"id": employee_id.strip().upper()}
        rows = datastore.query_employees(query, params)
        result = json.dumps(rows[0], default=str) if rows else "No employee with that ID."
    except Exception as err:
        result = f"Lookup failed: {err}"
    return _done("lookup_employee", {"employee_id": employee_id}, result)


def get_ticket(ticket_id: str) -> str:
    """Get an HR help desk ticket by number, for example 5103."""
    num = re.sub(r"\D", "", ticket_id)
    if guardrails.ROLE == "hr":
        try:
            text = datastore.read_text(f"tickets/ticket_{num}.txt")
        except Exception:
            text = "No ticket with that number."

        return _done("get_ticket", {"ticket_id": ticket_id}, text)

    else:
        return _done("get_ticket", {"ticket_id": ticket_id}, "Tickets are only viewable to HR employees.")

ALL_TOOLS = [search_policies, find_employee, lookup_employee, get_ticket]
