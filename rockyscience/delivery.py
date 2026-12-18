"""Session-local answer storage. Instrument requests never enter the answer slot."""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
from typing import Collection

from .boundary import load_object


@dataclass(frozen=True)
class Submission:
    task_id: str
    revision: int
    raw: bytes

    @property
    def digest(self) -> str:
        return sha256(self.raw).hexdigest()

    def receipt(self) -> dict:
        return {"task_id": self.task_id, "revision": self.revision,
                "bytes": len(self.raw), "sha256": self.digest}


class Delivery:
    """Accept two virtual paths, never a host filesystem path.

    Only a structurally accepted result can replace the previous result. A receipt
    binds bytes, not correctness. The caller chooses the operations for its arm.
    """

    def __init__(self, task_id: str, required: Collection[str], *,
                 optional: Collection[str] = (), operations: Collection[str] = ()):
        if not isinstance(task_id, str) or not task_id.strip():
            raise ValueError("A task identifier is required.")
        if any(isinstance(group, (str, bytes)) for group in (required, optional, operations)):
            raise ValueError("Expected collections of field names.")
        self.task_id = task_id
        self.required = frozenset(required)
        self.allowed = self.required.union(optional)
        self.operations = frozenset(operations)
        if (not self.required or self.operations & self.allowed or
                any(type(s) is not str or not s for s in self.allowed | self.operations)):
            raise ValueError("Use distinct answer and request fields.")
        self._saved: Submission | None = None
        self._closed = False

    @property
    def saved(self) -> Submission | None:
        return self._saved

    def write(self, path: str, raw: bytes) -> Submission | tuple[str, object]:
        """Return a typed answer or a request for the host to dispatch separately."""
        if self._closed:
            raise ValueError("Delivery is closed.")
        if path not in ("request.json", "result.json"):
            raise ValueError("Path denied. Use request.json for tools and result.json for answers.")
        if type(raw) is not bytes or not 0 < len(raw) <= 131072:
            raise ValueError("Expected 1–131072 bytes of UTF-8 JSON.")
        try:
            obj = load_object(raw.decode("utf-8"))
        except (RecursionError, UnicodeError, ValueError) as exc:
            raise ValueError("Invalid JSON. No change to the saved answer.") from exc
        if path == "request.json":
            if len(obj) != 1 or not obj.keys() <= self.operations:
                raise ValueError("Expected one available operation in request.json.")
            return next(iter(obj.items()))
        if not self.required <= obj.keys() <= self.allowed:
            raise ValueError("No change to the saved answer. Put tools in request.json. "
                             "Required answer fields: " + ", ".join(sorted(self.required)))
        revision = self._saved.revision + 1 if self._saved else 1
        self._saved = Submission(self.task_id, revision, raw)
        return self._saved

    def finish(self) -> Submission | None:
        """Close both paths. No draft is inferred from a command or compiler input."""
        self._closed = True
        return self._saved
