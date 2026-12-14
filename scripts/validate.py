#!/usr/bin/env python3
"""Validate this repository.

1. `json-schema/schema.json` and `v0.1.0/schema.json` must be byte-identical
   (the second is the copy served at the extension's identifier URL).
2. The schema must itself be a valid JSON Schema draft-07 document.
3. Every file in `examples/` must validate against the extension schema.
4. A set of deliberately malformed documents must be *rejected*, so a passing
   run means the schema discriminates rather than accepts everything.
5. With `--stac`, every example must also validate against the STAC 1.1.0 core
   schema for its `type` (needs network access and `pystac`).

Usage:  python3 scripts/validate.py [--stac]
Needs:  pip install jsonschema       (and pystac for --stac)
"""
import json
import pathlib
import sys

import jsonschema

ROOT = pathlib.Path(__file__).resolve().parent.parent
VERSION = "v0.1.0"

failures = []


def check(ok, label, detail=""):
    print(f"{'ok  ' if ok else 'FAIL'}  {label}{(': ' + detail) if detail and not ok else ''}")
    if not ok:
        failures.append(label)


# 1. the published copy matches the source of truth
src = (ROOT / "json-schema" / "schema.json").read_bytes()
pub = (ROOT / VERSION / "schema.json").read_bytes()
check(src == pub, f"json-schema/schema.json == {VERSION}/schema.json")

schema = json.loads(src)
IDENTIFIER = schema["$id"].rstrip("#")

# 2. the schema is a valid draft-07 schema
try:
    jsonschema.Draft7Validator.check_schema(schema)
    check(True, "schema is valid JSON Schema draft-07")
except jsonschema.exceptions.SchemaError as exc:
    check(False, "schema is valid JSON Schema draft-07", str(exc))

validator = jsonschema.Draft7Validator(schema)

# 3. every example validates against the extension schema
examples = sorted((ROOT / "examples").glob("*.json"))
check(bool(examples), "examples/ is not empty")
for path in examples:
    doc = json.loads(path.read_text())
    errors = sorted(validator.iter_errors(doc), key=lambda e: list(e.path))
    check(
        not errors,
        f"examples/{path.name} validates against the extension schema",
        "; ".join(f"{list(e.path)}: {e.message}" for e in errors[:4]),
    )
    check(
        IDENTIFIER in doc.get("stac_extensions", []),
        f"examples/{path.name} lists the extension in stac_extensions",
    )


# 4. the schema rejects what it is supposed to reject
def collection(**overrides):
    doc = {
        "type": "Collection",
        "stac_version": "1.1.0",
        "stac_extensions": [IDENTIFIER],
        "id": "x",
        "description": "x",
        "license": "proprietary",
        "extent": {"spatial": {"bbox": [[-180, -90, 180, 90]]},
                   "temporal": {"interval": [[None, None]]}},
        "links": [],
        "mosaic:assets": ["visual"],
        "mosaic:slice_property": "x:year",
        "mosaic:slice_type": "integer",
    }
    for key, value in overrides.items():
        if value is None:
            doc.pop(key.replace("__", ":"), None)
        else:
            doc[key.replace("__", ":")] = value
    return doc


NEGATIVE = [
    ("a misspelled mosaic: field",
     collection(mosaic__slice_propery="x:year")),
    ("mosaic:slice_property without mosaic:slice_type",
     collection(mosaic__slice_type=None)),
    ("mosaic:slice_property together with mosaic:slice",
     collection(mosaic__slice=2024, mosaic__series="s")),
    ("mosaic:slice as a string under slice_type integer",
     collection(mosaic__slice_property=None, mosaic__slice="2024", mosaic__series="s")),
    ("mosaic:slice that is not a full date under slice_type date",
     collection(mosaic__slice_property=None, mosaic__slice_type="date",
                mosaic__slice="2024", mosaic__series="s")),
    ("a series member with no mosaic:series",
     collection(mosaic__slice_property=None, mosaic__slice=2024)),
    ("a Collection with no mosaic:assets",
     collection(mosaic__assets=None)),
    ("a Collection that declares nothing but mosaic:assets",
     collection(mosaic__slice_property=None, mosaic__slice_type=None)),
    ("an empty mosaic:assets",
     collection(mosaic__assets=[])),
    ("filter-lang other than cql2-text",
     collection(mosaic__default={"filter": "a = 1", "filter-lang": "cql2-json"})),
    ("filter-lang without filter",
     collection(mosaic__default={"filter-lang": "cql2-text"})),
    ("an unknown key in mosaic:default",
     collection(mosaic__default={"predicate": "a = 1"})),
    ("a sort direction that is not asc or desc",
     collection(mosaic__default={"sortby": [{"field": "datetime", "direction": "descending"}]})),
    ("mosaic:default.slice as a string under slice_type integer",
     collection(mosaic__default={"slice": "2024"})),
    ("a Catalog with no mosaic:series",
     {"type": "Catalog", "stac_version": "1.1.0", "stac_extensions": [IDENTIFIER],
      "id": "x", "description": "x", "links": [], "mosaic:slice_type": "integer"}),
    ("a Catalog carrying mosaic:slice_property",
     {"type": "Catalog", "stac_version": "1.1.0", "stac_extensions": [IDENTIFIER],
      "id": "x", "description": "x", "links": [], "mosaic:series": "s",
      "mosaic:slice_type": "integer", "mosaic:slice_property": "x:year"}),
    ("an Item (the extension defines no Item fields)",
     {"type": "Feature", "stac_version": "1.1.0", "stac_extensions": [IDENTIFIER],
      "id": "x", "geometry": None, "bbox": None, "properties": {"datetime": None},
      "links": [], "assets": {}, "mosaic:assets": ["visual"]}),
    ("a mosaic: field on an asset other than mosaic:slice",
     collection(assets={"overview": {"href": "./o.tif", "mosaic:assets": ["visual"]}})),
]

check(
    validator.is_valid(collection()),
    "the positive control used by the negative cases is itself valid",
)
for label, doc in NEGATIVE:
    check(not validator.is_valid(doc), f"rejected: {label}")

# 5. optional: STAC core conformance
if "--stac" in sys.argv:
    import pystac.validation

    for path in examples:
        doc = json.loads(path.read_text())
        # Every extension the document declares except this one, whose identifier
        # URL only resolves once the repository is served on GitHub Pages.
        others = [u for u in doc["stac_extensions"] if u != IDENTIFIER]
        try:
            pystac.validation.validate_dict(
                doc,
                stac_version=doc["stac_version"],
                stac_object_type=doc["type"],
                extensions=others,
            )
            check(True, f"examples/{path.name} is a valid STAC {doc['stac_version']}"
                        f" {doc['type']} ({len(others)} other extension schemas)")
        except Exception as exc:  # noqa: BLE001 - report whatever pystac raises
            check(False, f"examples/{path.name} is a valid STAC {doc['stac_version']}"
                         f" {doc['type']}", str(exc)[:400])

print()
if failures:
    print(f"{len(failures)} check(s) failed")
    sys.exit(1)
print("all checks passed")
