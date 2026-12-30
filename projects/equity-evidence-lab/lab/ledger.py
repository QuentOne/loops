"""Record of every configuration ever run: one row each, never removed.

Cost levels are sensitivities of one configuration, so they get no row.
"""
import csv
from pathlib import Path

FIELDS = ["role", "rule", "parameters", "data", "sample_start", "sample_end", "execution_lag"]


def read(path):
    if not Path(path).exists():
        return []
    with open(path, newline="") as handle:
        return list(csv.DictReader(handle))


def register(path, **config):
    """Add the configuration unless the same one is there. True if added."""
    if set(config) != set(FIELDS):
        raise ValueError(f"a ledger row needs exactly {FIELDS}")
    row = {field: str(config[field]) for field in FIELDS}
    rows = read(path)
    if row in rows:
        return False
    with open(path, "w", newline="") as handle:
        writer = csv.DictWriter(handle, FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows + [row])
    return True


def count_trials(path):
    """Number of trials ever run: the count every correction uses."""
    return sum(row["role"] == "trial" for row in read(path))
