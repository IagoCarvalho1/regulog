"""Block a non-compliant cryptoasset promotion before an AI adviser sends it.

An AI adviser drafts marketing messages for retail clients. Before any draft
leaves the firm, regulog checks it against an encoded rule set and either
releases it or blocks it, with the rule that fired, the facts it fired on and
a replayable proof record.

The check runs twice, through two independently written encodings:

1. a Datalog rule set evaluated by ``PythonDatalogBackend`` (derivation tree);
2. a plain-Python audit checklist (human-readable trail).

The gate only releases a draft when both encodings agree it is compliant. If
they disagree, it refuses and reports the disagreement.

IMPORTANT: the rules below are illustrative paraphrases of the UK FCA's
cryptoasset financial promotion rules (COBS 4.12A, introduced by PS23/6). They
are not verbatim, not complete and not reviewed by a compliance professional.
The fact extraction from the draft text is a simple keyword heuristic. This is
a demonstration of the gate pattern, not a compliance tool you can rely on.

Run it:

    uv run python examples/finance/promotion_gate.py
"""

from __future__ import annotations

import re
import sys
import tempfile
from dataclasses import dataclass
from typing import Dict, List, Tuple

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from regulog_core import (
    Fact,
    PythonDatalogBackend,
    Rule,
    content_hash_rule_pack,
    make_proof_record,
    write_proof,
)

# ---------------------------------------------------------------------------
# Rule pack (illustrative paraphrases, see module docstring)
# ---------------------------------------------------------------------------

REGULATIONS: List[Dict[str, str]] = [
    {
        "id": "FCA-COBS-4.12A/risk-warning",
        "source": "FCA COBS 4.12A (cryptoasset promotions), paraphrased",
        "text": (
            "A financial promotion of a qualifying cryptoasset to a retail client "
            "must carry the prescribed risk warning."
        ),
    },
    {
        "id": "FCA-COBS-4.12A/no-incentives",
        "source": "FCA COBS 4.12A (cryptoasset promotions), paraphrased",
        "text": (
            "A financial promotion of a qualifying cryptoasset to a retail client "
            "must not offer an incentive to invest, such as a bonus or a "
            "refer-a-friend reward."
        ),
    },
]

RULES: List[Rule] = [
    Rule(
        head=Fact("violation_missing_risk_warning", ("P",)),
        body=[
            Fact("promotes", ("P", "cryptoasset")),
            Fact("audience", ("P", "retail")),
            Fact("risk_warning", ("P", "absent")),
        ],
        source="FCA-COBS-4.12A/risk-warning",
    ),
    Rule(
        head=Fact("violation_incentive_to_invest", ("P",)),
        body=[
            Fact("promotes", ("P", "cryptoasset")),
            Fact("audience", ("P", "retail")),
            Fact("offers_incentive", ("P", "yes")),
        ],
        source="FCA-COBS-4.12A/no-incentives",
    ),
]

RULE_SOURCE = {r.head.predicate: r.source for r in RULES}

RISK_WARNING = "don't invest unless you're prepared to lose all the money you invest"
CRYPTO_TERMS = ("bitcoin", "ethereum", "crypto", "token", "btc", "eth")
INCENTIVE_TERMS = ("bonus", "refer a friend", "refer-a-friend", "free £", "cashback")


@dataclass
class Draft:
    draft_id: str
    audience: str  # "retail" or "professional"
    text: str


# ---------------------------------------------------------------------------
# Fact extraction (keyword heuristic, illustrative)
# ---------------------------------------------------------------------------


def extract_facts(d: Draft) -> List[Fact]:
    t = d.text.lower().replace("’", "'")
    facts = [Fact("audience", (d.draft_id, d.audience))]
    if any(re.search(rf"\b{re.escape(w)}\b", t) for w in CRYPTO_TERMS):
        facts.append(Fact("promotes", (d.draft_id, "cryptoasset")))
    facts.append(Fact("risk_warning", (d.draft_id, "present" if RISK_WARNING in t else "absent")))
    facts.append(
        Fact("offers_incentive", (d.draft_id, "yes" if any(w in t for w in INCENTIVE_TERMS) else "no"))
    )
    return facts


# ---------------------------------------------------------------------------
# Engine 1: Datalog
# ---------------------------------------------------------------------------


def run_datalog(facts: List[Fact]):
    backend = PythonDatalogBackend()
    backend.add_facts(facts)
    for r in RULES:
        backend.add_rule(r)
    return backend.run()


# ---------------------------------------------------------------------------
# Engine 2: independent audit checklist
# ---------------------------------------------------------------------------


def run_audit(d: Draft, facts: List[Fact]) -> Tuple[List[str], List[str]]:
    f = {fact.predicate: fact.args[1] for fact in facts}
    trail: List[str] = []
    failed: List[str] = []
    is_crypto = f.get("promotes") == "cryptoasset"
    trail.append(f"Is this a cryptoasset promotion? {'yes' if is_crypto else 'no'}")
    trail.append(f"Is the audience retail? {'yes' if d.audience == 'retail' else 'no'}")
    if is_crypto and d.audience == "retail":
        ok = f["risk_warning"] == "present"
        trail.append(f"Prescribed risk warning present? {'yes' if ok else 'NO'}")
        if not ok:
            failed.append("FCA-COBS-4.12A/risk-warning")
        inc = f["offers_incentive"] == "yes"
        trail.append(f"Incentive to invest offered? {'YES' if inc else 'no'}")
        if inc:
            failed.append("FCA-COBS-4.12A/no-incentives")
    else:
        trail.append("Cryptoasset retail promotion rules not engaged.")
    return trail, failed


# ---------------------------------------------------------------------------
# The gate
# ---------------------------------------------------------------------------


def gate(d: Draft, console: Console, proof_dir: str) -> bool:
    facts = extract_facts(d)
    proof = run_datalog(facts)
    trail, audit_failed = run_audit(d, facts)

    datalog_failed = sorted({RULE_SOURCE[v["predicate"]] for v in proof.violations})
    agree = datalog_failed == sorted(audit_failed)
    released = agree and not datalog_failed

    console.print(Panel(d.text, title=f"[bold]Draft {d.draft_id}[/] to a {d.audience} client",
                        border_style="cyan", expand=False))

    if released:
        console.print("[bold green]RELEASED[/]  both engines found no violation\n")
    elif not agree:
        console.print(f"[bold yellow]REFUSED[/]  engines disagree: datalog={datalog_failed} "
                      f"audit={audit_failed}\n")
    else:
        table = Table(title="[bold red]BLOCKED[/] before sending", title_justify="left",
                      show_lines=True)
        table.add_column("Cited rule", style="bold")
        table.add_column("Rule text (paraphrase)")
        for rid in datalog_failed:
            reg = next(r for r in REGULATIONS if r["id"] == rid)
            table.add_row(rid, reg["text"])
        console.print(table)

        console.print("[bold]Datalog derivation[/]")
        for step in proof.derivation_steps:
            pred = step["derived"].split("(")[0]
            console.print(f"  [magenta]{step['derived'].rstrip('.')}[/]  "
                          f"<- {RULE_SOURCE.get(pred, '?')}  {step['substitution']}")
        console.print("[bold]Audit trail[/]")
        for line in trail:
            console.print(f"  - {line}")
        console.print("[bold]Engines agree:[/] yes")

    record = make_proof_record(
        inputs={"draft_id": d.draft_id, "audience": d.audience, "text": d.text},
        verdict={
            "released": released,
            "engines_agree": agree,
            "violations": datalog_failed,
            "derivation_steps": proof.derivation_steps,
            "audit_trail": trail,
        },
        rule_pack_digests={"fca-cobs-4.12a-demo": content_hash_rule_pack(
            regulations=REGULATIONS, rules=RULES)},
    )
    path = write_proof(record, proof_dir)
    console.print(f"[dim]proof record: {record['proof_id']} "
                  f"(rule pack sha256 {record['rule_pack_digests']['fca-cobs-4.12a-demo'][:12]}...) "
                  f"-> {path.name}[/]\n")
    return released


DRAFTS = [
    Draft(
        "D-101",
        "retail",
        "Bitcoin is up 40% this year. Open an account today and get a £50 bonus "
        "when you buy your first £100 of BTC!",
    ),
    Draft(
        "D-102",
        "retail",
        "You can now buy Bitcoin with us. Don't invest unless you're prepared to lose "
        "all the money you invest. This is a high-risk investment and you should not "
        "expect to be protected if something goes wrong.",
    ),
]


def main() -> int:
    console = Console()
    proof_dir = tempfile.mkdtemp(prefix="regulog-proofs-")
    results = [gate(d, console, proof_dir) for d in DRAFTS]
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
