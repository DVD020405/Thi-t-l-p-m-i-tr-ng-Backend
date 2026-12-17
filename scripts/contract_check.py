"""Validate the Sprint 1 review draft, including every request/response example."""
import argparse
import json
import re
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator, FormatChecker
from openapi_spec_validator import validate
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

SPEC = Path(__file__).resolve().parents[1] / "docs/api/openapi.yaml"
BASE = "urn:trer:openapi"
METHODS = {"get", "post", "put", "patch", "delete", "head", "options", "trace"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pointer(doc, ref):
    require(isinstance(ref, str) and ref.startswith("#/"), f"Only local refs allowed: {ref}")
    target = doc
    try:
        for token in ref[2:].split("/"):
            target = target[token.replace("~1", "/").replace("~0", "~")]
    except (KeyError, TypeError) as error:
        raise ValueError(f"Unresolved ref: {ref}") from error
    return target


def nodes(value):
    yield value
    if isinstance(value, dict):
        for child in value.values():
            yield from nodes(child)
    elif isinstance(value, list):
        for child in value:
            yield from nodes(child)


def check(doc):
    # Ref policy before the specification validator: never fetch remote references.
    refs = [node["$ref"] for node in nodes(doc) if isinstance(node, dict) and "$ref" in node]
    for ref in refs:
        pointer(doc, ref)
    validate(doc)
    require(doc["openapi"].startswith("3.1."), "Expected OpenAPI 3.1")
    require(doc["x-design-review"]["contractState"] == "REVIEW_DRAFT_V0_2_NOT_BANK_APPROVED",
            "Contract must remain a review draft")
    schemas = doc["components"]["schemas"]
    # Place OpenAPI's component schemas under a JSON Schema resource, rewrite local refs
    # to its absolute URI; no network retrieval.
    registry = Registry().with_resource(BASE, Resource(
        contents={"$schema": "https://json-schema.org/draft/2020-12/schema", "components": {"schemas": schemas}},
        specification=DRAFT202012))
    def example(schema, value, location):
        validator = Draft202012Validator(
            {"$id": BASE, **schema, "components": {"schemas": schemas}},
            registry=registry, format_checker=FormatChecker())
        errors = sorted(validator.iter_errors(value), key=lambda error: str(error.path))
        require(not errors, f"{location}: " + "; ".join(
            f"{'/'.join(map(str, e.path))}: {e.message}" for e in errors))

    for name, schema in schemas.items():
        Draft202012Validator.check_schema(schema)
    operation_ids = set()
    count = 0

    def media_examples(content, label, status=None):
        nonlocal count
        require(content, f"Missing content: {label}")
        for media, item in content.items():
            require("schema" in item, f"Missing schema: {label} {media}")
            schema = item["schema"]
            Draft202012Validator.check_schema(schema)
            samples = item.get("examples", {})
            if "example" in item:
                samples = {"inline": {"value": item["example"]}}
            require(samples, f"Missing examples: {label} {media}")
            for name, entry in samples.items():
                if "$ref" in entry:
                    entry = pointer(doc, entry["$ref"])
                require("value" in entry, f"Missing inline value: {label}/{name}")
                value = entry["value"]
                example(schema, value, f"{label}/{media}/{name}")
                if media == "application/problem+json" and status and status.isdigit():
                    require(value.get("status") == int(status), f"Problem status mismatch: {label}/{name}")
                count += 1

    for path, path_item in doc["paths"].items():
        require(path.startswith("/api/v1/"), f"Not a versioned API path: {path}")
        for method, op in path_item.items():
            if method not in METHODS:
                continue
            label = f"{method.upper()} {path}"
            op_id = op.get("operationId")
            require(op_id and op_id not in operation_ids, f"Missing or duplicate operationId: {label}")
            operation_ids.add(op_id)
            require(op.get("summary"), f"Missing summary: {label}")
            require(op.get("x-review-state") == "PROPOSED_NOT_APPROVED", f"Review-state drift: {label}")
            require(op.get("security"), f"Missing operation security declaration: {label}")
            declared = path_item.get("parameters", []) + op.get("parameters", [])
            declared = [pointer(doc, p["$ref"]) if "$ref" in p else p for p in declared]
            actual = {p["name"] for p in declared if p.get("in") == "path" and p.get("required") is True}
            require(actual == set(re.findall(r"\{([^}]+)\}", path)), f"Path parameters mismatch: {label}")
            responses = op["responses"]
            require(any(str(status).startswith("2") for status in responses), f"No success response: {label}")
            for status, response in responses.items():
                if "$ref" in response:
                    response = pointer(doc, response["$ref"])
                if "content" in response:
                    media_examples(response["content"], f"{label} {status}", str(status))
                else:
                    require(str(status) in {"204", "304"}, f"Missing response content: {label} {status}")
            if "requestBody" in op:
                body = op["requestBody"]
                if "$ref" in body:
                    body = pointer(doc, body["$ref"])
                media_examples(body["content"], f"{label} request")
    # Existing component examples have an explicit schema binding, even if not referenced.
    for name, entry in doc["components"].get("examples", {}).items():
        bindings = {"CreateBatch": "CreateBatchRequest", "ProblemValidation": "ApiProblem"}
        require(name in bindings, f"Add schema binding for component example {name}")
        example({"$ref": f"#/components/schemas/{bindings[name]}"}, entry["value"], name)
        count += 1
    return {"paths": len(doc["paths"]), "operations": len(operation_ids), "schemas": len(schemas),
            "refs": len(refs), "examples": count, "review_state": "NOT_BANK_APPROVED"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--spec", type=Path, default=SPEC)
    args = parser.parse_args()
    try:
        result = check(yaml.safe_load(args.spec.read_text(encoding="utf-8-sig")))
    except Exception as error:
        parser.exit(1, f"Contract FAIL: {error}\n")
    print("Contract PASS: " + json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
