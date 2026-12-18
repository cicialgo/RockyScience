"""Local, incremental evidence reading with a fixed-score abstention rule."""
import argparse
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys


EXAMPLE = Path(__file__).resolve().parent / "example"
TOUR = ("A1", "A3", "B1", "B2", "A2", "B3")
LIMIT = 1 << 20


def require(ok, message):
    if not ok:
        raise ValueError(message)


def number(v):
    require(type(v) in (int, float) and -1e100 <= v <= 1e100,
            "A finite score or margin of magnitude at most 1e100 is required.")
    return v


def margins(cutoff, n):
    values = cutoff if isinstance(cutoff, (list, tuple)) else [cutoff] * n
    require(len(values) == n and all(number(v) >= 0 for v in values),
            "Supply a nonnegative margin for every question.")
    return tuple(values)


def decide(papers, rows, cutoff):
    """Public policy. Pass only passage-to-paper membership and visible score rows."""
    require(papers and rows and None not in papers, "Empty candidates or questions.")
    shown = set(rows[0])
    require(shown <= papers.keys() and all(row.keys() == shown for row in rows),
            "Score rows must share a visible subset of the catalog.")
    # Compare the actual input numbers, including the exact binary value of
    # any float. Never round a large integer to float before subtraction.
    limits = tuple(Fraction(m) for m in margins(cutoff, len(rows)))
    peaks, gaps, winners = [], [], []
    display = []
    for row, threshold in zip(rows, limits):
        scores = {pid: Fraction(number(value)) for pid, value in row.items()}
        ranked = sorted(scores, key=scores.get, reverse=True)
        # With one visible item, Lean's universal comparison is vacuously true.
        gap = scores[ranked[0]] - scores[ranked[1]] if len(ranked) >= 2 else None
        if gap is None:
            display.append(None)
        elif all(type(row[p]) is int for p in ranked[:2]):
            display.append(int(gap))
        else:
            display.append(float(gap))
        top = ranked[0] if ranked and (gap is None or gap > 0) else None
        peaks.append(top)
        gaps.append(gap)
        winners.append(top if gap is None or gap >= threshold else None)
    distinct = set(winners) - {None}
    # Duplicate winners consume a single passage in the bound, even when
    # slot scoring eliminates both on a tied margin.
    sources = tuple(dict.fromkeys(papers.values()))
    capacity = dict.fromkeys(sources, 0)
    unread = dict.fromkeys(sources, 0)
    for p, source in papers.items():
        unread[source] += p not in shown
        capacity[source] += p in distinct or p not in shown
    stop = max(capacity.values()) < len(rows)
    joint = len(distinct) == len(rows) and len({papers[p] for p in distinct}) == 1
    status = "abstain" if stop else "read" if any(unread.values()) else "cite"
    slots = [None] * len(rows)
    for p in distinct:
        contenders = [i for i, w in enumerate(winners) if w == p]
        best = max((gaps[i] for i in contenders), key=lambda g: g or 0)
        keep = [i for i in contenders if gaps[i] == best]
        if len(keep) == 1:
            slots[keep[0]] = p
    recommend = ()
    if status == "read":
        largest = max(gaps) if len(shown) >= 2 else None
        leading = {papers[p] for p, g in zip(peaks, gaps)
                   if p is not None and g == largest and largest is not None}
        available = tuple(s for s in sources if unread[s])
        recommend = tuple(s for s in available if s in leading) or available
    return dict(status=status, stop=stop, winners=tuple(winners), slots=tuple(slots),
                citation=tuple(winners) if joint else None, gaps=tuple(display),
                peaks=tuple(peaks), capacity=capacity, unread=unread, recommend=recommend)


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "Duplicate JSON field.")
    return result


def decode(raw):
    try:
        return json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
    except (ValueError, RecursionError):
        raise ValueError("Invalid or duplicate-key UTF-8 JSON.") from None


def encode(obj):
    return (json.dumps(obj, allow_nan=False, sort_keys=True, ensure_ascii=False,
                       separators=(",", ":")) + "\n").encode()


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read_file(path, limit=LIMIT):
    require(stat.S_ISREG(path.lstat().st_mode), "Expected a regular file.")
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as f:
        require(stat.S_ISREG(os.fstat(fd).st_mode), "Expected a regular file.")
        b = f.read(limit + 1)
        require(len(b) <= limit, "File exceeds the size limit.")
        return b


def create(path, data):
    with path.open("xb") as f:
        f.write(data)


def fields(obj, *keys):
    require(type(obj) is dict and set(obj) == set(keys), "Missing or unexpected JSON fields.")


def label(s, limit=300):
    require(type(s) is str and s.strip() and len(s) <= limit and s.isprintable(),
            "Expected bounded single-line printable text.")
    return s


def identifier(code):
    require(type(code) is str and re.fullmatch(r"[A-Z][A-Z0-9_-]{0,23}", code),
            "Use an uppercase ASCII ID beginning with a letter, up to 24 characters.")


def validate_catalog(data):
    fields(data, "questions", "papers")
    qs, works = data["questions"], data["papers"]
    require(type(qs) is list and 1 <= len(qs) <= 16, "Use 1 to 16 questions.")
    for q in qs:
        fields(q, "query", "margin")
        label(q["query"])
        require(number(q["margin"]) >= 0, "Negative gap requirement.")
    require(type(works) is list and 1 <= len(works) <= 32, "Use 1 to 32 papers.")
    refs, papers, pins = {}, {}, {}
    for paper in works:
        fields(paper, "id", "reference", "passages")
        source = paper["id"]
        identifier(source)
        require(source not in refs and paper["reference"] not in refs.values(),
                "Duplicate paper ID or reference.")
        refs[source] = label(paper["reference"])
        items = paper["passages"]
        require(type(items) is dict and items, "Each paper needs passages.")
        for pid, pin in items.items():
            identifier(pid)
            require(pid not in papers and pid != "CATALOG", "Duplicate or reserved passage ID.")
            require(type(pin) is str and re.fullmatch("[0-9a-f]{64}", pin),
                    "Incorrect passage hash.")
            papers[pid], pins[pid] = source, pin
    require(len(papers) <= 256, "Use at most 256 passages.")
    return refs, papers, pins


def validate_passage(obj, n):
    fields(obj, "locator", "text", "scores")
    label(obj["locator"])
    label(obj["text"], 4000)
    require(isinstance(obj["scores"], list) and len(obj["scores"]) == n,
            "Each opened passage needs one fixed score per question.")
    for v in obj["scores"]:
        number(v)


def prepare(path, target):
    """Explicit import step. The interactive reader never loads the combined file."""
    data = decode(read_file(path))
    files = {}
    fields(data, "questions", "papers")
    require(isinstance(data["questions"], list) and isinstance(data["papers"], list),
            "Expected arrays of questions and papers.")
    for paper in data["papers"]:
        fields(paper, "id", "reference", "passages")
        require(isinstance(paper["passages"], dict), "Expected a passage map.")
        for pid, obj in paper["passages"].items():
            validate_passage(obj, len(data["questions"]))
            files[pid] = encode(obj)
            paper["passages"][pid] = digest(files[pid])
    validate_catalog(data)
    target.mkdir(mode=0o700)
    for pid, b in files.items():
        create(target / (pid + ".json"), b)
    create(target / "catalog.json", encode(data))


class Session:
    def __init__(self, folder=EXAMPLE, margin=None):
        self.folder = Path(folder)
        require(stat.S_ISDIR(self.folder.lstat().st_mode), "Supply a real dataset directory.")
        raw = read_file(self.folder / "catalog.json")
        self.pin = digest(raw)
        data = decode(raw)
        self.refs, self.papers, self.pins = validate_catalog(data)
        self.questions = data["questions"]
        self.margins = margins([q["margin"] for q in self.questions] if margin is None
                               else margin, len(self.questions))
        self.opened = {}
        self.trace = digest(encode([self.pin, self.margins]))

    def state(self):
        rows = [{pid: obj["scores"][j] for pid, obj in self.opened.items()}
                for j in range(len(self.questions))]
        return decide(self.papers, rows, self.margins)

    def open(self, pid):
        require(pid in self.papers, "Unknown passage. Use list to see IDs.")
        if pid in self.opened:
            return self.opened[pid]
        require(self.state()["status"] == "read", "Decision reached. Start a new session.")
        raw = read_file(self.folder / (pid + ".json"), 65536)
        require(digest(raw) == self.pins[pid], "Changed passage. Rebuild the catalog.")
        obj = decode(raw)
        validate_passage(obj, len(self.questions))
        self.opened[pid] = obj
        state = self.state()
        self.trace = digest(encode([self.trace, pid, self.pins[pid], state]))
        return obj

    def receipt(self):
        decision = self.state()
        return dict(version=1, catalog=self.pin, margins=self.margins, trace=self.trace,
                    opened=list(self.opened), reads=len(self.opened),
                    remaining=len(self.papers) - len(self.opened),
                    status=decision["status"], capacity=decision["capacity"],
                    citation=decision["citation"] if decision["status"] == "cite" else None)

    def verify(self, raw):
        rec = decode(raw)
        fields(rec, *self.receipt())
        opened = rec["opened"]
        require(rec["catalog"] == self.pin and isinstance(opened, list)
                and len(opened) <= len(self.papers)
                and all(type(pid) is str and pid in self.papers for pid in opened)
                and len(set(opened)) == len(opened), "Bad catalog hash or reading path.")
        require(not self.opened, "Replay needs a fresh session.")
        require(encode(rec["margins"]) == encode(self.margins), "Different margins.")
        for pid in opened:
            self.open(pid)
        require(encode(self.receipt()) == raw, "Receipt mismatch.")


def show_catalog(s):
    for i, (q, m) in enumerate(zip(s.questions, s.margins), 1):
        print(f"Q{i}  {q['query']}  [gap >= {m}]")
    for source, ref in s.refs.items():
        ids = [p for p, source_id in s.papers.items() if source_id == source]
        print(f"{source}  {ref}\n   {'  '.join(ids)}")


def show_status(s):
    r = s.state()
    print(f"\n{len(s.opened)} / {len(s.papers)} passages opened")
    for i, (peak, gap, winner) in enumerate(zip(r["peaks"], r["gaps"], r["winners"]), 1):
        if not s.opened:
            break
        if gap is None:
            note = "single item, no rival yet"
        elif peak is None:
            note = "top scores tied"
        elif winner is None:
            note = f"{peak} gap {gap:g} below {s.margins[i-1]}"
        else:
            note = f"{winner} leads by {gap:g}"
        print(f"Q{i}  {note}")
    for paper, count in r["capacity"].items():
        rest = r["unread"][paper]
        print(f"{paper}   {count-rest} distinct winners + {rest} unread = {count} possible")
    if r["status"] == "abstain":
        print(f"ABSTAIN   No paper can fill {len(s.questions)} distinct slots with fixed scores.")
    elif r["status"] == "cite":
        print("CITE   Check the evidence before using these proposed references.")
        for i, pid in enumerate(r["citation"], 1):
            print(f"Q{i}   {pid}   {s.refs[s.papers[pid]]}   {s.opened[pid]['locator']}")
    else:
        choices = [pid for pid, src in s.papers.items()
                   if src in r["recommend"] and pid not in s.opened]
        print("READ   Suggested options by visible gaps or ties:", " ".join(choices))


def step(s, pid):
    p = s.open(pid)
    print(f"\n{pid}   {s.refs[s.papers[pid]]}   {p['locator']}")
    print(p["text"])
    print("Fixed scores in question order:", *p["scores"])
    show_status(s)


def play(s):
    show_catalog(s)
    show_status(s)
    print("Enter a passage ID to open or revisit it. Commands: list, status, replay, quit.")
    while True:
        try:
            cmd = input("read > ").strip()
            if cmd in ("quit", "q", "exit"):
                return
            if cmd == "list":
                show_catalog(s)
            elif cmd == "status":
                show_status(s)
            elif cmd == "replay":
                check = Session(s.folder, s.margins)
                check.verify(encode(s.receipt()))
                print("Replay verified.")
            else:
                step(s, cmd)
        except (ValueError, OSError):
            print("Request refused. Check IDs, input integrity and the stopping decision.")
        except (EOFError, KeyboardInterrupt):
            return


def main():
    class Parser(argparse.ArgumentParser):
        def error(self, message):
            self.exit(2, "Check the options with --help.\n")
    p = Parser(prog="python3 -m rockyscience.reader", description=__doc__, allow_abbrev=False)
    p.add_argument("--data", type=Path, default=EXAMPLE, help="prepared directory")
    p.add_argument("--margin", type=float, help="override all gap requirements before reading")
    a = p.add_mutually_exclusive_group()
    a.add_argument("--record", type=Path, help="save a new receipt on exit")
    a.add_argument("--replay", type=Path, help="verify a saved receipt")
    a.add_argument("--tour", action="store_true", help="walk through the synthetic example")
    a.add_argument("--prepare", nargs=2, type=Path, metavar=("INPUT", "NEW_DIR"),
                   help="split an input file into individually readable passages")
    args = p.parse_args()
    if args.prepare:
        require(args.data == EXAMPLE and args.margin is None, "Import takes only --prepare.")
        prepare(*args.prepare)
        print("Catalog and passage files created.")
        return
    s = Session(args.data, args.margin)
    if args.replay:
        s.verify(read_file(args.replay, 65536))
        print("Replay verified.")
        show_status(s)
    elif args.tour:
        require(args.data == EXAMPLE, "The tour is restricted to the synthetic example.")
        show_catalog(s)
        for pid in TOUR:
            if s.state()["status"] != "read":
                break
            step(s, pid)
    else:
        play(s)
        if args.record:
            b = encode(s.receipt())
            create(args.record, b)
            print("\nReceipt SHA-256", digest(b))


if __name__ == "__main__":
    os.umask(0o077)
    try:
        main()
    except (ValueError, OSError, OverflowError):
        raise SystemExit("Could not verify the input or create a new file. Check the data format, paths and margins.")
