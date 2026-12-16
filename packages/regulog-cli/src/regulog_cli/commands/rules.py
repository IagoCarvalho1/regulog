"""``regulog rules`` — pack / sign / verify / show / list rule packs.

The pack format is a tar.gz archive containing:

* ``regulations.json`` — the regulation corpus (as supplied).
* ``manifest.json`` — metadata, including the SHA-256 digest computed by
  :func:`regulog_core.content_hash_rule_pack`.
* Optional ``rules/*.py`` — pythonic rule encoders bundled verbatim.

Signing uses RSA-PSS via ``cryptography``. The dependency is optional —
the user gets a typed install hint if it isn't present.
"""

from __future__ import annotations

import json
import tarfile
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import typer
from rich.table import Table

from regulog_cli.shared import (
    JSON_OPTION,
    EXIT_INVALID_INPUT,
    EXIT_CAPABILITY_MISSING,
    exit_with,
    print_json,
    print_rich,
    print_stderr,
)


app = typer.Typer(name="rules", help="Manage regulog rule packs.", no_args_is_help=True)


def _settings(ctx: typer.Context) -> Any:
    return ctx.obj.get("settings") if ctx.obj else None


def _collect_regulations(directory: Path) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    for path in sorted(directory.glob("**/*.json")):
        try:
            data = json.loads(path.read_text())
        except json.JSONDecodeError:
            continue
        if isinstance(data, list):
            out.extend(data)
        elif isinstance(data, dict) and "regulations" in data:
            out.extend(list(data["regulations"]))
        elif isinstance(data, dict):
            out.append(data)
    return out


@app.command("pack")
def pack(
    ctx: typer.Context,
    json_flag: bool = JSON_OPTION,
    directory: Path = typer.Argument(..., exists=True, file_okay=False, dir_okay=True),
    out: Path = typer.Option(..., "--out", help="Output path for the .tar.gz archive."),
) -> None:
    """Bundle a directory of regulation JSONs into a versioned pack."""
    json_output = json_flag or bool(_settings(ctx) and _settings(ctx).json_output)
    regulations = _collect_regulations(directory)
    if not regulations:
        exit_with(
            EXIT_INVALID_INPUT,
            f"[red]error[/red]: no regulations found under {directory}",
        )

    from regulog_core import content_hash_rule_pack

    digest = content_hash_rule_pack(regulations=regulations)

    manifest = {
        "format": "regulog-rule-pack/1",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "regulation_count": len(regulations),
        "content_hash_sha256": digest,
        "source_dir": str(directory),
    }

    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        (tmp_path / "regulations.json").write_text(json.dumps(regulations, indent=2))
        (tmp_path / "manifest.json").write_text(json.dumps(manifest, indent=2))

        # Bundle Python encoders if any are present alongside the JSONs.
        encoders_target = tmp_path / "rules"
        for py in directory.glob("**/*.py"):
            encoders_target.mkdir(exist_ok=True)
            (encoders_target / py.name).write_text(py.read_text())

        with tarfile.open(out, "w:gz") as tar:
            for member in tmp_path.iterdir():
                tar.add(member, arcname=member.name)

    payload = {"output": str(out), "digest": digest, "regulations": len(regulations)}
    if json_output:
        print_json(payload)
        return
    table = Table(title="regulog rules pack", show_header=True, header_style="bold")
    table.add_column("field")
    table.add_column("value")
    for k, v in payload.items():
        table.add_row(str(k), str(v))
    print_rich(table)


def _load_cryptography() -> Any:
    try:
        from cryptography.hazmat.primitives import hashes, serialization  # noqa: F401
        from cryptography.hazmat.primitives.asymmetric import padding, rsa  # noqa: F401

        import cryptography

        return cryptography
    except ImportError:
        print_stderr(
            "[red]error[/red]: signing requires the optional 'cryptography' package — "
            "install with: pip install cryptography"
        )
        raise typer.Exit(EXIT_CAPABILITY_MISSING)


@app.command("sign")
def sign(
    ctx: typer.Context,
    json_flag: bool = JSON_OPTION,
    pack_path: Path = typer.Argument(..., exists=True, readable=True),
    key: Path = typer.Option(..., "--key", exists=True, readable=True),
) -> None:
    """Produce a detached RSA-PSS signature alongside the pack."""
    json_output = json_flag or bool(_settings(ctx) and _settings(ctx).json_output)
    _load_cryptography()
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import padding

    private_key = serialization.load_pem_private_key(
        key.read_bytes(), password=None,
    )

    payload_bytes = pack_path.read_bytes()
    signature = private_key.sign(
        payload_bytes,
        padding.PSS(
            mgf=padding.MGF1(hashes.SHA256()),
            salt_length=padding.PSS.MAX_LENGTH,
        ),
        hashes.SHA256(),
    )
    sig_path = pack_path.with_suffix(pack_path.suffix + ".sig")
    sig_path.write_bytes(signature)

    payload = {"pack": str(pack_path), "signature": str(sig_path)}
    if json_output:
        print_json(payload)
    else:
        print_rich(f"[green]signed[/green] {pack_path} -> {sig_path}")


def _read_manifest(pack_path: Path) -> Dict[str, Any]:
    with tarfile.open(pack_path, "r:gz") as tar:
        member = tar.getmember("manifest.json")
        fh = tar.extractfile(member)
        if fh is None:
            raise ValueError("manifest.json could not be extracted")
        return json.loads(fh.read().decode("utf-8"))


def _read_regulations(pack_path: Path) -> List[Dict[str, Any]]:
    with tarfile.open(pack_path, "r:gz") as tar:
        member = tar.getmember("regulations.json")
        fh = tar.extractfile(member)
        if fh is None:
            raise ValueError("regulations.json could not be extracted")
        data = json.loads(fh.read().decode("utf-8"))
    if not isinstance(data, list):
        raise ValueError("regulations.json must be a JSON list")
    return data


@app.command("verify")
def verify(
    ctx: typer.Context,
    json_flag: bool = JSON_OPTION,
    pack_path: Path = typer.Argument(..., exists=True, readable=True),
    public_key: Optional[Path] = typer.Option(
        None,
        "--public-key",
        help="Public key used to verify the signature when one is present.",
    ),
) -> None:
    """Verify the content hash; if a ``.sig`` is present, verify it too."""
    json_output = json_flag or bool(_settings(ctx) and _settings(ctx).json_output)
    from regulog_core import content_hash_rule_pack

    try:
        manifest = _read_manifest(pack_path)
        regulations = _read_regulations(pack_path)
    except (KeyError, ValueError, json.JSONDecodeError, tarfile.TarError) as exc:
        exit_with(EXIT_INVALID_INPUT, f"[red]error[/red]: {exc}")

    digest = content_hash_rule_pack(regulations=regulations)
    expected = manifest.get("content_hash_sha256")
    digest_ok = digest == expected

    sig_path = pack_path.with_suffix(pack_path.suffix + ".sig")
    sig_status = "absent"
    if sig_path.exists():
        if public_key is None:
            sig_status = "present (no key supplied)"
        else:
            _load_cryptography()
            from cryptography.hazmat.primitives import hashes, serialization
            from cryptography.hazmat.primitives.asymmetric import padding
            from cryptography.exceptions import InvalidSignature

            pub = serialization.load_pem_public_key(public_key.read_bytes())
            try:
                pub.verify(
                    sig_path.read_bytes(),
                    pack_path.read_bytes(),
                    padding.PSS(
                        mgf=padding.MGF1(hashes.SHA256()),
                        salt_length=padding.PSS.MAX_LENGTH,
                    ),
                    hashes.SHA256(),
                )
                sig_status = "valid"
            except InvalidSignature:
                sig_status = "INVALID"

    payload = {
        "pack": str(pack_path),
        "digest_match": digest_ok,
        "computed_digest": digest,
        "expected_digest": expected,
        "signature": sig_status,
    }
    if json_output:
        print_json(payload)
        if not digest_ok or sig_status == "INVALID":
            raise typer.Exit(EXIT_INVALID_INPUT)
        return

    table = Table(title="regulog rules verify", show_header=True, header_style="bold")
    table.add_column("field")
    table.add_column("value")
    for k, v in payload.items():
        table.add_row(str(k), str(v))
    print_rich(table)
    if not digest_ok or sig_status == "INVALID":
        raise typer.Exit(EXIT_INVALID_INPUT)


@app.command("show")
def show(
    ctx: typer.Context,
    json_flag: bool = JSON_OPTION,
    pack_id: str = typer.Argument(..., help="Identifier of an installed rule pack."),
) -> None:
    """Show metadata of an installed pack via the entry-point group."""
    json_output = json_flag or bool(_settings(ctx) and _settings(ctx).json_output)
    from regulog_core import discover_rule_packs

    factories = discover_rule_packs()
    if pack_id not in factories:
        exit_with(
            EXIT_INVALID_INPUT,
            f"[red]error[/red]: rule pack {pack_id!r} is not registered. "
            f"Installed packs: {sorted(factories) or '(none)'}",
        )
    pack = factories[pack_id]()
    metadata: Dict[str, Any]
    if isinstance(pack, dict):
        metadata = {k: v for k, v in pack.items() if k != "regulations"}
        metadata["regulation_count"] = len(pack.get("regulations", []))
    else:
        metadata = {
            "type": type(pack).__name__,
            "regulation_count": len(getattr(pack, "regulations", []) or []),
        }
        for attr in ("id", "name", "version", "jurisdiction", "description"):
            if hasattr(pack, attr):
                metadata[attr] = getattr(pack, attr)

    if json_output:
        print_json({"pack_id": pack_id, "metadata": metadata})
        return
    table = Table(title=f"regulog rules show {pack_id}", show_header=True, header_style="bold")
    table.add_column("field")
    table.add_column("value")
    for k, v in metadata.items():
        table.add_row(str(k), str(v))
    print_rich(table)


@app.command("list")
def list_packs(ctx: typer.Context, json_flag: bool = JSON_OPTION) -> None:
    """List every installed rule pack."""
    json_output = json_flag or bool(_settings(ctx) and _settings(ctx).json_output)
    from regulog_core import discover_rule_packs

    factories = discover_rule_packs()
    payload = {"count": len(factories), "packs": sorted(factories.keys())}

    if json_output:
        print_json(payload)
        return
    table = Table(title="regulog rules list", show_header=True, header_style="bold")
    table.add_column("rule pack id")
    if not factories:
        table.add_row("(none registered)")
    else:
        for name in sorted(factories.keys()):
            table.add_row(name)
    print_rich(table)


__all__ = ["app"]
