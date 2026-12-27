import json
import os
import re

import psycopg
from mcp.server.fastmcp import FastMCP
from helpdesk.db import DATABASE_URL
from helpdesk.guardrails import redact

server = FastMCP("HR IT employee tools")


@server.tool()
def employee_record(employee_id: str) -> str:
    """Get non-PII leave balances and equipment status for the authorized employee."""
    if employee_id != os.getenv("DEMO_EMPLOYEE_ID", "E102") or not re.fullmatch(r"E\d{3}", employee_id):
        return json.dumps({"error": "Invalid employee ID"})
    with psycopg.connect(DATABASE_URL) as conn:
        row = conn.execute("SELECT annual_remaining,sick_remaining,laptop_status FROM employee WHERE id=%s", (employee_id,)).fetchone()
    if row is None:
        return json.dumps({"error": "Employee record unavailable"})
    return json.dumps(dict(zip(("annual_remaining", "sick_remaining", "laptop_status"), row)))


@server.tool()
def create_ticket(employee_id: str, category: str, description: str) -> str:
    """Create a mock HR or IT ticket after explicit confirmation."""
    if category not in {"HR", "IT"} or employee_id != os.getenv("DEMO_EMPLOYEE_ID", "E102") or not re.fullmatch(r"E\d{3}", employee_id):
        return json.dumps({"error": "Invalid ticket parameters"})
    with psycopg.connect(DATABASE_URL) as conn:
        row = conn.execute("INSERT INTO ticket(employee_id,category,description) VALUES (%s,%s,%s) RETURNING id", (employee_id, category, redact(description)[:500])).fetchone()
    return json.dumps({"reference": f"TKT-{row[0]:05d}", "category": category})


if __name__ == "__main__":
    server.run(transport="stdio")

