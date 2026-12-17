#!/usr/bin/env python3
"""Offline contract check: no network, no application runtime or core."""
from copy import deepcopy
from pathlib import Path
import json
import re
from urllib.parse import urljoin, urldefrag
from jsonschema import Draft202012Validator, FormatChecker, ValidationError
from referencing import Registry, Resource

BASE = Path(__file__).resolve().parents[1] / "contracts"
def load(file):
    return json.loads((BASE / file).read_text(encoding="utf-8"))

domain = load("schemas/domain.schema.json")
event = load("schemas/event.schema.json")
api = load("openapi.json")
registry = Registry().with_resources(
    [(schema["$id"], Resource.from_contents(schema)) for schema in (domain, event)]
)
fmt = FormatChecker()

def validate(value, typ):
    schema = event if typ == "event" else {"$ref": domain["$id"] + "#/$defs/" + typ}
    Draft202012Validator(schema, registry=registry, format_checker=fmt).validate(value)

def require(condition, message):
    if not condition:
        raise AssertionError(message)

def refs(value):
    if isinstance(value, dict):
        if "$ref" in value:
            yield value["$ref"]
        for child in value.values():
            yield from refs(child)
    elif isinstance(value, list):
        for child in value:
            yield from refs(child)

def pointer(doc, fragment):
    for token in fragment.removeprefix("/").split("/") if fragment else []:
        doc = doc[token.replace("~1", "/").replace("~0", "~")]
    return doc

uri_to_doc = {
    domain["$id"]: domain, event["$id"]: event,
    "https://uproxy.local/contracts/openapi.json": api,
    "https://uproxy.local/contracts/schemas/domain.schema.json": domain,
}

for schema in (domain, event):
    Draft202012Validator.check_schema(schema)
for uri, doc in uri_to_doc.items():
    for ref in refs(doc):
        resolved, fragment = urldefrag(urljoin(uri, ref))
        require(resolved in uri_to_doc, "Unresolved or external reference: " + ref)
        pointer(uri_to_doc[resolved], fragment)

manifest = load("examples/manifest.json")
require(bool(manifest), "No examples")
actual = {str(p.relative_to(BASE)) for p in (BASE / "examples").glob("*.json") if p.name != "manifest.json"}
require(actual == set(manifest), "Unregistered or missing examples")
covered = set(manifest.values())
event_types = set()
for filename, typ in manifest.items():
    value = load(filename)
    validate(value, typ)
    if typ == "event":
        event_types.add(value["type"])
require(event_types == {variant["properties"]["type"]["const"] for variant in event["oneOf"]},
        "Missing event example")

# Check the authored OpenAPI operation structure, path bindings, and DTO coverage.
require(api["openapi"].startswith("3.1."), "Expected OpenAPI 3.1")
operations = set()
for path, methods in api["paths"].items():
    require(path.startswith("/"), f"Invalid path {path}")
    placeholders = set(re.findall(r"{([^}]+)}", path))
    for method, operation in methods.items():
        require(method in {"get", "post", "put", "patch", "delete"}, f"Invalid method {method}")
        oid = operation["operationId"]
        require(oid not in operations, f"Duplicate operationId {oid}")
        operations.add(oid)
        bound = {p["name"] for p in operation.get("parameters", []) if p["in"] == "path" and p.get("required")}
        require(bound == placeholders, f"Path parameters mismatch at {oid}")
        require(any(k.startswith("2") or k == "101" for k in operation["responses"]), f"No success response {oid}")
        require(all(r.get("description") for r in operation["responses"].values()), f"Missing response description {oid}")
        if method != "get" and operation.get("security") != []:
            require(any(p["name"] == "X-CSRF-Token" for p in operation.get("parameters", [])), f"Missing CSRF at {oid}")
        for ref in refs(operation):
            if "#/$defs/" in ref:
                require(ref.split("#/$defs/")[1] in covered, f"No public DTO example: {ref}")

# Semantic fixtures only: validate references and the selected chain invariants in example.
# Production validators must separately implement all domain semantics.
def check_fixture(d):
    buckets = {}
    for key in ("subscriptions","nodes","groups","chains","ruleSets","devices","policies"):
        ids = {item["id"] for item in d[key]}
        require(len(ids) == len(d[key]), f"Duplicate IDs in {key}")
        buckets[key] = ids
    for node in d["nodes"] + d["ruleSets"]:
        if node["source"]["kind"] == "subscription":
            require(node["source"]["sourceId"] in buckets["subscriptions"], "Missing subscription")
    for group in d["groups"]:
        require(set(group["members"]) <= buckets["nodes"], "Missing group member")
        require(group["selectedNodeId"] is None or group["selectedNodeId"] in group["members"], "Invalid selection")
    for chain in d["chains"]:
        entries = set(chain["entryNodeIds"])
        require(entries <= buckets["nodes"] and chain["exitNodeId"] in buckets["nodes"], "Missing chain node")
        require(chain["exitNodeId"] not in entries, "Circuit: exit is also entry")
        require(chain["selectedEntryNodeId"] is None or chain["selectedEntryNodeId"] in entries, "Invalid selected entry")
    priorities = set()
    for policy in d["policies"]:
        require(policy["priority"] not in priorities, "Duplicate priority")
        priorities.add(policy["priority"])
        require(set(policy["deviceIds"]) <= buckets["devices"], "Missing device")
        require(set(policy["ruleSetIds"]) <= buckets["ruleSets"], "Missing ruleset")
    for target in [d["defaultTarget"]] + [p["target"] for p in d["policies"]]:
        if target["kind"] in ("node", "group", "chain"):
            require(target["id"] in buckets[target["kind"]+"s"], "Missing outbound target")
draft=load("examples/draft.json")
check_fixture(draft)

# Negative examples must fail.
def invalid(typ, value):
    try:
        validate(value, typ)
    except ValidationError:
        return
    raise AssertionError("Negative schema test unexpectedly passed: " + typ)

bad=deepcopy(draft)
bad["nodes"][0]["password"]="should-not-be-allowed"
invalid("DraftConfig", bad)
bad=deepcopy(draft)
bad["chains"][0]["mode"]="manual"
invalid("DraftConfig",bad)
bad=deepcopy(draft)
bad["chains"][0]["onUnavailable"]="direct"
invalid("DraftConfig",bad)
bad=load("examples/event-operation-changed.json")
bad["type"]="telemetry.sample"
invalid("event",bad)
bad=deepcopy(draft)
bad["chains"][0]["exitNodeId"]="entry1"
try:
    check_fixture(bad)
except AssertionError:
    pass
else:
    raise AssertionError("Semantic cycle negative test unexpectedly passed")
bad=deepcopy(draft)
bad["policies"][0]["deviceIds"]=["missing"]
try:
    check_fixture(bad)
except AssertionError:
    pass
else:
    raise AssertionError("Missing-reference negative test unexpectedly passed")
print(f"PASS: {len(manifest)} positive examples, 6 negative checks, {len(operations)} OpenAPI operations; local refs and Draft 2020-12 schemas checked.")
print("Scope: authored structural and fixture checks; not a full OpenAPI conformance or runtime test.")
