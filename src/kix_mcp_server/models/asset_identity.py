"""Bounded identity criteria and evidence; a candidate is never an automatic assignment."""

from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from kix_mcp_server.models.asset_schema import PATH

IdentityText = Annotated[str, Field(strict=True, min_length=1, max_length=2000)]
IdentityPath = Annotated[str, Field(strict=True, min_length=1, max_length=256)]
IdentityValues = Annotated[dict[IdentityPath, IdentityText], Field(max_length=3)]


class AssetIdentityRequest(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", hide_input_in_errors=True)
    class_id: int = Field(gt=0)
    identifiers: IdentityValues = Field(default_factory=dict)
    asset_number: str | None = Field(default=None, min_length=1, max_length=256)

    @field_validator("identifiers")
    @classmethod
    def bounded_paths(cls, value):
        if any(not PATH.fullmatch(path) for path in value):
            raise ValueError("Invalid identity field path")
        return value

    @model_validator(mode="after")
    def criteria(self) -> Self:
        values = list(self.identifiers.values())
        if self.asset_number is not None:
            values.append(self.asset_number)
        if not 1 <= len(values) <= 3 or any(
            not value.strip() or value != value.strip() or not value.isprintable()
            for value in values
        ):
            raise ValueError("Provide 1..3 nonempty printable identifiers without edge whitespace")
        return self

    def terms(self) -> dict[str, str]:
        terms = dict(self.identifiers)
        if self.asset_number is not None:
            terms["@number"] = self.asset_number
        return terms


class IdentityComparison(BaseModel):
    status: Literal["match", "mismatch", "missing"]
    value: str | None = Field(default=None, max_length=2000)


class IdentityCandidate(BaseModel):
    asset_id: int
    asset_number: str | None = None
    name: str | None = None
    status: Literal["verified", "unavailable", "drift", "not_checked"]
    comparisons: dict[str, IdentityComparison] = Field(default_factory=dict)
    all_identifiers_match: bool = False


class IdentitySearch(BaseModel):
    path: str
    candidate_ids: list[int]
    page_limit_reached: bool


class AssetIdentityReport(BaseModel):
    class_id: int
    status: Literal[
        "no_visible_candidate",
        "one_visible_candidate",
        "multiple_visible_candidates",
        "split_matches",
        "incomplete",
    ]
    checks_complete: bool
    searches: list[IdentitySearch]
    candidates: list[IdentityCandidate]
    candidate_limit_reached: bool


def identity_outcome(candidates, terms, incomplete):
    if incomplete:
        return "incomplete"
    matches = sum(candidate.all_identifiers_match for candidate in candidates)
    if matches:
        return "one_visible_candidate" if matches == 1 else "multiple_visible_candidates"
    if all(any(c.comparisons[path].status == "match" for c in candidates) for path in terms):
        return "split_matches"
    return "no_visible_candidate"
