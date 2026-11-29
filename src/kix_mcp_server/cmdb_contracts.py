"""Bounded JSON contract parsing, independent of optional source adapters."""

import json

from kix_mcp_server.cmdb_intake import MAX_INPUT_BYTES, IntakeError, invalid_constant, unique_object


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
