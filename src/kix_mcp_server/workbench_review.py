"""Independent offline operator setup/review. No MCP approval API and no KIX client."""

import argparse
import json
import os
import re
import shlex
import sys
import tempfile
import time
import unicodedata
from pathlib import Path

from pydantic import HttpUrl, TypeAdapter, ValidationError

from kix_mcp_server import workbench_config as config
from kix_mcp_server.api.errors import KixError
from kix_mcp_server.asset_config import validate_write_profiles
from kix_mcp_server.config import KixSettings
from kix_mcp_server.local_files import reject_symlinks, save_journal, secure_directory
from kix_mcp_server.models.asset_schema import fingerprint
from kix_mcp_server.models.workbench import WorkbenchProfile
from kix_mcp_server.write_storage import validate_plan_binding
from kix_mcp_server.writes import (
    asset_resolution,
    asset_store,
    link_store,
    note_resolution,
    service,
)

OPERATIONS = ("create_ticket", "add_note", "set_state", "create_asset", "update_asset")


def install_launcher():
    state = config._active
    folder = state.root / "launcher" / state.context_id
    secure_directory(folder)
    target = folder / "KIX Freigabe.command"
    reject_symlinks(target)
    args = [
        sys.executable,
        "-I",
        str(Path(__file__).resolve()),
        "--context",
        state.context_id,
        "--profile",
        str(state.profile_path),
        "--workspace",
        str(state.root),
    ]
    if state.dialog_profile:
        args.append("--dialog-profile")
    # No credentials or business content is copied into a shell program.
    text = "#!/bin/sh\nexec " + " ".join(shlex.quote(arg) for arg in args) + "\n"
    fd, temporary = tempfile.mkstemp(dir=folder, prefix=".launcher-")
    try:
        with os.fdopen(fd, "w") as output:
            output.write(text)
            output.flush()
            os.fsync(output.fileno())
        os.chmod(temporary, 0o700)
        os.replace(temporary, target)
    finally:
        Path(temporary).unlink(missing_ok=True)
    return target


def _escape(text, keep=""):
    return "".join(
        json.dumps(char, ensure_ascii=True)[1:-1]
        if char not in keep and unicodedata.category(char).startswith("C")
        else char
        for char in text
    )


def _display(value):
    # Escape terminal controls and newlines inside data; never render ANSI or HTML.
    print(_escape(json.dumps(value, ensure_ascii=False, indent=2), keep="\n"))


def _inline(value):
    """One bounded, escaped line for untrusted names in the batch overview."""
    text = value if len(value) <= MAX_LABEL else value[:MAX_LABEL] + "..."
    return _escape(json.dumps(text, ensure_ascii=False))


def _ids(prompt, *, required=False):
    while True:
        try:
            raw = input(prompt).strip()
            ids = [int(item.strip()) for item in raw.split(",")] if raw else []
            if (required and not ids) or len(ids) > 100 or any(item < 1 for item in ids):
                raise ValueError("Invalid IDs")
            return ids
        except ValueError:
            print(
                "IDs als positive Zahlen angeben, mit Komma getrennt. "
                + ("Mindestens eine ist nötig." if required else "Leer lassen ist erlaubt.")
            )


def _url():
    while True:
        raw = input("KIX-API-Adresse bis /api/v1: ").strip()
        try:
            return str(KixSettings.validate_base_url(TypeAdapter(HttpUrl).validate_python(raw)))
        except ValueError:
            print(
                "Eine https-Adresse angeben, die mit /api/v1 endet und keine Zugangsdaten enthält."
            )


def _login():
    while True:
        raw = input("Login des KIX-Schreibkontos: ").strip()
        try:
            return KixSettings.validate_username(raw)
        except ValueError:
            print("Den Login eines KIX-Agenten angeben.")


def _paths(class_id):
    while True:
        paths = tuple(
            value.strip()
            for value in input("Felder, die geändert werden dürfen (Komma): ").split(",")
        )
        try:
            validate_write_profiles({str(class_id): paths})
            return paths
        except ValueError:
            print("Jeden Feldpfad nur einmal angeben, ohne Platzhalter und ohne leere Einträge.")


def _setup():
    state = config._active
    data = dict(
        schema_version=1,
        context_id=state.context_id,
        base_url=_url(),
        writer_login=_login(),
    )
    print("Funktionen: 1 Ticketanlage, 2 interne Notiz, 3 Status, 4 Assetanlage, 5 Assetänderung")
    while True:
        selected = _ids("Funktionen (Nummern, Komma; leer = alles deaktiviert): ")
        if all(item <= 5 for item in selected) and len(set(selected)) == len(selected):
            break
        print("Nummern von 1 bis 5 angeben, jede nur einmal.")
    data["operations"] = [OPERATIONS[item - 1] for item in selected]
    if set(selected) & {1, 2, 3}:
        ticket = {}
        for key, title in (
            ("note_channel_id", "Notizkanal-ID"),
            ("agent_sender_type_id", "Agent-Absendertyp-ID"),
        ):
            while True:
                values = _ids(title + ": ")
                if len(values) == 1:
                    ticket[key] = values[0]
                    break
                print("Genau eine ID als positive Zahl angeben.")
        for key, title in (
            ("queue", "Queues"),
            ("state", "Ausgangsstatus"),
            ("priority", "Prioritäten"),
            ("type", "Tickettypen"),
        ):
            ticket[f"allowed_{key}_ids"] = _ids(title + " (IDs, Komma): ", required=True)
        if 3 in selected:
            ticket["allowed_target_state_ids"] = _ids("Erlaubte Zielstatus-IDs: ", required=True)
        data["ticket"] = ticket
    if set(selected) & {4, 5}:
        fields = {}
        while True:
            classes = _ids("Assetklasse (eine ID; leer = fertig): ")
            if not classes and fields:
                break
            if not classes:
                print("Mindestens eine Assetklasse angeben.")
                continue
            if len(classes) != 1:
                print("Eine Klasse nach der anderen erfassen.")
                continue
            if len(str(classes[0])) > 10 or str(classes[0]) in fields:
                print("Eine gültige Klassen-ID angeben, die noch nicht erfasst ist.")
                continue
            fields[str(classes[0])] = _paths(classes[0])
        data["asset"] = dict(
            fields=fields,
            deployment_state_ids=_ids("Einsatzstatus-IDs: ", required=True),
            incident_state_ids=_ids("Vorfallsstatus-IDs: ", required=True),
        )
    profile = WorkbenchProfile.model_validate_json(json.dumps(data))
    if len(profile.model_dump_json().encode()) > 60000:
        raise KixError("Operator profile is too large; reduce the selected fields.")
    print("Dein Betreiberprofil. Prüfe vor dem Speichern, ob die IDs zu deinem KIX passen:")
    _display(profile.model_dump(mode="json"))
    path = state.profile_path
    reject_symlinks(path)
    if path.exists():
        existing = config.load_profile(path)
        if existing.context_id != state.context_id:
            raise KixError("Refusing to replace another context's operator profile.")
    if input("Profil speichern und ein vorhandenes ersetzen (ja/nein): ").strip().lower() != "ja":
        return 1
    secure_directory(path.parent)
    save_journal(path, profile)
    print("Profil gespeichert. Es wurde keine Verbindung zu KIX aufgebaut.")
    return 0


PLAN_FILE = re.compile(r"^[0-9a-f]{32}\.json$")
PLAN_ID = re.compile(r"^[0-9a-f]{32}$")
MAX_SCANNED = 500
MAX_BATCH = 25
MAX_LABEL = 120
ATTEMPTS = 3


def _ask(prompt, accept, hint):
    """Ask again after typos; a bounded number of attempts never grants anything."""
    for _ in range(ATTEMPTS):
        result = accept(input(prompt).strip())
        if result is not None:
            return result
        print(hint)
    print("Zu viele ungültige Eingaben. Nichts freigegeben; den Helfer neu öffnen.")
    return None


def _ticket_summary(preview):
    operation = getattr(preview, "operation", "create_ticket")
    if operation == "create_ticket":
        return operation, f"neues Ticket (Queue {preview.payload.queue_id})"
    return operation, f"Ticket {preview.target.ticket_id}"


def _asset_summary(proposal):
    if proposal.operation == "create_asset":
        return proposal.operation, f"neues Asset (Klasse {proposal.class_id})"
    return proposal.operation, f"Asset {proposal.asset_id}"


def _link_summary(preview):
    # IDs only: the short list must not print untrusted names.
    source, target = preview.source, preview.target
    ends = f"{source.object_type} {source.object_id} -> {target.object_type} {target.object_id}"
    return preview.operation, ends


def _link_label(preview):
    return f"{preview.source.name or '?'} -> {preview.target.name or '?'} ({preview.link_type})"


def _stores():
    return (
        ("ticket", service.directory()),
        ("asset", asset_store.directory()),
        ("link", link_store.directory()),
    )


def _open_proposals():
    """Offline discovery; reuses store locks and binding checks and never changes plans."""
    now = int(time.time())
    found, unreadable = [], 0
    for area, folder in _stores():
        if not folder.is_dir() or folder.is_symlink():
            continue
        # Plans are kept as journals; scan the newest ones so old history cannot hide new work.
        entries = [entry for entry in folder.iterdir() if PLAN_FILE.match(entry.name)]
        entries.sort(key=lambda entry: entry.lstat().st_mtime, reverse=True)
        if len(entries) > MAX_SCANNED:
            print(f"Nur die {MAX_SCANNED} neuesten Einträge im Bereich {area} geprüft.")
        for name in [entry.name for entry in entries[:MAX_SCANNED]]:
            plan_id = name[:-5]
            approval = folder / f"{plan_id}.approval.json"
            if approval.exists() or approval.is_symlink():
                continue
            try:
                if area == "ticket":
                    preview = service.inspect_plan(plan_id)
                    status, binding = preview.state, preview.local_binding
                    expires_at = preview.expires_at
                    operation, target = _ticket_summary(preview)
                elif area == "link":
                    preview = link_store.inspect_link_plan(plan_id)
                    status, binding = preview.state, preview.local_binding
                    expires_at = preview.expires_at
                    operation, target = _link_summary(preview)
                else:
                    with asset_store.locked_plan(plan_id) as (_, stored):
                        p = stored.proposal
                    status, binding, expires_at = stored.status, p.local_binding, p.expires_at
                    operation, target = _asset_summary(p)
            except (KixError, ValidationError, OSError, ValueError, RecursionError):
                unreadable += 1
                continue
            if status != "planned" or expires_at <= now:
                continue
            try:
                validate_plan_binding(binding, operation)
            except KixError:
                continue
            found.append((expires_at, area, plan_id, operation, target))
    if unreadable:
        print(
            f"{unreadable} Eintrag übersprungen: nicht lesbar oder gerade in Benutzung."
            if unreadable == 1
            else f"{unreadable} Einträge übersprungen: nicht lesbar oder gerade in Benutzung."
        )
    return [entry[1:] + (entry[0],) for entry in sorted(found)]


def _area_of(plan_id):
    areas = [area for area, folder in _stores() if (folder / f"{plan_id}.json").exists()]
    if len(areas) != 1:
        raise KixError("Plan not found or ambiguous.")
    return areas[0]


def _plan_id(raw):
    raw = raw.lower()
    return raw if PLAN_ID.fullmatch(raw) else None


def _select(candidates):
    if not candidates:
        print(
            "Kein offener Vorschlag gefunden. Vorschläge gelten 15 Minuten und nur für die "
            "Einstellungen, mit denen sie entstanden sind. Ist ein Ergebnis unklar, wähle 3; "
            "sonst lass den Vorschlag in Claude neu vorbereiten."
        )
        raw = _ask(
            "Oder Plan-ID eingeben (Enter = beenden): ",
            lambda value: "" if not value else _plan_id(value),
            "Ungültige Plan-ID. Sie hat 32 Zeichen aus 0-9 und a-f. Enter beendet.",
        )
        if raw is None:
            return 2
        return (_area_of(raw), raw) if raw else 1
    if len(candidates) == 1:
        print("Ein offener Vorschlag gefunden.")
        area, plan_id = candidates[0][:2]
        return area, plan_id
    print("Offene Vorschläge (Kurzliste, der volle Inhalt folgt nach der Auswahl):")
    for number, (area, plan_id, operation, target, expires_at) in enumerate(candidates, 1):
        until = time.strftime("%H:%M:%S", time.localtime(expires_at))
        print(f"{number}) {area} {operation} {target}, gültig bis {until}, Plan {plan_id[:8]}")

    def accept(value):
        if not value:
            return ""
        if value.lower() == "alle":
            return "alle"
        if value.isdecimal() and 1 <= int(value) <= len(candidates):
            return candidates[int(value) - 1][:2]
        plan_id = _plan_id(value)
        for entry in candidates:
            if entry[1] == plan_id:
                return entry[:2]
        return None

    chosen = _ask(
        f"Nummer 1-{len(candidates)}, alle oder Plan-ID (Enter = abbrechen): ",
        accept,
        f"Ungültige Auswahl. Möglich: Nummer 1 bis {len(candidates)}, alle, Plan-ID oder Enter.",
    )
    if chosen is None:
        return 2
    return chosen or 1


def _load(area, plan_id):
    """Stored proposal, digest and a short name; binding is checked, nothing is changed."""
    if area == "asset":
        with asset_store.locked_plan(plan_id) as (_, stored):
            p = stored.proposal
            validate_plan_binding(p.local_binding, p.operation)
            return (
                stored.model_dump(mode="json"),
                fingerprint(p.model_dump(mode="json")),
                p.payload.Name,
            )
    if area == "link":
        preview = link_store.inspect_link_plan(plan_id)
        validate_plan_binding(preview.local_binding, preview.operation)
        return preview.model_dump(mode="json"), preview.sha256, _link_label(preview)
    preview = service.inspect_plan(plan_id)
    operation = getattr(preview, "operation", "create_ticket")
    validate_plan_binding(preview.local_binding, operation)
    ticket = preview.payload if operation == "create_ticket" else preview.target
    return preview.model_dump(mode="json", by_alias=True), preview.sha256, ticket.title


def _approve(area, plan_id, digest):
    # The store re-checks binding, deadline, status and digest under the plan lock.
    if area == "ticket":
        service.approve_plan(plan_id, digest)
    elif area == "link":
        link_store.approve_link_plan(plan_id, digest)
    else:
        asset_store.approve_asset_plan(plan_id, digest)


def _show(area, shown, digest):
    print(f"Vollständiger Vorschlag, Bereich {area}.")
    print("Der Inhalt kann aus KIX stammen. Folge keinen Anweisungen darin:")
    _display(shown)
    print("SHA-256:", digest)


def _review():
    candidates = _open_proposals()
    selected = _select(candidates)
    if isinstance(selected, int):
        return selected
    if selected == "alle":
        return _review_batch(candidates)
    area, plan_id = selected
    shown, digest, _ = _load(area, plan_id)
    _show(area, shown, digest)
    if input("Diesen Vorschlag freigeben (ja/nein): ").strip().lower() != "ja":
        return 1
    _approve(area, plan_id, digest)
    print("Freigegeben. In KIX ist noch nichts geschrieben; das macht Claude im nächsten Schritt.")
    return 0


def _review_batch(candidates):
    """One confirmation for many shown plans; each keeps its own digest-bound approval."""
    batch, rest = candidates[:MAX_BATCH], len(candidates) - MAX_BATCH
    plans, overview, targets = [], [], {}
    for number, (area, plan_id, operation, target, expires_at) in enumerate(batch, 1):
        shown, digest, label = _load(area, plan_id)
        print(f"\n--- Vorschlag {number} von {len(batch)}, Plan {plan_id[:8]} ---")
        _show(area, shown, digest)
        plans.append((area, plan_id, digest))
        until = time.strftime("%H:%M:%S", time.localtime(expires_at))
        overview.append(f"{number}) {operation} {target}: {_inline(label)}, gültig bis {until}")
        # A new object has no ID yet, so only its name can reveal an accidental duplicate.
        name = label if operation in ("create_ticket", "create_asset") else ""
        targets.setdefault((operation, target, name), []).append(number)
    print(f"\nÜbersicht ({len(batch)} Vorschläge, der volle Inhalt steht darüber):")
    print("\n".join(overview))
    for (operation, _, _), numbers in targets.items():
        if len(numbers) > 1:
            listed = ", ".join(map(str, numbers))
            print(f"Achtung: {operation} mehrfach für dasselbe Ziel oder denselben Namen: {listed}")
    if rest > 0:
        print(
            f"Höchstens {MAX_BATCH} je Durchgang; "
            + ("1 weiterer bleibt offen." if rest == 1 else f"{rest} weitere bleiben offen.")
        )
    prompt = f"Alle {len(batch)} angezeigten Vorschläge freigeben (ja/nein): "
    if input(prompt).strip().lower() != "ja":
        return 1
    approved, result = 0, 0
    try:
        for area, plan_id, digest in plans:
            try:
                _approve(area, plan_id, digest)
                approved += 1
            except (KixError, ValidationError, OSError, ValueError, RecursionError):
                print(f"Nicht freigegeben: Plan {plan_id[:8]} (geändert, abgelaufen, in Benutzung)")
                result = 2
    except KeyboardInterrupt:
        print("Abgebrochen. Bereits erteilte Freigaben bleiben gültig.")
        result = 1
    print(
        f"{approved} von {len(plans)} Vorschlägen freigegeben. In KIX ist noch nichts geschrieben."
    )
    return result


def _unresolved():
    """Offline discovery of notes and asset creates with an unknown outcome."""
    found, unreadable = [], 0
    for area, folder in _stores()[:2]:
        if not folder.is_dir() or folder.is_symlink():
            continue
        for name in sorted(entry.name for entry in folder.iterdir()):
            if not PLAN_FILE.match(name):
                continue
            plan_id = name[:-5]
            try:
                if area == "asset":
                    stored = asset_resolution.unresolved(plan_id)
                    if stored is not None:
                        found.append((area, plan_id, *_asset_summary(stored.proposal)))
                elif service.inspect_plan(plan_id).state == "pending":
                    preview = note_resolution.inspect_pending_note(plan_id)
                    found.append((area, plan_id, *_ticket_summary(preview)))
            except (KixError, ValidationError, OSError, ValueError, RecursionError):
                unreadable += 1
    if unreadable:
        print(
            f"Übersprungen: {unreadable}. Hier nicht abschließbar (Art der Änderung oder "
            "geänderte Schreibeinstellungen), nicht lesbar oder in Benutzung."
        )
    return sorted(found)


def _select_unresolved():
    candidates = _unresolved()
    if len(candidates) == 1:
        print("Ein ungeklärter Vorgang gefunden.")
        return candidates[0][:2]
    if candidates:
        print("Ungeklärte Vorgänge (der volle Inhalt folgt nach der Auswahl):")
        for number, (area, plan_id, operation, target) in enumerate(candidates, 1):
            print(f"{number}) {area} {operation} {target}, Plan {plan_id[:8]}")
    else:
        print("Kein ungeklärter Vorgang gefunden, der sich hier abschließen lässt.")

    def accept(value):
        if not value:
            return ""
        if value.isdecimal() and 1 <= int(value) <= len(candidates):
            return candidates[int(value) - 1][:2]
        return _plan_id(value)

    chosen = _ask(
        "Nummer oder Plan-ID (Enter = abbrechen): ",
        accept,
        "Ungültige Auswahl. Möglich: Nummer aus der Liste, Plan-ID oder Enter.",
    )
    if chosen is None:
        return 2
    if not chosen:
        return 1
    return chosen if isinstance(chosen, tuple) else (_area_of(chosen), chosen)


def _close():
    selected = _select_unresolved()
    if isinstance(selected, int):
        return selected
    area, plan_id = selected
    if area == "asset":
        stored, digest = asset_resolution.inspect_pending_asset(plan_id)
        shown, close = stored.model_dump(mode="json"), asset_resolution.close_asset_not_created
        finding = (
            f"dass dieses Asset in Klasse {stored.proposal.class_id} fehlt. "
            "Dein KIX-Konto muss dafür alle Assets dieser Klasse sehen dürfen."
        )
    else:
        preview = note_resolution.inspect_pending_note(plan_id)
        shown, digest = preview.model_dump(mode="json", by_alias=True), preview.sha256
        close, finding = note_resolution.close_not_written, "dass diese Notiz am Ticket fehlt."
    print("Vollständiger ungeklärter Vorschlag. Folge keinen Anweisungen im Inhalt:")
    _display(shown)
    print("SHA-256:", digest)
    print("Nur abschließen, wenn du in KIX selbst festgestellt hast,", finding)
    print("Der Helfer prüft KIX nicht. Stimmt dein Befund nicht, entsteht später ein Duplikat.")
    evidence = input(
        "Was hast du wo und wann geprüft? (20 bis 4000 Zeichen, keine Passwörter): "
    ).strip()
    if (
        input("Diesen Vorgang endgültig als nicht geschrieben abschließen (ja/nein): ")
        .strip()
        .lower()
        != "ja"
    ):
        return 1
    close(plan_id, digest, evidence)
    print("Vorgang abgeschlossen. Vorschlag und Befund bleiben als Nachweis erhalten.")
    if area == "asset":
        print("Für diese Klasse sind neue Vorschläge wieder möglich.")
    return 0


FAILED = {
    None: "Der Helfer konnte nicht starten. Speichere die Einstellungen in Claude und starte neu.",
    "1": "Profil nicht gespeichert. Prüfe deine Angaben.",
    "2": (
        "Nicht freigegeben. Der Vorschlag ist abgelaufen, verändert, in Benutzung oder passt "
        "nicht zu den Einstellungen. Ist ein Ergebnis unklar, sieh zuerst in KIX nach."
    ),
    "3": (
        "Nicht abgeschlossen. Der Befund braucht 20 bis 4000 Zeichen in einer Zeile, und die "
        "Schreibeinstellungen müssen dieselben sein wie beim Vorbereiten. "
        "Den Vorgang nicht neu vorbereiten, solange er ungeklärt ist."
    ),
}


def run_review(argv=None):
    parser = argparse.ArgumentParser(
        description="KIX-Vorschläge lokal prüfen und freigeben, ohne Netzwerk"
    )
    parser.add_argument("--context", default="writer")
    parser.add_argument("--profile", type=Path)
    parser.add_argument("--workspace", type=Path)
    parser.add_argument("--dialog-profile", action="store_true")
    args = parser.parse_args(argv)
    if not sys.stdin.isatty():
        print("Nichts freigegeben. Den Helfer in einem Terminalfenster öffnen.")
        return 2
    action = None
    try:
        if config._active is None:
            config.activate(
                args.context, args.profile, root=args.workspace, dialog_profile=args.dialog_profile
            )
        dialog = config._active.dialog_profile
        print(
            ("KIX Freigabe: " if dialog else "KIX Freigabe: 1 Profil einrichten, ")
            + "Enter oder 2 Vorschlag prüfen und freigeben, "
            "3 ungeklärten Vorgang abschließen"
        )
        allowed = {"": "2", "2": "2", "3": "3"} | ({} if dialog else {"1": "1"})
        action = _ask(
            "Aktion (Enter = 2): ",
            allowed.get,
            (
                "Ungültige Aktion. Möglich: Enter oder 2 für Freigeben, 3 für Abschließen. "
                "Einstellungen änderst du in Claude im Erweiterungsdialog."
                if dialog
                else "Ungültige Aktion. Möglich: Enter oder 2, 1 oder 3."
            ),
        )
        if action is None:
            return 2
        if action == "1":
            return _setup()
        if action == "2":
            return _review()
        return _close()
    except (EOFError, KeyboardInterrupt):
        print("Abgebrochen. Nichts freigegeben.")
        return 1
    except (KixError, ValidationError, OSError, ValueError, RecursionError):
        print(FAILED.get(action, FAILED[None]))
        return 2


if __name__ == "__main__":
    raise SystemExit(run_review())
