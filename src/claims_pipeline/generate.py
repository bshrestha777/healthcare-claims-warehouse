"""Create synthetic monthly claim extracts, including the defects real feeds contain.

Nothing here comes from real patients. The random seed is fixed, so every run writes
the same files.
"""

import csv
import random
from calendar import monthrange
from datetime import date, timedelta
from pathlib import Path

MONTHS = [date(2026, m, 1) for m in range(1, 7)]
PLANS = ["HMO", "PPO", "HDHP"]
STATES = ["TX", "MN", "CA", "WA"]
SPECIALTIES = ["Primary Care", "Cardiology", "Orthopedics", "Radiology", "Behavioral Health"]
PROCEDURES = {"99213": 140, "99214": 210, "93000": 95, "71046": 160, "90834": 175, "73721": 900}

MEMBER_COLUMNS = ["member_id", "plan_type", "state", "enrollment_date", "termination_date"]
PROVIDER_COLUMNS = ["provider_id", "specialty", "state"]
CLAIM_COLUMNS = [
    "claim_id",
    "claim_version",
    "member_id",
    "provider_id",
    "procedure_code",
    "service_date",
    "claim_status",
    "billed_amount",
    "allowed_amount",
    "paid_amount",
]


def month_end(first_day: date) -> date:
    return first_day.replace(day=monthrange(first_day.year, first_day.month)[1])


def _write(path: Path, columns: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def _price(rng: random.Random, claim: dict) -> None:
    billed = PROCEDURES[claim["procedure_code"]] * rng.uniform(0.9, 1.4)
    allowed = billed * rng.uniform(0.55, 0.85)
    paid = 0 if claim["claim_status"] == "DENIED" else allowed * rng.uniform(0.7, 1.0)
    claim["billed_amount"] = f"{billed:.2f}"
    claim["allowed_amount"] = f"{allowed:.2f}"
    claim["paid_amount"] = f"{paid:.2f}"


def _break(rng: random.Random, claim: dict, batch_end: date) -> dict:
    """Return a copy of a claim with one realistic defect."""
    bad = dict(claim)
    defect = rng.choice(["member", "date", "future", "negative", "overpaid"])
    if defect == "member":
        bad["member_id"] = ""
    elif defect == "date":
        bad["service_date"] = "not-a-date"
    elif defect == "future":
        bad["service_date"] = (batch_end + timedelta(days=40)).isoformat()
    elif defect == "negative":
        bad["billed_amount"] = f"-{claim['billed_amount']}"
    else:
        bad["paid_amount"] = f"{float(claim['allowed_amount']) + 50:.2f}"
    return bad


def generate(output: Path, members: int = 500, claims_per_month: int = 1000, seed: int = 7) -> None:
    rng = random.Random(seed)
    providers = [
        {
            "provider_id": f"P{i:04d}",
            "specialty": rng.choice(SPECIALTIES),
            "state": rng.choice(STATES),
        }
        for i in range(1, 41)
    ]
    roster: dict[str, dict] = {}
    next_claim = 1
    open_corrections: list[dict] = []

    for index, first_day in enumerate(MONTHS):
        last_day = month_end(first_day)
        folder = output / f"batch_date={last_day.isoformat()}"

        # New members join each month, some change plan or state, and a few leave.
        changed: dict[str, dict] = {}
        for _ in range(members if index == 0 else members // 25):
            member_id = f"M{len(roster) + 1:05d}"
            enrolled = date(2025, rng.randint(1, 12), 1) if index == 0 else first_day
            roster[member_id] = changed[member_id] = {
                "member_id": member_id,
                "plan_type": rng.choice(PLANS),
                "state": rng.choice(STATES),
                "enrollment_date": enrolled.isoformat(),
                "termination_date": "",
            }
        if index > 0:
            existing = [m for m in roster if m not in changed and not roster[m]["termination_date"]]
            for member_id in rng.sample(existing, members // 20):
                member = dict(roster[member_id])
                action = rng.choice(["plan", "state", "leave", "resend"])
                if action == "plan":
                    member["plan_type"] = rng.choice([p for p in PLANS if p != member["plan_type"]])
                elif action == "state":
                    member["state"] = rng.choice([s for s in STATES if s != member["state"]])
                elif action == "leave":
                    member["termination_date"] = last_day.isoformat()
                roster[member_id] = changed[member_id] = member

        eligible = [
            m
            for m, row in roster.items()
            if not row["termination_date"] or row["termination_date"] >= first_day.isoformat()
        ]
        claims = open_corrections
        open_corrections = []
        for _ in range(claims_per_month):
            claim = {
                "claim_id": f"C{next_claim:07d}",
                "claim_version": 1,
                "member_id": rng.choice(eligible),
                "provider_id": rng.choice(providers)["provider_id"],
                "procedure_code": rng.choice(list(PROCEDURES)),
                "service_date": (
                    first_day + timedelta(days=rng.randrange(last_day.day))
                ).isoformat(),
                "claim_status": "DENIED" if rng.random() < 0.1 else "PAID",
            }
            next_claim += 1
            _price(rng, claim)
            roll = rng.random()
            if roll < 0.02:
                claims.append(_break(rng, claim, last_day))
                continue
            claims.append(claim)
            if roll < 0.03:
                claims.append(dict(claim))  # the same row sent twice
            elif roll < 0.07:
                # A correction that arrives in next month's file.
                fixed = dict(claim, claim_version=2, claim_status="PAID")
                _price(rng, fixed)
                open_corrections.append(fixed)

        _write(folder / "members.csv", MEMBER_COLUMNS, list(changed.values()))
        _write(folder / "providers.csv", PROVIDER_COLUMNS, providers)
        _write(folder / "claims.csv", CLAIM_COLUMNS, claims)
