"""Conservative systemanalyse draft adapter; never infer evidence dates from prose."""

import hashlib
import json
import re

import yaml

from kix_mcp_server.cmdb_intake import MAX_INPUT_BYTES, IntakeError, invalid_constant, unique_object
from kix_mcp_server.models.cmdb_intake import Evidence, Fact, IntakeManifest
from kix_mcp_server.models.cmdb_reconcile import ExportReview


def parse_model(raw: bytes, model):
    if len(raw) > MAX_INPUT_BYTES:
        raise IntakeError("CMDB input exceeds the permitted size.")
    try:
        data = json.loads(
            raw.decode("utf-8"), object_pairs_hook=unique_object, parse_constant=invalid_constant
        )
        return model.model_validate(data)
    except (ValueError, RecursionError):
        raise IntakeError("Invalid local CMDB contract, review or binding.") from None


class DraftLoader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        result = {}
        for keynode, valuenode in node.value:
            key = self.construct_object(keynode, deep=deep)
            if not isinstance(key, str) or key == "<<" or key in result:
                raise ValueError("Invalid or duplicate YAML mapping key")
            result[key] = self.construct_object(valuenode, deep=deep)
        return result


def parse_draft(raw: bytes) -> dict:
    if len(raw) > MAX_INPUT_BYTES:
        raise IntakeError("CMDB input exceeds the permitted size.")
    try:
        text = raw.decode("utf-8")
        # Count before constructing objects; no aliases or explicit tags of any kind.
        depth = 0
        for index, event in enumerate(yaml.parse(text, Loader=yaml.SafeLoader)):
            if (
                index >= 2000
                or isinstance(event, yaml.AliasEvent)
                or getattr(event, "anchor", None)
                or getattr(event, "tag", None)
            ):
                raise ValueError("Unsupported YAML feature")
            if isinstance(event, (yaml.MappingStartEvent, yaml.SequenceStartEvent)):
                depth += 1
                if depth > 12:
                    raise ValueError("YAML depth exceeded")
            elif isinstance(event, (yaml.MappingEndEvent, yaml.SequenceEndEvent)):
                depth -= 1
        data = yaml.load(text, Loader=DraftLoader)
        if (
            not isinstance(data, dict)
            or type(data.get("schema")) is not int
            or data["schema"] != 1
            or not isinstance(data.get("ci"), dict)
        ):
            raise ValueError("Unsupported systemanalyse draft")
        relations = data.get("beziehungen", [])
        if not isinstance(relations, list) or len(relations) > 100:
            raise ValueError("Invalid draft relationships")
        return data
    except (ValueError, TypeError, yaml.YAMLError, RecursionError):
        raise IntakeError("Invalid or unsupported systemanalyse YAML draft.") from None


def _cell(document, path):
    value = document
    for key in path.split("."):
        if not isinstance(value, dict) or key not in value:
            raise IntakeError("Selected systemanalyse field is missing.")
        value = value[key]
    mark = None
    if isinstance(value, dict):
        if set(value) != {"wert", "nachweis"} or not isinstance(value["nachweis"], str):
            raise IntakeError("Unsupported selected systemanalyse field.")
        match = re.match(r"^(G|A|O)(?:$|\s|\()", value["nachweis"])
        mark = match[1] if match else None
        value = value["wert"]
    return value, mark


def export_systemanalyse(raw: bytes, review_raw: bytes) -> tuple[IntakeManifest, dict]:
    review = parse_model(review_raw, ExportReview)
    digest = hashlib.sha256(raw).hexdigest()
    if digest != review.source_sha256:
        raise IntakeError("Systemanalyse review does not match the source digest.")
    document = parse_draft(raw)
    if document["ci"].get("slug") != review.subject.key:
        raise IntakeError("Systemanalyse subject does not match the reviewed identity.")
    facts = []
    for key, path in review.field_map.items():
        value, mark = _cell(document, path)
        proof = review.evidence.get(key)
        unknown = value is None or isinstance(value, str) and (value == "O" or not value.strip())
        if unknown:
            if proof is not None and proof.kind != "O":
                raise IntakeError("Unknown source values cannot be promoted by evidence review.")
            value, proof = None, Evidence(kind="O")
        elif proof is None or proof.kind == "O" or mark is not None and mark != proof.kind:
            raise IntakeError("Selected field needs matching structured evidence review.")
        try:
            facts.append(Fact(key=key, value=value, evidence=proof))
        except ValueError:
            raise IntakeError("Selected field cannot be exported as a bounded CMDB fact.") from None
    source = review.source.model_copy(update={"revision": "sha256:" + digest})
    manifest = IntakeManifest(
        contract_version=1, source=source, subject=review.subject, facts=facts, relations=[]
    )
    return manifest, dict(
        source_sha256=digest,
        review_sha256=hashlib.sha256(review_raw).hexdigest(),
        deferred_relation_count=len(document.get("beziehungen", [])),
        fact_count=len(facts),
        review_required=True,
        ready_for_write=False,
    )
