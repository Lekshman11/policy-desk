"""Parse policy documents and ingest them idempotently with embeddings."""

import hashlib
import json
import re

from app import repo
from app.chunking import chunk_document
from app.db import Database
from app.domain import Invalid
from app.ports import Embedder

SAFE_ID = re.compile(r"^[a-z0-9][a-z0-9-]{1,60}$")


def parse_front_matter(raw: str) -> tuple[dict[str, str], str]:
    """Parse YAML-like key/value front matter and return (metadata, body)."""
    normalized = raw.replace("\r\n", "\n")
    if not normalized.startswith("---\n"):
        raise Invalid("Document is missing front matter.")
    parts = normalized[4:].split("\n---\n", 1)
    if len(parts) != 2:
        raise Invalid("Document front matter is not closed.")
    meta: dict[str, str] = {}
    for line in parts[0].splitlines():
        if not line.strip():
            continue
        if ":" not in line:
            raise Invalid("Invalid front matter line.")
        key, value = line.split(":", 1)
        meta[key.strip()] = value.strip()
    if not meta.get("title") or not meta.get("department"):
        raise Invalid("Front matter needs title and department.")
    return meta, parts[1].strip()


def ingest_document(
    db: Database,
    embedder: Embedder,
    tenant_id: str,
    actor_id: str,
    doc_id: str,
    title: str,
    department: str,
    body: str,
    now: float,
) -> str:
    """Return 'created', 'updated' or 'unchanged'."""
    if not SAFE_ID.match(doc_id) or not title.strip() or not SAFE_ID.match(department):
        raise Invalid("Check the document id, title and department.")
    pieces = chunk_document(body)
    if not pieces:
        raise Invalid("The document has no text.")
    digest = hashlib.sha256(
        json.dumps([title, department, body, embedder.name]).encode()
    ).hexdigest()
    with db.session() as conn:
        old = conn.execute(
            "SELECT content_hash, version FROM documents WHERE tenant_id = ? AND id = ?",
            (tenant_id, doc_id),
        ).fetchone()
    if old and old["content_hash"] == digest:
        return "unchanged"
    # Slow work (calling the embedding service) happens outside the transaction.
    vectors = embedder.embed([f"{title}. {s}. {t}" for s, t in pieces], "document")
    with db.session(write=True) as conn:
        conn.execute(
            "DELETE FROM documents WHERE tenant_id = ? AND id = ?", (tenant_id, doc_id)
        )  # old chunks go with it (ON DELETE CASCADE)
        conn.execute(
            "INSERT INTO documents VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                tenant_id,
                doc_id,
                title,
                department,
                old["version"] + 1 if old else 1,
                digest,
                now,
            ),
        )
        conn.executemany(
            "INSERT INTO chunks (tenant_id, doc_id, section, text, embedding, embed_model)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            [
                (tenant_id, doc_id, section, text, json.dumps(vector), embedder.name)
                for (section, text), vector in zip(pieces, vectors, strict=True)
            ],
        )
        repo.add_audit(conn, tenant_id, actor_id, "document_saved", doc_id, now)
    return "updated" if old else "created"
