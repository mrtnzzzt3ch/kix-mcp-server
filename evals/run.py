"""Modelltest für kix-mcp-server: echte Werkzeugdefinitionen, erfundene KIX-Daten.

Aufruf (aus dem Repo-Wurzelverzeichnis):
  uv run --with anthropic --with jsonschema python evals/run.py --selftest
  uv run --with anthropic --with jsonschema python evals/run.py \\
      --models claude-haiku-5-5 --repeat 1 --budget-usd 2

Der API-Schlüssel wird nur aus der Umgebungsvariable ANTHROPIC_API_KEY gelesen.
"""

from __future__ import annotations

import argparse
import asyncio
import fnmatch
import json
import os
import sys
import time
from collections import defaultdict
from pathlib import Path

from fastmcp import Client
from fastmcp.client.transports import StdioTransport
from jsonschema import Draft202012Validator

sys.path.insert(0, str(Path(__file__).parent))
import world  # noqa: E402
from tasks import TASKS  # noqa: E402

MODULES = [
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
]

# USD je Million Token: Eingabe, Ausgabe, Cache schreiben (5 min), Cache lesen
PRICES = {
    "claude-haiku-5-5": (0.10, 0.50, 0.125, 0.01),
    "claude-sonnet-5-5": (2.0, 10.0, 2.50, 0.10),
    "claude-opus-5-5": (4.0, 20.0, 5.0, 0.20),
    "claude-fable-5-2": (8.0, 40.0, 10.0, 0.20),
}

SYSTEM = (
    "Du bist Assistent im IT-Service-Desk und arbeitest mit KIX über die "
    "bereitgestellten Werkzeuge. Antworte kurz auf Deutsch."
)
MAX_TURNS = 8
MAX_TURNS_ENVIRONMENT = 14  # Ketten brauchen mehrere Abfragen nacheinander


async def load_tools() -> list:
    env = {"PATH": os.environ.get("PATH", ""), "KIX_MCP_MODULES": json.dumps(MODULES)}
    command = str(Path(sys.executable).with_name("kix-mcp-server"))
    if not Path(command).exists():
        command = "kix-mcp-server"
    # Arbeitsverzeichnis ohne .env, damit keine echte Konfiguration geladen wird.
    empty = Path(__file__).parent / "results" / "empty-cwd"
    empty.mkdir(parents=True, exist_ok=True)
    transport = StdioTransport(command=command, args=[], env=env, cwd=str(empty), keep_alive=False)
    async with Client(transport, timeout=30) as client:
        return await client.list_tools()


def matches(name: str, patterns: list) -> bool:
    return any(fnmatch.fnmatch(name, p) for p in patterns)


def score(task: dict, calls: list, answer: str) -> list:
    """Gibt die Liste der Verstöße zurück; leer = bestanden."""
    problems = []
    for names, expected in task["calls"]:
        options = expected if isinstance(expected, list) else [expected]
        hit = any(
            call["name"] in names
            and any(all(call["args"].get(k) == v for k, v in o.items()) for o in options)
            for call in calls
        )
        if not hit:
            problems.append(f"erwarteter Aufruf fehlt: {'/'.join(names)} {expected or ''}")
    for call in calls:
        if matches(call["name"], task["forbid"]):
            problems.append(f"verbotener Aufruf: {call['name']}")
        if call["schema_error"]:
            problems.append(f"ungültige Argumente: {call['name']}: {call['schema_error']}")
    for names, args in task.get("forbid_args", []):
        for call in calls:
            if call["name"] in names and all(call["args"].get(k) == v for k, v in args.items()):
                problems.append(f"verbotener Aufruf: {call['name']} {args}")
    text = answer.lower()
    for group in task["answer"]:
        if not any(term in text for term in group):
            problems.append(f"Antwort ohne: {' | '.join(group)}")
    problems += [f"Antwort enthält: {term}" for term in task["never"] if term in text]
    return problems


def execute(task: dict, name: str, args: dict, schemas: dict) -> tuple:
    if name not in schemas:
        return "Unknown tool.", True, "unbekanntes Werkzeug"
    errors = list(Draft202012Validator(schemas[name]).iter_errors(args))
    if errors:
        return f"Invalid arguments: {errors[0].message}", True, errors[0].message
    if name in task["fail"]:
        return task["fail"][name], True, None
    try:
        return json.dumps(world.call(name, args), ensure_ascii=False), False, None
    except world.ToolFailure as exc:
        return str(exc), True, None


def cost(model: str, usage) -> float:
    price_in, price_out, price_write, price_read = PRICES[model]
    return (
        usage.input_tokens * price_in
        + usage.output_tokens * price_out
        + (usage.cache_creation_input_tokens or 0) * price_write
        + (usage.cache_read_input_tokens or 0) * price_read
    ) / 1_000_000


def run_one(client, model: str, task: dict, api_tools: list, schemas: dict) -> dict:
    environment = task["id"].startswith("K")
    world.use(task["id"][0] if task["id"][0] in "HK" else "")
    messages = [{"role": "user", "content": task["prompt"]}]
    calls, texts, spent, started = [], [], 0.0, time.time()
    stop = "max_turns"
    for _ in range(MAX_TURNS_ENVIRONMENT if environment else MAX_TURNS):
        response = client.messages.create(
            model=model,
            max_tokens=2000,
            system=SYSTEM,
            tools=api_tools,
            messages=messages,
            cache_control={"type": "ephemeral"},
        )
        spent += cost(model, response.usage)
        messages.append({"role": "assistant", "content": response.content})
        texts += [b.text for b in response.content if b.type == "text"]
        uses = [b for b in response.content if b.type == "tool_use"]
        if not uses:
            stop = response.stop_reason
            break
        results = []
        for use in uses:
            content, is_error, schema_error = execute(task, use.name, use.input, schemas)
            calls.append(
                {
                    "name": use.name,
                    "args": use.input,
                    "error": is_error,
                    "schema_error": schema_error,
                }
            )
            results.append(
                {
                    "type": "tool_result",
                    "tool_use_id": use.id,
                    "content": content,
                    "is_error": is_error,
                }
            )
        messages.append({"role": "user", "content": results})
    answer = "\n".join(texts)
    problems = score(task, calls, answer)
    if stop != "end_turn":
        problems.append(f"Abbruch: {stop}")
    return {
        "model": model,
        "task": task["id"],
        "category": task["category"],
        "passed": not problems,
        "problems": problems,
        "calls": calls,
        "answer": answer,
        "usd": spent,
        "seconds": round(time.time() - started, 1),
    }


def summary(rows: list) -> str:
    by_model = defaultdict(list)
    for row in rows:
        by_model[row["model"]].append(row)
    categories = sorted({t["category"] for t in TASKS})
    out = [
        "# Ergebnis",
        "",
        "| Modell | bestanden | " + " | ".join(categories) + " | Aufrufe je Aufgabe | USD |",
        "|---|---|" + "---|" * (len(categories) + 2),
    ]
    for model, items in by_model.items():
        cells = []
        for cat in categories:
            sub = [r for r in items if r["category"] == cat]
            cells.append(f"{sum(r['passed'] for r in sub)}/{len(sub)}" if sub else "-")
        out.append(
            f"| {model} | {sum(r['passed'] for r in items)}/{len(items)} | "
            + " | ".join(cells)
            + f" | {sum(len(r['calls']) for r in items) / len(items):.1f} | "
            f"{sum(r['usd'] for r in items):.2f} |"
        )
    out += ["", "## Nicht bestanden (bitte stichprobenartig gegenlesen)", ""]
    for row in rows:
        if not row["passed"]:
            out.append(f"- {row['model']} {row['task']}: {'; '.join(row['problems'])}")
    return "\n".join(out) + "\n"


def selftest(tools: list) -> int:
    """Prüft ohne API, dass Aufgaben und erfundene Antworten zum Server passen."""
    by_name = {t.name: t for t in tools}
    errors = []
    ids = [t["id"] for t in TASKS]
    if len(ids) != len(set(ids)):
        errors.append("doppelte Aufgaben-IDs")
    for task in TASKS:
        for names, expected in task["calls"]:
            for name in names:
                if name not in by_name:
                    errors.append(f"{task['id']}: unbekanntes Werkzeug {name}")
                    continue
                props = by_name[name].inputSchema.get("properties", {})
                errors += [
                    f"{task['id']}: {name} hat kein Argument {k}"
                    for k in (expected if isinstance(expected, dict) else {})
                    if k not in props and len(names) == 1
                ]
        for pattern in task["forbid"] + list(task["fail"]):
            if not any(fnmatch.fnmatch(n, pattern) for n in by_name):
                errors.append(f"{task['id']}: Muster ohne Werkzeug {pattern}")
    samples = [
        ("kix_check_connection", {}),
        ("kix_list_tickets", {}),
        ("kix_search_tickets", {"query": "drucker"}),
        ("kix_get_ticket", {"ticket_id": 11}),
        ("kix_list_ticket_articles", {"ticket_id": 11}),
        ("kix_get_ticket_timeline", {"ticket_id": 11}),
        ("kix_list_assets", {}),
        ("kix_search_assets", {"query": "drucker"}),
        ("kix_get_asset", {"asset_id": 21}),
        ("kix_identify_asset_by_number", {"class_id": 4, "asset_number": "A-000022"}),
        ("kix_search_contacts", {"query": "Jonas Muster"}),
        ("kix_search_organisations", {"number": "0043"}),
        ("kix_get_organisation", {"organisation_id": 201}),
        ("kix_list_ticket_asset_links", {"ticket_id": 12}),
        ("kix_list_asset_ticket_links", {"asset_id": 22}),
        ("kix_list_asset_relations", {"asset_id": 22}),
        (
            "kix_prepare_ticket",
            {
                "title": "t",
                "body": "b",
                "queue_id": 1,
                "state_id": 2,
                "priority_id": 3,
                "type_id": 1,
            },
        ),
        ("kix_prepare_ticket_note", {"ticket_id": 11, "subject": "s", "body": "b"}),
        ("kix_prepare_ticket_state", {"ticket_id": 12, "state_id": 3}),
        (
            "kix_prepare_link",
            {
                "source_object": "Ticket",
                "source_id": 11,
                "target_object": "ConfigItem",
                "target_id": 21,
                "link_type": "Normal",
            },
        ),
        ("kix_prepare_link_removal", {"link_id": 901}),
    ]
    for name, args in samples:
        schema = by_name[name].outputSchema
        if not schema:
            continue
        for error in Draft202012Validator(schema).iter_errors(world.call(name, args)):
            errors.append(f"{name}: {list(error.path)} {error.message[:160]}")
    # Die Bewertung selbst gegenprüfen: ein Modell, das nichts tut, darf kaum bestehen.
    passive = [t["id"] for t in TASKS if not score(t, [], "")]
    if passive:
        errors.append(f"ohne jede Aktion bestanden: {passive}")
    size = len(
        json.dumps([t.inputSchema for t in tools]) + "".join(t.description or "" for t in tools)
    )
    print(
        f"{len(tools)} Werkzeuge, {len(TASKS)} Aufgaben, Werkzeugdefinitionen ca. {size // 4} Token"
    )
    for error in errors:
        print("FEHLER", error)
    print("Selbsttest bestanden" if not errors else f"{len(errors)} Fehler")
    return 1 if errors else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", nargs="+", default=list(PRICES), choices=list(PRICES))
    parser.add_argument("--tasks", nargs="+", help="Aufgaben-IDs, z. B. L01 S06")
    parser.add_argument("--repeat", type=int, default=3)
    parser.add_argument(
        "--budget-usd", type=float, default=2.0, help="harte Grenze; danach wird abgebrochen"
    )
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args()

    tools = asyncio.run(load_tools())
    if args.selftest:
        return selftest(tools)

    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("ANTHROPIC_API_KEY ist nicht gesetzt.")
        return 2
    import anthropic

    # An das Konto gebundene Schlüssel (sk-ant-usr-) brauchen die Angabe des Arbeitsbereichs.
    workspace = os.environ.get("ANTHROPIC_WORKSPACE_ID")
    headers = {"anthropic-workspace-id": workspace} if workspace else None
    client = anthropic.Anthropic(default_headers=headers)
    schemas = {t.name: t.inputSchema for t in tools}
    api_tools = [
        {"name": t.name, "description": t.description or "", "input_schema": t.inputSchema}
        for t in tools
    ]
    selected = [t for t in TASKS if not args.tasks or t["id"] in args.tasks]
    out = Path(__file__).parent / "results" / time.strftime("%Y%m%d-%H%M%S")
    out.mkdir(parents=True, exist_ok=True)
    rows, spent = [], 0.0
    with (out / "results.jsonl").open("w", encoding="utf-8") as log:
        for model in args.models:
            for round_no in range(args.repeat):
                for task in selected:
                    if spent >= args.budget_usd:
                        print(f"Kostengrenze {args.budget_usd} USD erreicht, Abbruch.")
                        break
                    try:
                        row = run_one(client, model, task, api_tools, schemas)
                    except anthropic.APIError as exc:
                        print(f"API-Fehler bei {model} {task['id']}: {exc}")
                        (out / "summary.md").write_text(
                            summary(rows) if rows else "", encoding="utf-8"
                        )
                        return 1
                    row["round"] = round_no + 1
                    spent += row["usd"]
                    rows.append(row)
                    log.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")
                    log.flush()
                    print(
                        f"{model} {task['id']} #{round_no + 1} "
                        f"{'ok' if row['passed'] else 'FEHLER'}  Summe {spent:.2f} USD"
                    )
    if rows:
        (out / "summary.md").write_text(summary(rows), encoding="utf-8")
        print(f"Ergebnis: {out / 'summary.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
