"""Closed, ordered tool registry; only selected modules are imported."""

from dataclasses import dataclass
from importlib import import_module
from typing import Literal

from mcp.types import ToolAnnotations

ModuleName = Literal[
    "connection",
    "tickets",
    "ticket_attachments",
    "ticket_history",
    "assets",
    "contacts",
    "organisations",
    "ticket_asset_links",
    "faq",
    "faq_categories",
    "ticket_create",
    "ticket_notes",
    "ticket_states",
    "asset_create",
    "asset_update",
    "asset_links",
    "link_writes",
    "ticket_fields",
]
# Opt-in modules are importable only through an explicit selection, never by default.
OPT_IN_MODULES: tuple[ModuleName, ...] = ("asset_links", "link_writes", "ticket_fields")
DEFAULT_MODULES: tuple[ModuleName, ...] = tuple(
    name for name in ModuleName.__args__ if name not in OPT_IN_MODULES
)


@dataclass(frozen=True)
class ToolGroup:
    name: ModuleName
    module: str
    tools: tuple[str, ...]
    open_world: bool = True


TOOL_GROUPS = (
    ToolGroup("connection", "connection", ("kix_check_connection",)),
    ToolGroup(
        "tickets",
        "tickets",
        ("kix_list_tickets", "kix_get_ticket", "kix_search_tickets", "kix_list_ticket_articles"),
    ),
    ToolGroup("tickets", "ticket_catalogs", ("kix_list_ticket_catalogs",)),
    ToolGroup("ticket_attachments", "attachments", ("kix_list_ticket_article_attachments",)),
    ToolGroup("ticket_history", "history", ("kix_list_ticket_history", "kix_get_ticket_timeline")),
    ToolGroup("assets", "assets", ("kix_list_assets", "kix_search_assets", "kix_get_asset")),
    ToolGroup("assets", "asset_details", ("kix_get_asset_schema", "kix_get_asset_attributes")),
    ToolGroup(
        "assets",
        "asset_catalogs",
        (
            "kix_list_asset_classes",
            "kix_list_asset_deployment_states",
            "kix_list_asset_incident_states",
        ),
    ),
    ToolGroup("assets", "asset_choices", ("kix_list_asset_field_choices",)),
    ToolGroup("assets", "asset_identity", ("kix_identify_asset", "kix_identify_asset_by_number")),
    ToolGroup(
        "contacts",
        "contacts",
        ("kix_list_contacts", "kix_search_contacts", "kix_get_contact", "kix_get_ticket_contact"),
    ),
    ToolGroup(
        "organisations",
        "organisations",
        (
            "kix_list_organisations",
            "kix_search_organisations",
            "kix_get_organisation",
            "kix_get_contact_organisations",
        ),
    ),
    ToolGroup(
        "ticket_asset_links",
        "links",
        ("kix_list_ticket_asset_links", "kix_list_asset_ticket_links"),
    ),
    ToolGroup("asset_links", "links", ("kix_list_asset_relations",)),
    ToolGroup(
        "faq", "faq", ("kix_list_faq_articles", "kix_search_faq_articles", "kix_get_faq_article")
    ),
    ToolGroup(
        "faq_categories", "faq_categories", ("kix_list_faq_categories", "kix_get_faq_category")
    ),
    ToolGroup("ticket_create", "creation", ("kix_prepare_ticket",), open_world=False),
    ToolGroup("ticket_create", "creation", ("kix_create_ticket",)),
    ToolGroup("ticket_notes", "notes", ("kix_prepare_ticket_note", "kix_add_ticket_note")),
    ToolGroup("ticket_states", "states", ("kix_prepare_ticket_state", "kix_set_ticket_state")),
    ToolGroup("asset_create", "asset_validation", ("kix_validate_asset",)),
    ToolGroup("asset_update", "asset_validation", ("kix_validate_asset_update",)),
    ToolGroup("asset_create", "asset_writes", ("kix_prepare_asset", "kix_create_asset")),
    ToolGroup("asset_update", "asset_writes", ("kix_prepare_asset_update", "kix_update_asset")),
    ToolGroup(
        "link_writes",
        "link_writes",
        ("kix_prepare_link", "kix_create_link", "kix_prepare_link_removal", "kix_remove_link"),
    ),
    ToolGroup(
        "ticket_fields", "ticket_fields", ("kix_prepare_ticket_fields", "kix_set_ticket_fields")
    ),
)


def register_modules(server, selected: tuple[ModuleName, ...]) -> None:
    for group in TOOL_GROUPS:
        if group.name not in selected:
            continue
        module = import_module("kix_mcp_server.tools." + group.module)
        for name in group.tools:
            server.tool(
                annotations=ToolAnnotations(
                    readOnlyHint=False,
                    destructiveHint=False,
                    idempotentHint=False,
                    openWorldHint=group.open_world,
                )
            )(getattr(module, name))
