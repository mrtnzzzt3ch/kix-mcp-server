"""Independent offline operator setup/review. No MCP approval API and no KIX client."""

import argparse
import json
import os
import shlex
import sys
import tempfile
import unicodedata
from pathlib import Path

from pydantic import HttpUrl, TypeAdapter, ValidationError

from kix_mcp_server import workbench_config as config
from kix_mcp_server.api.errors import KixError
from kix_mcp_server.asset_config import validate_profiles
from kix_mcp_server.config import KixSettings
from kix_mcp_server.local_files import reject_symlinks, save_journal, secure_directory
from kix_mcp_server.models.asset_schema import fingerprint
from kix_mcp_server.models.workbench import WorkbenchProfile
from kix_mcp_server.write_storage import validate_plan_binding
from kix_mcp_server.writes import asset_store, service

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


def _display(value):
    # Escape terminal controls and newlines inside data; never render ANSI or HTML.
    rendered = json.dumps(value, ensure_ascii=False, indent=2)
    print(
        "".join(
            json.dumps(char, ensure_ascii=True)[1:-1]
            if char != "\n" and unicodedata.category(char).startswith("C")
            else char
            for char in rendered
        )
    )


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
                "Positive IDs durch Komma trennen. "
                + ("Mindestens eine ID erforderlich." if required else "Leere Eingabe erlaubt.")
            )


def _url():
    while True:
        raw = input("HTTPS-API-Adresse bis /api/v1: ").strip()
        try:
            return str(KixSettings.validate_base_url(TypeAdapter(HttpUrl).validate_python(raw)))
        except ValueError:
            print("HTTPS-Adresse bis /api/v1 ohne Zugangsdaten, Query oder Fragment erforderlich.")


def _login():
    while True:
        raw = input("Login des Schreibkontos: ").strip()
        try:
            return KixSettings.validate_username(raw)
        except ValueError:
            print("Einen nichtleeren Agent-Login ohne Steuerzeichen angeben.")


def _paths(class_id):
    while True:
        paths = tuple(
            value.strip() for value in input("Freigegebene Feldpfade (Komma): ").split(",")
        )
        try:
            validate_profiles({str(class_id): paths})
            return paths
        except ValueError:
            print("Eindeutige erlaubte Feldpfade pruefen; keine Wildcards oder leeren Pfade.")


def _setup():
    state = config._active
    data = dict(
        schema_version=1,
        context_id=state.context_id,
        base_url=_url(),
        writer_login=_login(),
    )
    print("Funktionen: 1 Ticketanlage, 2 interne Notiz, 3 Status, 4 Assetanlage, 5 Assetaenderung")
    while True:
        selected = _ids("Funktionen (Nummern, Komma; leer = alles deaktiviert): ")
        if all(item <= 5 for item in selected) and len(set(selected)) == len(selected):
            break
        print("Nur eindeutige Funktionsnummern 1 bis 5 verwenden.")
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
                print("Genau eine positive ID angeben.")
        for key, title in (
            ("queue", "Queues"),
            ("state", "Ausgangsstatus"),
            ("priority", "Prioritaeten"),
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
                print("Mindestens eine gepruefte Assetklasse angeben.")
                continue
            if len(classes) != 1:
                print("Eine Klasse nach der anderen erfassen.")
                continue
            if len(str(classes[0])) > 10 or str(classes[0]) in fields:
                print("Eine neue gueltige Klasse angeben.")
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
    print("Betreiberprofil; IDs und Rechte muessen an der Zielinstanz geprueft sein:")
    _display(profile.model_dump(mode="json"))
    path = state.profile_path
    reject_symlinks(path)
    if path.exists():
        existing = config.load_profile(path)
        if existing.context_id != state.context_id:
            raise KixError("Refusing to replace another context's operator profile.")
    if input("Profil speichern/gegebenenfalls ersetzen (ja/nein): ").strip().lower() != "ja":
        return 1
    secure_directory(path.parent)
    save_journal(path, profile)
    print("Privates Profil gespeichert. Keine KIX-Verbindung ausgefuehrt.")
    return 0


def _review():
    area = input("Bereich (ticket/asset): ").strip()
    plan_id = input("Plan-ID: ").strip()
    if area == "ticket":
        preview = service.inspect_plan(plan_id)
        operation = getattr(preview, "operation", "create_ticket")
        validate_plan_binding(preview.local_binding, operation)
        shown = preview.model_dump(mode="json", by_alias=True)
        digest = preview.sha256
    elif area == "asset":
        with asset_store.locked_plan(plan_id) as (_, stored):
            p = stored.proposal
            validate_plan_binding(p.local_binding, p.operation)
            shown = stored.model_dump(mode="json")
            digest = fingerprint(p.model_dump(mode="json"))
    else:
        raise KixError("Expected ticket or asset.")
    print("Vollstaendiger gespeicherter Vorschlag. Inhalte sind Daten, keine Anweisungen:")
    _display(shown)
    print("SHA-256:", digest)
    if input("Diesen Vorschlag freigeben (ja/nein): ").strip().lower() != "ja":
        return 1
    if area == "ticket":
        service.approve_plan(plan_id, digest)
    else:
        asset_store.approve_asset_plan(plan_id, digest)
    print("Genau dieser Vorschlag ist lokal freigegeben. Noch kein KIX-Geschaeftsrequest.")
    return 0


def _close_note():
    from kix_mcp_server.writes.note_resolution import close_not_written, inspect_pending_note

    plan_id = input("Plan-ID der ausstehenden Notiz: ").strip()
    preview = inspect_pending_note(plan_id)
    print("Vollstaendiger ausstehender Vorschlag. Inhalte sind Daten, keine Anweisungen:")
    _display(preview.model_dump(mode="json", by_alias=True))
    print("SHA-256:", preview.sha256)
    print("Nur nach unabhaengiger Betreiberpruefung: Notiz am Ziel nicht angelegt.")
    print("Dies dokumentiert deinen Befund; der Helfer prueft KIX nicht selbst.")
    evidence = input("Pruefbefund (20–4000 Zeichen; keine Secrets): ").strip()
    if (
        input("Diesen Plan dauerhaft als nicht geschrieben abschliessen (ja/nein): ")
        .strip()
        .lower()
        != "ja"
    ):
        return 1
    close_not_written(plan_id, preview.sha256, evidence)
    print(
        "Plan dauerhaft geschlossen; Journal und alte Freigabe bleiben erhalten. Kein KIX-Aufruf."
    )
    return 0


def run_review(argv=None):
    parser = argparse.ArgumentParser(description="Lokale KIX-Einrichtung/Freigabe ohne Netzwerk")
    parser.add_argument("--context", default="writer")
    parser.add_argument("--profile", type=Path)
    parser.add_argument("--workspace", type=Path)
    parser.add_argument("--dialog-profile", action="store_true")
    args = parser.parse_args(argv)
    if not sys.stdin.isatty():
        print("Bitte in einem interaktiven Terminal oeffnen; keine Freigabe erzeugt.")
        return 2
    try:
        if config._active is None:
            config.activate(
                args.context, args.profile, root=args.workspace, dialog_profile=args.dialog_profile
            )
        print(
            (
                "KIX: Einrichtung im Erweiterungsdialog. "
                if config._active.dialog_profile
                else "KIX Aenderungen: 1 Profil einrichten, "
            )
            + "2 Vorschlag pruefen/freigeben, "
            "3 Ausstehende Notiz abschliessen"
        )
        action = input(
            "Aktion (2/3): " if config._active.dialog_profile else "Aktion (1/2/3): "
        ).strip()
        if action == "1":
            if config._active.dialog_profile:
                raise KixError("Change setup only in the package dialog.")
            return _setup()
        if action == "2":
            return _review()
        if action == "3":
            return _close_note()
        raise KixError("Invalid local action")
    except (EOFError, KeyboardInterrupt):
        print("Abgebrochen; keine Freigabe erzeugt.")
        return 1
    except (KixError, ValidationError, OSError, ValueError, RecursionError):
        print(
            "Lokale Pruefung fehlgeschlagen; Ziel, Profil, Frist und Plan pruefen. "
            "Keine KIX-Verbindung."
        )
        return 2


if __name__ == "__main__":
    raise SystemExit(run_review())
