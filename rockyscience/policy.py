"""Session-local execution of an explicit decision tree over categorical readings."""
from hashlib import sha256
import json
from .boundary import load_object

HELP = """policy example             Load the two-filter teaching plan
policy load TREE           Load a finite tree of action/on nodes and stop leaves
policy status              Show the prescribed action, allowed readings and digests
policy arm ACTION          Compare the next action with the plan before measuring
policy record EVENT        Append the armed action and one allowed reading
policy export              Print a completed transcript
policy replay [TRANSCRIPT] Replay against the current plan without changing it
policy clear               Discard this plan and transcript
All settings and readings are user reports. No instrument is contacted."""

EXAMPLE = {"action":{"band":"red"},"on":{
    "bright":{"stop":"short exposure"},
    "dim":{"action":{"band":"blue"},"on":{
        "bright":{"stop":"repeat in blue"},"dim":{"stop":"increase exposure"}}}}}


def _json(x):
    return json.dumps(x, sort_keys=True, separators=(",",":"), ensure_ascii=True, allow_nan=False)


def _hash(tag,*items):
    return sha256(_json(["policy-v1",tag,*items]).encode("ascii")).hexdigest()


def _check(ok, message):
    if not ok:
        raise ValueError(message)


def _tree(root):
    _check(len(_json(root))<=16384, "Plan exceeds 16 KiB of compact JSON.")
    stack=[(root,0)]
    while stack:
        node,depth=stack.pop()
        _check(type(node) is dict and depth<=32, "Use a tree with at most 32 measurements per path.")
        if set(node)=={"stop"} and depth:
            _check(type(node["stop"]) is str and node["stop"].strip(), "Enter a stop label.")
            continue
        _check(set(node)=={"action","on"} and type(node["action"]) is dict and node["action"]
               and type(node["on"]) is dict and node["on"], "Use a nonempty action and reading map.")
        for label,child in node["on"].items():
            _check(label.strip(), "Empty reading label.")
            stack.append((child,depth+1))


class Policy:
    def __init__(self):
        self.root=self.node=self.plan=self.armed=self.head=None
        self.events=[]

    def _load(self,root):
        _check(self.root is None, "Use policy clear before loading another plan.")
        _tree(root)
        self.plan=_hash("tree",root)
        self.root=self.node=root
        self.head=_hash("start",self.plan)
        self.armed=None
        self.events=[]

    def _status(self):
        return {"plan_sha256":self.plan,"log_sha256":self.head,"records":len(self.events),
                "armed_sha256":self.armed,"next":self.node.get("action"),
                "readings":sorted(self.node.get("on",{})),"stop":self.node.get("stop")}

    def _arm(self,action):
        _check("action" in self.node, "Plan complete.")
        _check(self.armed is None, "An action is already armed.")
        _check(_json(action)==_json(self.node["action"]), "Action outside plan. Use policy status.")
        self.armed=_hash("arm",self.plan,self.head,action)

    def _record(self,event):
        _check(self.armed is not None, "Use policy arm before recording.")
        _check(type(event) is dict and set(event)=={"action","reading"}, "Supply action and reading.")
        _check(_hash("arm",self.plan,self.head,event["action"])==self.armed,
               "Action differs from armed settings.")
        label=event["reading"]
        _check(type(label) is str and label in self.node["on"], "Reading outside current branch.")
        head=_hash("record",self.armed,label)
        self.node=self.node["on"][label]
        self.events.append(event)
        self.armed=None
        self.head=head

    def _export(self):
        _check("stop" in self.node, "Reach a stop before exporting.")
        return {"plan_sha256":self.plan,"events":self.events,"log_sha256":self.head}

    def _replay(self,record):
        _check(set(record)=={"plan_sha256","events","log_sha256"} and
               record["plan_sha256"]==self.plan, "Wrong plan or transcript format.")
        _check(type(record["events"]) is list and len(record["events"])<=32, "Invalid events.")
        trial=Policy()
        trial._load(self.root)
        for event in record["events"]:
            _check(type(event) is dict and "action" in event, "Missing action.")
            trial._arm(event["action"])
            trial._record(event)
        _check(trial._export()["log_sha256"]==record["log_sha256"], "Transcript digest mismatch.")
        return {"replayed":True,**trial._status()}

    def command(self,arg):
        op,_,payload=arg.strip().partition(" ")
        _check(len(arg.encode("utf8"))<=49152, "Policy command exceeds 48 KiB.")
        if op in ("","help") and not payload:return HELP
        if op=="clear" and not payload:
            self.__init__()
            return "Policy cleared."
        if op=="load" or (op=="example" and not payload):
            self._load(load_object(payload) if op=="load" else EXAMPLE)
            return _json(self._status())
        _check(self.root is not None,"Load a policy or use policy example.")
        if op=="arm":self._arm(load_object(payload))
        elif op=="record":self._record(load_object(payload))
        elif op=="export" and not payload:return _json(self._export())
        elif op=="replay":return _json(self._replay(load_object(payload) if payload else self._export()))
        elif op!="status" or payload:raise ValueError("Use policy help.")
        return _json(self._status())
