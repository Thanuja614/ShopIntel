"""Document store integration for MongoDB with local JSON-lines fallback."""

import json
import threading
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from backend.core.config import get_settings
from backend.core.logging import logger


class DocumentStore:
    """Stores unstructured customer event streams, ML snapshots, and raw dataset previews."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._db: Any = None
        settings = get_settings()
        self._fallback_dir: Path = settings.data_dir / "doc_store"
        self._fallback_dir.mkdir(parents=True, exist_ok=True)

        if settings.mongo_enabled:
            try:
                from pymongo import MongoClient
                from pymongo.errors import PyMongoError

                client = MongoClient(settings.mongo_url, serverSelectionTimeoutMS=2000)
                client.admin.command("ping")
                self._db = client[settings.mongo_db_name]
                logger.info("Connected to MongoDB database %s", settings.mongo_db_name)
            except (ImportError, OSError, PyMongoError) as exc:
                logger.warning("MongoDB unavailable (%s); using local JSONL document store.", exc)
                self._db = None

    @property
    def backend_name(self) -> str:
        """Return active document store backend name."""
        return "mongodb" if self._db is not None else "local_jsonl"

    def insert_one(self, collection: str, document: dict[str, Any]) -> str:
        """Insert a document and return its string ID."""
        doc = {
            **document,
            "created_at": document.get("created_at") or datetime.now(UTC).isoformat(),
        }
        if self._db is not None:
            result = self._db[collection].insert_one(doc)
            return str(result.inserted_id)

        doc_id = str(uuid.uuid4())
        doc["_id"] = doc_id
        path = self._fallback_dir / f"{collection}.jsonl"
        with self._lock, path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(doc, default=str) + "\n")
        return doc_id

    def find(
        self,
        collection: str,
        filters: dict[str, Any] | None = None,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        """Query documents matching exact key-value filters."""
        query = filters or {}
        if self._db is not None:
            cursor = self._db[collection].find(query).sort("created_at", -1).limit(limit)
            rows: list[dict[str, Any]] = []
            for item in cursor:
                item["_id"] = str(item["_id"])
                rows.append(item)
            return rows

        path = self._fallback_dir / f"{collection}.jsonl"
        if not path.exists():
            return []

        matched: list[dict[str, Any]] = []
        with self._lock:
            lines = path.read_text(encoding="utf-8").splitlines()
        for line in reversed(lines):
            if not line.strip():
                continue
            item = json.loads(line)
            if all(item.get(k) == v for k, v in query.items()):
                matched.append(item)
                if len(matched) >= limit:
                    break
        return matched


doc_store = DocumentStore()

