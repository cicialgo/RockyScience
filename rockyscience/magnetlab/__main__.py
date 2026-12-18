"""Standalone line interface. All commands accept data only."""
import json
import sys

from . import MagnetLab, _text

HELP = """Magnet | Fault-tolerant spin measurements
  guide                      Print a runnable example
  status                     Show the specimen controls and limits
  probe {"op":"design"}      Synthesize a tree and replay 924 public worlds
  probe {"op":"state"}       Inspect the current candidates
  acquire {"scan":"auto"}    Spend one scan following the computed tree
  check OBJECT               Test a claim with fields pair and policy
  replay                     Repeat the recorded scan requests
  lab magnet | help | quit   Restart, show commands or exit"""


def _object(text):
    def distinct(pairs):
        obj = dict(pairs)
        if len(obj) != len(pairs):
            raise ValueError("Duplicate JSON field.")
        return obj
    result = json.loads(text, object_pairs_hook=distinct)
    if type(result) is not dict:
        raise ValueError("Use a JSON object.")
    _text(result)
    return result


def main(argv=None):
    if (sys.argv[1:] if argv is None else list(argv)) in (["-h"], ["--help"]):
        print(HELP)
        return 0
    lab = MagnetLab()
    log = []
    failed = False
    print(HELP)
    while True:
        try:
            if sys.stdin.isatty():
                print("magnet> ", end="", flush=True)
            line = sys.stdin.readline(65537)
            if not line:
                break
            if len(line) > 65536:
                while line and not line.endswith("\n"):
                    line = sys.stdin.readline(65537)
                raise ValueError("Command too long.")
            line = line.strip()
            if not line:
                continue
            if line in ("quit", "exit"):
                break
            if line == "help":
                print(HELP)
            elif line == "lab magnet":
                lab, log = MagnetLab(), []
                print("New public specimen. Choose its parameters with your first scan.")
            elif line == "guide":
                print("\n".join(lab.example()))
            elif line == "status":
                print(_text(lab.describe()))
            elif line == "replay":
                other = MagnetLab()
                same = all(other.acquire(q) == a for q, a in log)
                print(_text({"readings": len(log), "identical": same}))
            else:
                cmd, _, arg = line.partition(" ")
                if cmd not in ("probe", "acquire", "check"):
                    raise ValueError("Unknown command. Try help.")
                request = _object(arg)
                if cmd == "acquire":
                    result = lab.acquire(request)
                    log.append((request, result))
                elif cmd == "probe":
                    result = lab.probe(request)
                else:
                    result = lab.check(request)
                print(_text(result))
        except (ValueError, RecursionError, OverflowError) as exc:
            print("Invalid request", json.dumps(str(exc), ensure_ascii=True))
            failed = True
    return int(failed and not sys.stdin.isatty())


if __name__ == "__main__":
    raise SystemExit(main())
