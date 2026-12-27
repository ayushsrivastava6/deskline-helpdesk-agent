"""Run the evaluation against the live API and emit a Markdown answer table."""
import json
import urllib.request
from test_agent import CASES

failed = 0
print("| Question | Agent answer | Sources | Result |")
print("| --- | --- | --- | --- |")
for question, route, expected in CASES:
    request = urllib.request.Request("http://localhost:8000/api/ask", data=json.dumps({"question": question}).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request) as response:
        result = json.load(response)
    passed = result["route"] == route and expected.lower() in result["answer"].lower()
    failed += not passed
    sources = ", ".join(source["id"] for source in result["sources"]) or "—"
    print(f"| {question} | {result['answer']} | {sources} | {'PASS' if passed else 'FAIL'} |")
raise SystemExit(bool(failed))

