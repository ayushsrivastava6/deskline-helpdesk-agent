import hashlib
import math
import os
import re

import psycopg
from openai import OpenAI
from helpdesk.policies import POLICIES

DIMENSIONS = 1536
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://helpdesk:helpdesk@localhost:5432/helpdesk")
SEMANTIC = os.getenv("SEMANTIC_EMBEDDINGS", "0") == "1"


def embed(text):
    if SEMANTIC:
        response = OpenAI().embeddings.create(model=os.getenv("EMBEDDING_MODEL", "text-embedding-3-small"), input=text, dimensions=DIMENSIONS)
        return response.data[0].embedding
    vector = [0.0] * DIMENSIONS
    for word in re.findall(r"[a-z0-9]+", text.lower()):
        if word in {"a", "an", "the", "is", "to", "i", "how", "can", "my", "what", "do", "for", "of", "and", "in"}:
            continue
        digest = hashlib.sha256(word.encode()).digest()
        index = int.from_bytes(digest[:4], "big") % DIMENSIONS
        vector[index] += 1
    norm = math.sqrt(sum(value * value for value in vector)) or 1
    return [value / norm for value in vector]


def vector_literal(values):
    return "[" + ",".join(str(value) for value in values) + "]"


def initialize():
    with psycopg.connect(DATABASE_URL) as conn:
        conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
        conn.execute("CREATE TABLE IF NOT EXISTS policy (id text PRIMARY KEY, title text NOT NULL, body text NOT NULL, embedding vector(1536) NOT NULL)")
        conn.execute("CREATE TABLE IF NOT EXISTS employee (id text PRIMARY KEY, annual_remaining int NOT NULL, sick_remaining int NOT NULL, laptop_status text NOT NULL)")
        conn.execute("CREATE TABLE IF NOT EXISTS ticket (id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, employee_id text REFERENCES employee(id), category text NOT NULL, description text NOT NULL, created_at timestamptz DEFAULT now())")
        conn.execute("INSERT INTO employee VALUES ('E102', 8, 5, 'Assigned'), ('E103', 12, 9, 'Pending replacement') ON CONFLICT DO NOTHING")
        for policy_id, title, body, keywords in POLICIES:
            vector = vector_literal(embed(title + " " + keywords + " " + body))
            conn.execute("INSERT INTO policy VALUES (%s,%s,%s,%s::vector) ON CONFLICT (id) DO UPDATE SET title=EXCLUDED.title, body=EXCLUDED.body, embedding=EXCLUDED.embedding", (policy_id, title, body, vector))


def search(query):
    vector = vector_literal(embed(query))
    with psycopg.connect(DATABASE_URL) as conn:
        rows = conn.execute("SELECT id,title,body,1-(embedding <=> %s::vector) AS score FROM policy ORDER BY embedding <=> %s::vector LIMIT 3", (vector, vector)).fetchall()
    threshold = 0.40 if SEMANTIC else 0.09
    return [{"id": row[0], "title": row[1], "body": row[2], "score": round(row[3], 3)} for row in rows if row[3] >= threshold]

