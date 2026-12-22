"""F1 link writes: allowlist, fresh checks, independent approval and durable uncertainty."""

import json

import httpx
import pytest
from fastmcp import Client

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.server import create_server
from kix_mcp_server.writes import link_cli, link_ops, link_store
from kix_mcp_server.writes.link_store import approve_link_plan

MODULES = ("link_writes",)
CREATE = {
    "source_object": "Ticket",
    "source_id": 5,
    "target_object": "ConfigItem",
    "target_id": 1,
    "link_type": "Normal",
}
TYPES = {"Ticket-ConfigItem": ["Normal"], "ConfigItem-ConfigItem": ["DependsOn"]}


@pytest.fixture
def kix(monkeypatch):
    for key, value in {
        "ENABLED": "true",
        "LINKS_ENABLED": "true",
        "BASE_URL": "https://example.invalid/api/v1",
        "USERNAME": "writer",
        "PASSWORD": "synthetic",
        "LINK_TYPES": json.dumps(TYPES),
    }.items():
        monkeypatch.setenv("KIX_WRITE_" + key, value)
    data = dict(
        requests=[],
        objects={
            ("Ticket", 5): {"TicketID": 5, "TicketNumber": "SYN-5", "Title": "Synthetic"},
            ("ConfigItem", 1): {"ConfigItemID": 1, "Number": "A-1", "Name": "Server"},
            ("ConfigItem", 2): {"ConfigItemID": 2, "Number": "A-2", "Name": "Storage"},
        },
        links={},
        next_id=10,
        post_status=201,
        post_body=None,
        delete_status=204,
        after_post=None,
        keep_after_delete=False,
        list_override=None,
        on_request=None,
    )

    def link_json(link_id):
        return {"ID": link_id, **data["links"][link_id]}

    def handler(request):
        data["requests"].append(request)
        if data["on_request"]:
            data["on_request"](request)
        path = request.url.path.removeprefix("/api/v1/")
        if path == "auth":
            return httpx.Response(201, json={"Token": "synthetic"})
        if path == "session":
            return httpx.Response(204)
        if path.startswith("tickets/"):
            raw = data["objects"].get(("Ticket", int(path.split("/")[1])))
            return httpx.Response(200, json={"Ticket": raw}) if raw else httpx.Response(404)
        if path.startswith("cmdb/configitems/"):
            raw = data["objects"].get(("ConfigItem", int(path.split("/")[2])))
            if isinstance(raw, int):
                return httpx.Response(raw)
            return httpx.Response(200, json={"ConfigItem": raw}) if raw else httpx.Response(404)
        if path == "links" and request.method == "GET":
            assert "Type" not in request.url.params["search"]
            # The override stands for the source scan; CREATE links from a Ticket.
            if data["list_override"] is not None and '"Ticket"' in request.url.params["search"]:
                return httpx.Response(200, json={"Link": data["list_override"]})
            search = json.loads(request.url.params["search"])["Link"]["AND"]
            kind, object_id = search[0]["Value"], int(search[1]["Value"])
            rows = [
                link_json(i)
                for i, link in data["links"].items()
                if (kind, object_id)
                in {
                    (link["SourceObject"], link["SourceKey"]),
                    (link["TargetObject"], link["TargetKey"]),
                }
            ]
            return httpx.Response(200, json={"Link": rows})
        if path == "links" and request.method == "POST":
            body = json.loads(request.content)["Link"]
            if data["post_status"] != 201:
                return httpx.Response(data["post_status"], json={})
            link_id = data["next_id"]
            data["next_id"] += 1
            data["links"][link_id] = {
                "SourceObject": body["SourceObject"],
                "SourceKey": int(body["SourceKey"]),
                "TargetObject": body["TargetObject"],
                "TargetKey": int(body["TargetKey"]),
                "Type": body["Type"],
            }
            if data["after_post"]:
                data["after_post"](link_id)
            return httpx.Response(201, json=data["post_body"] or {"LinkID": link_id})
        if path.startswith("links/"):
            link_id = int(path.split("/")[1])
            if request.method == "DELETE":
                if data["delete_status"] == 204 and not data["keep_after_delete"]:
                    data["links"].pop(link_id, None)
                return httpx.Response(data["delete_status"])
            if link_id not in data["links"]:
                return httpx.Response(404)
            return httpx.Response(200, json={"Link": link_json(link_id)})
        raise AssertionError(path)

    from kix_mcp_server.api.link_writes import LinkWriteClient

    monkeypatch.setattr(
        "kix_mcp_server.writes.link_ops.LinkWriteClient",
        lambda settings: LinkWriteClient(settings, transport=httpx.MockTransport(handler)),
    )
    return data


def args(plan):
    return {key: plan[key] for key in ("plan_id", "sha256")}


def writes(data):
    return [r for r in data["requests"] if r.method in ("POST", "DELETE") and "links" in str(r.url)]


async def call(client, tool, arguments, error=False):
    result = await client.call_tool(tool, arguments, raise_on_error=not error)
    return result if error else result.structured_content


async def test_opt_in_only_and_disabled_by_default():
    async with Client(create_server()) as c:
        assert "kix_prepare_link" not in [t.name for t in await c.list_tools()]
    async with Client(create_server(modules=MODULES)) as c:
        for tool, arguments in [
            ("kix_prepare_link", CREATE),
            ("kix_create_link", {"plan_id": "a" * 32, "sha256": "b" * 64}),
            ("kix_prepare_link_removal", {"link_id": 3}),
            ("kix_remove_link", {"plan_id": "a" * 32, "sha256": "b" * 64}),
        ]:
            r = await call(c, tool, arguments, error=True)
            assert r.is_error and "disabled locally" in r.content[0].text


async def test_create_preview_approve_execute_verify_and_replay(kix):
    async with Client(create_server(modules=MODULES)) as c:
        plan = await call(c, "kix_prepare_link", CREATE)
        assert plan["operation"] == "create_link" and plan["link_id"] is None
        assert plan["source"]["number"] == "SYN-5" and plan["target"]["name"] == "Server"
        assert not writes(kix)
        r = await call(c, "kix_create_link", args(plan), error=True)
        assert r.is_error and not writes(kix)
        approve_link_plan(plan["plan_id"], plan["sha256"])
        receipt = await call(c, "kix_create_link", args(plan))
        assert receipt == {
            "operation": "create_link",
            "plan_id": plan["plan_id"],
            "link_id": 10,
            "replayed": False,
        }
        post = writes(kix)[0]
        assert json.loads(post.content) == {
            "Link": {
                "SourceObject": "Ticket",
                "SourceKey": "5",
                "TargetObject": "ConfigItem",
                "TargetKey": "1",
                "Type": "Normal",
            }
        }
        before = len(kix["requests"])
        again = await call(c, "kix_create_link", args(plan))
        assert again["replayed"] is True and len(kix["requests"]) == before
        duplicate = await call(c, "kix_prepare_link", CREATE, error=True)
        assert "already exists" in duplicate.content[0].text
        swapped = dict(
            CREATE,
            source_object="ConfigItem",
            source_id=1,
            target_object="Ticket",
            target_id=5,
        )
        r = await call(c, "kix_prepare_link", swapped, error=True)
        assert "allowlist" in r.content[0].text


async def test_remove_binds_link_and_verifies_404_then_replays(kix):
    kix["links"][3] = dict(
        SourceObject="ConfigItem",
        SourceKey=1,
        TargetObject="ConfigItem",
        TargetKey=2,
        Type="DependsOn",
    )
    async with Client(create_server(modules=MODULES)) as c:
        plan = await call(c, "kix_prepare_link_removal", {"link_id": 3})
        assert plan["operation"] == "remove_link" and plan["link_id"] == 3
        assert plan["link_type"] == "DependsOn"
        approve_link_plan(plan["plan_id"], plan["sha256"])
        receipt = await call(c, "kix_remove_link", args(plan))
        assert receipt["link_id"] == 3 and 3 not in kix["links"]
        assert (await call(c, "kix_remove_link", args(plan)))["replayed"] is True
        wrong = await call(c, "kix_create_link", args(plan), error=True)
        assert "not a plan for this link operation" in wrong.content[0].text


async def test_policy_and_input_rejections(kix):
    async with Client(create_server(modules=MODULES)) as c:
        for change, text in [
            ({"link_type": "Other"}, "allowlist"),
            ({"target_object": "Ticket", "target_id": 5}, "allowlist"),
            ({"target_id": 99}, "not found"),
        ]:
            r = await call(c, "kix_prepare_link", dict(CREATE, **change), error=True)
            assert r.is_error and text in r.content[0].text
        same = dict(
            CREATE, source_object="ConfigItem", source_id=1, link_type="DependsOn", target_id=1
        )
        r = await call(c, "kix_prepare_link", same, error=True)
        assert "Self links" in r.content[0].text
        r = await call(c, "kix_prepare_link_removal", {"link_id": 77}, error=True)
        assert "not found" in r.content[0].text
        kix["links"][4] = dict(
            SourceObject="Ticket",
            SourceKey=5,
            TargetObject="FAQArticle",
            TargetKey=1,
            Type="Normal",
        )
        r = await call(c, "kix_prepare_link_removal", {"link_id": 4}, error=True)
        assert "writable" in r.content[0].text
        kix["links"][4] = dict(
            SourceObject="Ticket", SourceKey=5, TargetObject="ConfigItem", TargetKey=1, Type="X"
        )
        r = await call(c, "kix_prepare_link_removal", {"link_id": 4}, error=True)
        assert "allowlist" in r.content[0].text
    assert not writes(kix)


async def test_scan_guards(kix):
    async with Client(create_server(modules=MODULES)) as c:
        for rows, text in [
            ({"bad": 1}, "invalid link list"),
            ([{"ID": 1}], "invalid link list"),
            (
                [
                    dict(
                        ID=i,
                        SourceObject="Ticket",
                        SourceKey=5,
                        TargetObject="FAQArticle",
                        TargetKey=i,
                        Type="Normal",
                    )
                    for i in range(1, 202)
                ],
                "Too many",
            ),
            (
                [
                    dict(
                        ID=1,
                        SourceObject="ConfigItem",
                        SourceKey=7,
                        TargetObject="ConfigItem",
                        TargetKey=8,
                        Type="Normal",
                    )
                ],
                "not bound",
            ),
        ]:
            kix["list_override"] = rows
            r = await call(c, "kix_prepare_link", CREATE, error=True)
            assert text in r.content[0].text
        kix["list_override"] = [
            dict(
                ID=2,
                SourceObject="Ticket",
                SourceKey=5,
                TargetObject="FAQArticle",
                TargetKey=1,
                Type="Normal",
            )
        ]
        assert (await call(c, "kix_prepare_link", CREATE))["operation"] == "create_link"


async def prepared(c, kix, tool="kix_prepare_link", arguments=CREATE):
    plan = await call(c, tool, arguments)
    approve_link_plan(plan["plan_id"], plan["sha256"])
    return plan


async def test_fresh_checks_block_before_any_write(kix):
    async with Client(create_server(modules=MODULES)) as c:
        plan = await prepared(c, kix)
        kix["objects"][("ConfigItem", 1)]["Name"] = "Renamed"
        r = await call(c, "kix_create_link", args(plan), error=True)
        assert "changed since preview" in r.content[0].text
        kix["objects"][("ConfigItem", 1)]["Name"] = "Server"
        kix["links"][1] = dict(
            SourceObject="ConfigItem",
            SourceKey=1,
            TargetObject="Ticket",
            TargetKey=5,
            Type="Normal",
        )
        r = await call(c, "kix_create_link", args(plan), error=True)
        assert "now exists" in r.content[0].text
        kix["links"].clear()
        kix["links"][3] = dict(
            SourceObject="Ticket",
            SourceKey=5,
            TargetObject="ConfigItem",
            TargetKey=1,
            Type="Normal",
        )
        removal = await prepared(c, kix, "kix_prepare_link_removal", {"link_id": 3})
        kix["links"][3]["TargetKey"] = 2
        r = await call(c, "kix_remove_link", args(removal), error=True)
        assert "changed since preview" in r.content[0].text
    assert not writes(kix)


async def test_uncertain_outcomes_block_retries(kix):
    async with Client(create_server(modules=MODULES)) as c:
        plan = await prepared(c, kix)
        kix["post_status"] = 500
        r = await call(c, "kix_create_link", args(plan), error=True)
        assert r.is_error
        r = await call(c, "kix_create_link", args(plan), error=True)
        assert "uncertain" in r.content[0].text
        kix["post_status"] = 201
        other = await prepared(c, kix, arguments=dict(CREATE, target_id=2))
        assert other["target"]["object_id"] == 2
        blocked = await prepared(c, kix)
        r = await call(c, "kix_create_link", args(blocked), error=True)
        assert "unresolved outcome" in r.content[0].text


@pytest.mark.parametrize(
    "setup, text",
    [
        (lambda d: d.update(post_body={"LinkID": "x"}), "valid link ID"),
        (
            lambda d: d.update(after_post=lambda i: d["links"][i].update(Type="Other")),
            "not confirmed",
        ),
    ],
)
async def test_create_verification_failures_are_uncertain(kix, setup, text):
    setup(kix)
    async with Client(create_server(modules=MODULES)) as c:
        plan = await prepared(c, kix)
        r = await call(c, "kix_create_link", args(plan), error=True)
        assert text in r.content[0].text


@pytest.mark.parametrize(
    "change, text",
    [({"keep_after_delete": True}, "still readable"), ({"delete_status": 500}, "Unexpected")],
)
async def test_remove_verification_failures(kix, change, text):
    kix["links"][3] = dict(
        SourceObject="Ticket", SourceKey=5, TargetObject="ConfigItem", TargetKey=1, Type="Normal"
    )
    kix.update(change)
    async with Client(create_server(modules=MODULES)) as c:
        plan = await prepared(c, kix, "kix_prepare_link_removal", {"link_id": 3})
        r = await call(c, "kix_remove_link", args(plan), error=True)
        assert text in r.content[0].text


async def test_remove_reread_error_other_than_404_is_uncertain(kix, monkeypatch):
    kix["links"][3] = dict(
        SourceObject="Ticket", SourceKey=5, TargetObject="ConfigItem", TargetKey=1, Type="Normal"
    )
    async with Client(create_server(modules=MODULES)) as c:
        plan = await prepared(c, kix, "kix_prepare_link_removal", {"link_id": 3})
        from kix_mcp_server.api.errors import KixHTTPError
        from kix_mcp_server.api.link_writes import LinkWriteClient

        original = LinkWriteClient.get_link
        calls = []

        async def get_link(self, value):
            calls.append(value)
            if len(calls) > 1:
                raise KixHTTPError("KIX authentication failed or permission was denied.", 403)
            return await original(self, value)

        monkeypatch.setattr(LinkWriteClient, "get_link", get_link)
        r = await call(c, "kix_remove_link", args(plan), error=True)
        assert "permission was denied" in r.content[0].text
        r = await call(c, "kix_remove_link", args(plan), error=True)
        assert "uncertain" in r.content[0].text


async def test_lock_contention_and_cli_main(kix, monkeypatch):
    import fcntl
    import runpy
    import sys

    async with Client(create_server(modules=MODULES)) as c:
        plan = await call(c, "kix_prepare_link", CREATE)
    with link_store.file_lock(plan["plan_id"]):
        with pytest.raises(KixError, match="holds this lock"):
            with link_store.file_lock(plan["plan_id"]):
                pass
    assert fcntl
    monkeypatch.setattr(sys, "argv", ["kix-link-write", "show", "--plan-id", plan["plan_id"]])
    with pytest.warns(RuntimeWarning), pytest.raises(SystemExit) as exit_info:
        runpy.run_module("kix_mcp_server.writes.link_cli", run_name="__main__")
    assert exit_info.value.code == 0


async def test_store_binding_expiry_and_approval_rules(kix, monkeypatch):
    async with Client(create_server(modules=MODULES)) as c:
        plan = await call(c, "kix_prepare_link", CREATE)
        fresh = await call(c, "kix_prepare_link", dict(CREATE, target_id=2))
    with pytest.raises(KixError, match="binding changed"):
        approve_link_plan(plan["plan_id"], "0" * 64)
    approve_link_plan(plan["plan_id"], plan["sha256"])
    with pytest.raises(FileExistsError):
        approve_link_plan(plan["plan_id"], plan["sha256"])
    path = link_store.path_for(plan["plan_id"])
    stored = link_store.StoredLinkPlan.model_validate_json(path.read_text())
    path.write_text(stored.model_copy(update={"status": "pending"}).model_dump_json())
    with pytest.raises(KixError, match="Only an unused"):
        approve_link_plan(plan["plan_id"], plan["sha256"])
    monkeypatch.setattr(link_store.time, "time", lambda: fresh["expires_at"] + 1)
    with pytest.raises(KixError, match="expired"):
        approve_link_plan(fresh["plan_id"], fresh["sha256"])


async def test_stored_id_mismatch_and_wrong_approval(kix):
    async with Client(create_server(modules=MODULES)) as c:
        plan = await call(c, "kix_prepare_link", CREATE)
        other = await call(c, "kix_prepare_link", dict(CREATE, target_id=2))
        path = link_store.path_for(plan["plan_id"])
        path.write_text(link_store.path_for(other["plan_id"]).read_text())
        with pytest.raises(KixError, match="does not match"):
            link_store.inspect_link_plan(plan["plan_id"])
        approve_link_plan(other["plan_id"], other["sha256"])
        approval = link_store.directory() / f"{other['plan_id']}.approval.json"
        approval.write_text(json.dumps({"plan_id": other["plan_id"], "sha256": "c" * 64}))
        approval.chmod(0o600)
        r = await call(c, "kix_create_link", args(other), error=True)
        assert "approval does not match" in r.content[0].text


async def test_confirmed_receipt_integrity(kix):
    async with Client(create_server(modules=MODULES)) as c:
        plan = await prepared(c, kix)
        await call(c, "kix_create_link", args(plan))
        path = link_store.path_for(plan["plan_id"])
        stored = link_store.StoredLinkPlan.model_validate_json(path.read_text())
        path.write_text(stored.model_copy(update={"link_id": 99}).model_dump_json())
        r = await call(c, "kix_create_link", args(plan), error=True)
        assert "incomplete identifiers" in r.content[0].text


def test_cli_show_approve_and_failure(kix, capsys, monkeypatch):
    import asyncio

    plan = asyncio.run(link_ops.prepare_link(**CREATE)).model_dump(mode="json")
    assert link_cli.main(["show", "--plan-id", plan["plan_id"]]) == 0
    assert json.loads(capsys.readouterr().out)["plan_id"] == plan["plan_id"]
    assert link_cli.main(["approve", "--plan-id", plan["plan_id"], "--sha256", plan["sha256"]]) == 0
    assert json.loads(capsys.readouterr().out)["approved"] is True
    assert link_cli.main(["show", "--plan-id", "z" * 32]) == 2
    assert "no KIX connection" in capsys.readouterr().err


def test_settings_validation_and_workbench(monkeypatch):
    from kix_mcp_server import workbench_config
    from kix_mcp_server.link_write_config import LinkWriteSettings

    base = dict(base_url="https://example.invalid/api/v1", username="w", password="p")
    for bad in [
        {"Ticket-ConfigItem": []},
        {"Ticket-ConfigItem": ["a", "a"]},
        {"Ticket-ConfigItem": [" a"]},
    ]:
        with pytest.raises(ValueError):
            LinkWriteSettings(**base, link_types=bad)
    monkeypatch.setattr(workbench_config, "_active", object())
    with pytest.raises(KixError, match="workbench"):
        link_store.settings("create_link")


def test_models_reject_inconsistent_plans():
    from kix_mcp_server.models.link_writes import LinkEnd, LinkProposal

    common = dict(
        plan_id="a" * 32,
        target_url="https://example.invalid/api/v1",
        writer_login="w",
        expires_at=1,
        link_type="Normal",
    )
    ticket, asset = (
        LinkEnd(object_type="Ticket", object_id=1),
        LinkEnd(object_type="ConfigItem", object_id=1),
    )
    for operation, source, target, link_id in [
        ("create_link", ticket, asset, 3),
        ("remove_link", ticket, asset, None),
        ("create_link", asset, asset, None),
        ("create_link", ticket, LinkEnd(object_type="Ticket", object_id=2), None),
    ]:
        with pytest.raises(ValueError):
            LinkProposal(
                **common, operation=operation, source=source, target=target, link_id=link_id
            )


async def test_client_rejects_invalid_ids_and_mismatched_link(kix):
    from kix_mcp_server.api.errors import KixError
    from kix_mcp_server.api.link_writes import link_id
    from kix_mcp_server.link_write_config import LinkWriteSettings

    with pytest.raises(KixError):
        link_id(0)
    kix["links"][4] = dict(
        SourceObject="Ticket", SourceKey=5, TargetObject="ConfigItem", TargetKey=1, Type="N"
    )
    async with link_ops.LinkWriteClient(LinkWriteSettings()) as client:
        with pytest.raises(KixError):
            await client.read_end("Ticket", 0)

        def redirect(request):
            if request.url.path.endswith("/links/3"):
                request.url = request.url.copy_with(path="/api/v1/links/4")

        kix["on_request"] = redirect
        with pytest.raises(KixError, match="different link"):
            await client.get_link(3)


def _link(source_kind, source_id, target_kind, target_id, link_type="DependsOn"):
    return dict(
        SourceObject=source_kind,
        SourceKey=source_id,
        TargetObject=target_kind,
        TargetKey=target_id,
        Type=link_type,
    )


HOSTED = {
    "source_object": "ConfigItem",
    "source_id": 1,
    "target_object": "ConfigItem",
    "target_id": 2,
    "link_type": "DependsOn",
}


def _end(object_id, number, name):
    return dict(object_type="ConfigItem", object_id=object_id, number=number, name=name)


def _assets(kix, *ids):
    for i in ids:
        kix["objects"][("ConfigItem", i)] = {
            "ConfigItemID": i,
            "Number": f"A-{i}",
            "Name": f"asset-{i}",
        }


async def test_preview_shows_what_both_ends_are_already_linked_to(kix):
    _assets(kix, 3, 4)
    kix["links"][3] = _link("ConfigItem", 1, "ConfigItem", 3)
    kix["links"][4] = _link("ConfigItem", 4, "ConfigItem", 2)
    # A ticket on the asset says nothing about a new asset relation and is left out.
    kix["links"][5] = _link("Ticket", 5, "ConfigItem", 1, "Normal")
    async with Client(create_server(modules=MODULES)) as c:
        plan = await call(c, "kix_prepare_link", HOSTED)
        assert plan["existing_complete"] is True
        assert plan["existing"] == [
            dict(
                end="source",
                link_id=3,
                link_type="DependsOn",
                source=_end(1, "A-1", "Server"),
                target=_end(3, "A-3", "asset-3"),
            ),
            dict(
                end="target",
                link_id=4,
                link_type="DependsOn",
                source=_end(4, "A-4", "asset-4"),
                target=_end(2, "A-2", "Storage"),
            ),
        ]
        shown = link_store.inspect_link_plan(plan["plan_id"])
        assert [(e.source.name, e.target.name) for e in shown.existing] == [
            ("Server", "asset-3"),
            ("asset-4", "Storage"),
        ]
        removal = await call(c, "kix_prepare_link_removal", {"link_id": 3})
        assert removal["existing"] == [] and removal["existing_complete"] is None


async def test_preview_marks_an_unreadable_peer_instead_of_failing(kix):
    kix["links"][3] = _link("ConfigItem", 1, "ConfigItem", 9)
    async with Client(create_server(modules=MODULES)) as c:
        plan = await call(c, "kix_prepare_link", HOSTED)
        (entry,) = plan["existing"]
        assert entry["source"]["name"] == "Server"
        assert entry["target"] == _end(9, None, None)
        assert plan["existing_complete"] is True


async def test_preview_caps_the_list_and_says_so(kix):
    ids = range(100, 100 + link_ops.SHOWN_PER_END + 1)
    _assets(kix, *ids)
    for i in ids:
        kix["links"][i] = _link("ConfigItem", i, "ConfigItem", 2)
    async with Client(create_server(modules=MODULES)) as c:
        plan = await call(c, "kix_prepare_link", HOSTED)
        assert len(plan["existing"]) == link_ops.SHOWN_PER_END
        assert plan["existing_complete"] is False


async def test_busy_target_does_not_block_the_new_link(kix):
    # A room or a network may carry more links than the duplicate scan accepts.
    for i in range(300, 300 + 201):
        kix["links"][i] = _link("ConfigItem", i, "ConfigItem", 2)
    async with Client(create_server(modules=MODULES)) as c:
        plan = await call(c, "kix_prepare_link", HOSTED)
        assert plan["existing"] == [] and plan["existing_complete"] is False


async def test_preview_does_not_hide_a_lost_session_on_a_neighbour(kix):
    kix["links"][3] = _link("ConfigItem", 1, "ConfigItem", 9)
    kix["objects"][("ConfigItem", 9)] = 401
    async with Client(create_server(modules=MODULES)) as c:
        r = await call(c, "kix_prepare_link", HOSTED, error=True)
        assert r.is_error
