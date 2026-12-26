"""Keep each open file in its own namespace inside a browser worker."""

import json
import runpy
from pathlib import Path

_sessions = {}


def dispatch(message, raw=None):
    request = json.loads(message)
    key = request["id"]
    method = request["method"]
    if method == "close":
        _sessions.pop(key, None)
        return "null"
    if method == "open":
        context = runpy.run_path(str(Path(__file__).with_name("bridge.py")))
        labels = context["labels"](request["language"])
        state = context["load"](bytes(raw))
        response = json.dumps(
            {"labels": labels, "catalogs": context["catalogs"](), "state": state}
        )
        _sessions[key] = context
        return response
    context = _sessions[key]
    if method == "language":
        return json.dumps(
            {
                "labels": context["labels"](request["language"]),
                "state": context["state"](),
            }
        )
    if method == "export":
        return context["export"](request["value"])
    if method == "checkpoint":
        return context["checkpoint"]()
    if method == "restore":
        return json.dumps(context["restore"](raw))
    if method == "apply":
        return json.dumps(context["apply"](request["value"]))
    if method in ("undo", "reset", "state"):
        return json.dumps(context[method]())
    raise ValueError("Unknown operation")
