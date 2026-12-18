"""Restricted Lean 4.32.0 proof verifier for SciMix-24 Formal Mathematics (MX01..MX06).
Fixes the curly-brace `{}` and fresh local identifier restriction while keeping the
trusted statement boundary, comment/command blocklist, and `#print axioms` check airtight.
"""
from __future__ import annotations
from pathlib import Path
import functools
import hashlib
import json
import os
import re
import selectors
import subprocess
import sys
import threading
import time

HERE = Path(__file__).resolve().parent
SANDBOX = Path("/usr/bin/sandbox-exec")
PROFILE = HERE / "lean.sb"
LOCK = threading.Lock()
LEAN_SHA = "1b370cfcbf44e80d1b004ab1b1ab9a4c73951f9f7c242140bcff9bc577576554"
SB_SHA = "8793c87d21f66dcfb062f2fc2ee5af103d8c0d9867e8968b3d5c54755ca046fd"
INIT_SHA = "3f8a8ab9c6dadf775bd3f52d7c8dc0effeabf8d18c6f0c6f076851edc50a61c9"


class InfraError(RuntimeError):
    pass


class PolicyError(ValueError):
    """The permitted proof language or trusted statement boundary was exceeded."""


class ToolError(RuntimeError):
    """The verifier cannot produce an authoritative verdict."""


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def require(condition: bool, msg: str = "Untrusted or unavailable Lean runtime."):
    if not condition:
        raise InfraError(msg)


def pinned(path: Path, digest: str) -> bytes:
    require(path.resolve() == path and path.is_file())
    raw = path.read_bytes()
    require(sha(raw) == digest, f"digest mismatch on {path.name}")
    return raw


@functools.lru_cache(maxsize=6400)
def _hash(path: Path, identity: tuple) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def runtime():
    if sys.platform != "darwin":
        raise InfraError("Unsupported host")
    import pwd
    home = Path(pwd.getpwuid(os.getuid()).pw_dir)
    require(".." not in str(home) and re.fullmatch(r"/Users/[a-zA-Z0-9][a-zA-Z0-9._-]*", str(home)) is not None)
    root = home / ".elan/toolchains/leanprover--lean4---v4.32.0"
    bin_path = root / "bin/lean"
    lib_path = root / "lib/lean"
    pinned(bin_path, LEAN_SHA)
    pinned(SANDBOX, "fd89e1f6e6d822fcc0f3844bd11fecdc9b68f705f80c32f4334bc23913d5451b")
    pinned(Path("/System/Library/Sandbox/Profiles/dyld-support.sb"),
           "06215a5d32689aefe395c29710e182eb54ba22162f50df8b4842290f8a19bf1c")
    data = pinned(HERE / "init.sha256", INIT_SHA).decode()
    require(lib_path.resolve() == lib_path and (lib_path / "Init").resolve() == lib_path / "Init")
    for line in data.splitlines():
        digest, k = line.split("  ", 1)
        path = lib_path / k
        st = os.lstat(path)
        require((st.st_mode & 0o170000) == 0o100000 and
                _hash(path, (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns)) == digest)
    return bin_path, pinned(PROFILE, SB_SHA).decode().replace("@TOOLCHAIN@", str(root))


def _run(source: str) -> tuple[int, bytes]:
    bin_path, profile = runtime()
    argv = [str(SANDBOX), "-p", profile, str(bin_path), "-j1", "-M", "768", "-T", "500000", "--json", "--stdin"]
    buf = bytearray()
    send = memoryview(source.encode())
    deadline = time.monotonic() + 18
    with subprocess.Popen(
        argv, cwd="/", env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"},
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        close_fds=True, bufsize=0,
    ) as child, selectors.DefaultSelector() as events:
        try:
            events.register(child.stdin, selectors.EVENT_WRITE)
            events.register(child.stdout, selectors.EVENT_READ)
            events.register(child.stderr, selectors.EVENT_READ)
            while events.get_map():
                left = deadline - time.monotonic()
                require(left > 0)
                for key, _ in events.select(left):
                    f = key.fileobj
                    if f is child.stdin:
                        send = send[os.write(f.fileno(), send[:4096]):]
                        if not send:
                            events.unregister(f)
                            f.close()
                        continue
                    chunk = os.read(f.fileno(), 16384)
                    if not chunk:
                        events.unregister(f)
                    else:
                        require(f is child.stdout and len(buf) + len(chunk) <= 256000)
                        buf.extend(chunk)
            code = child.wait(timeout=max(0.0, deadline - time.monotonic()))
            require(code in (0, 1))
            return code, bytes(buf)
        finally:
            if child.poll() is None:
                child.kill()


ALLOWED_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}
IDENT = re.compile(r"[A-Za-z][A-Za-z0-9_']*")
# `{` and `}` are now explicitly permitted for implicit binders `{x : Nat}` in `have` / `fun`!
CHARS = re.compile(r"[A-Za-z0-9_'\n ?!(),.{}\→↔←∀∃¬=≤≥≠<>\[\]∧∨:⟨⟩+*×^@%;|∈∣/·⊢₂∘▸∉∑\-]+")
BLOCK = frozenset("""
axiom axioms theorem lemma example section end import open def class instance
abbrev opaque attribute macro syntax elab sorry sorryAx admit sorryAx' native_decide
unsafe initialize run_tac set_option namespace inductive structure where termination_by
decreasing_by deriving command partial mutual builtin_initialize declare_syntax_cat
local scoped notation infix infixl infixr postfix
""".split())

MAX_BYTES = 64000
RESOURCE = re.compile(
    r"(?i)\b(timeout|timed out|heartbeats?|stack overflow|out of memory|resource exhausted|"
    r"maximum recursion depth|failed to load|could not load|unknown package|unknown module|"
    r"internal exception|internal error|system error|memory limit|allocation failed)\b"
)


def strict_object(items):
    if len(dict(items)) != len(items):
        raise ValueError("Duplicate JSON key.")
    return dict(items)


def validate(text: str, template: str):
    if type(text) is not str or not text.strip() or len(text.encode()) > 24000:
        raise ValueError("Each proof body must have 1 to 24000 UTF-8 bytes.")
    sanitized = text.replace("?_", "_")
    if not CHARS.fullmatch(sanitized) or any(
        x in sanitized for x in ("--", "/-", "-/", "..", "!", "?", "''", "<<", ">>")
    ):
        raise PolicyError("Unsupported character, comment, or metaprogramming syntax.")
    if re.search(r"\d{7}|\b_[A-Za-z]|(?<![A-Za-z0-9_])'", text):
        raise PolicyError("Unsupported leading-underscore identifier or oversized numeral.")
    for word in IDENT.findall(text):
        if len(word) > 48 or word in BLOCK:
            raise PolicyError("Blocked proof keyword or identifier: " + word[:48])
    if text.lstrip().startswith("by ") or text.strip().splitlines()[0].strip() == "by":
        raise ValueError("The template already supplies the outer `by`; start directly with tactics.")


def source_for(template_bytes: bytes, raw: bytes, full: bool) -> str:
    if type(full) is not bool:
        raise ValueError("full must be a Boolean.")
    template = template_bytes.decode()
    if not (0 < len(raw) <= MAX_BYTES):
        raise ValueError("Invalid answer size.")
    obj = json.loads(raw.decode(), object_pairs_hook=strict_object)
    if type(obj) is not dict or set(obj) != {"lemma", "claim"}:
        raise ValueError("Submit exactly the JSON keys 'lemma' and 'claim'.")
    for key in ("lemma", "claim"):
        try:
            validate(obj[key], template)
        except (PolicyError, ValueError) as exc:
            raise type(exc)(key + ": " + str(exc)) from None

    def body(key: str) -> str:
        return "\n".join("  " + line for line in obj[key].split("\n"))

    start, tail = template.split("  <<LEMMA>>")
    middle, end = tail.split("  <<CLAIM>>")
    if not full:
        return start + body("lemma") + middle.split("\ntheorem claim ")[0] + "\n"
    return start + body("lemma") + middle + body("claim") + end


def diagnostics(code: int, raw: bytes, source: str, full: bool):
    try:
        logs = [json.loads(s, object_pairs_hook=strict_object) for s in raw.decode().splitlines() if s.strip()]
        if not logs or not all(
            type(r) is dict and r["fileName"] == "<stdin>"
            and r["severity"] in ("information", "warning", "error")
            and type(r["data"]) is str and type(r["pos"]["line"]) is int
            and type(r["pos"]["column"]) is int for r in logs
        ):
            raise ToolError("Unexpected Lean diagnostic format.")
    except (KeyError, TypeError, ValueError, RecursionError):
        raise ToolError("Unreadable Lean diagnostics.") from None

    lines = source.splitlines()
    fields = {"aux": "lemma", **({"claim": "claim"} if full else {})}
    starts = {n: next(i for i, line in enumerate(lines, 1) if line.startswith("theorem " + n + " ")) for n in fields}
    ends = {n: lines.index("#print axioms " + n) + 1 for n in fields}
    errors = [r for r in logs if r["severity"] == "error"]
    if errors:
        if code != 1 or any(RESOURCE.search(r["data"]) for r in errors):
            raise ToolError("Lean could not complete the proof check within the tool limits.")
        r = errors[0]
        line = r["pos"]["line"]
        name = next((n for n in fields if starts[n] <= line <= ends[n]), None)
        if name is None:
            raise ToolError("Lean failed outside the submitted proof blocks.")
        key = fields[name]
        # All pinned templates place the first indented tactic directly after
        # the declaration's final ':= by'. A declaration can span many lines.
        # Use the rendered source so multiline auxiliary proofs shift the claim.
        header = next((i for i in range(starts[name], ends[name])
                       if lines[i - 1].rstrip().endswith(":= by")), None)
        if header is None or line >= ends[name]:
            raise ToolError("Lean did not locate the error within the declaration or its proof.")
        offset = line - header if line > header else None
        location = f"line {offset}" if offset else f"declaration at source line {line}"
        message = re.sub(r"/(?:Users|private|home|var|tmp)/\S+", "[path]", r["data"])
        return "proof_error", f"Lean error in {key}, {location}: " + message[:1300], {
            "component": key, "proof_line": offset, "source_line": line, "error_count": len(errors),
        }
    if code != 0:
        raise ToolError("Lean did not return a bounded proof result.")

    audited = {}
    for n in fields:
        items = [
            r["data"] for r in logs
            if r["severity"] == "information" and r["pos"]["line"] == ends[n] and r["data"].startswith("'" + n + "' ")
        ]
        if len(items) != 1:
            raise ToolError("Missing or ambiguous axiom report.")
        if items[0] == "'" + n + "' does not depend on any axioms":
            deps = []
        else:
            match = re.fullmatch("'" + n + r"' depends on axioms: \[([A-Za-z., ]+)\]", items[0])
            if not match:
                raise ToolError("Unreadable axiom report.")
            deps = match[1].split(", ")
        if not set(deps) <= ALLOWED_AXIOMS:
            raise PolicyError("Transitive axiom policy failed for " + n + ".")
        audited[n] = sorted(deps)
    msg = (
        "Lean checked both proofs and their axiom reports."
        if full else "Lean checked only the auxiliary proof."
    )
    return "verified", msg, {"axioms": audited}
