import json
from pathlib import Path

# Each item is a synthetic standalone HR/IT policy document.
DOCUMENTS = json.loads(Path(__file__).with_name('policy_documents.json').read_text(encoding='utf-8'))
POLICIES = [(document['id'], document['title'], document['body'], document['keywords']) for document in DOCUMENTS]
