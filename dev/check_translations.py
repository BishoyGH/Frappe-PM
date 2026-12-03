"""Validate translation CSVs: two columns, no empty values, same source strings in every language."""

import csv
import glob
import sys

sets = {}
errors = []
for f in sorted(glob.glob("frappe_pm/translations/*.csv")):
    keys = []
    for n, row in enumerate(csv.reader(open(f, encoding="utf-8")), 1):
        if len(row) != 2 or not all(c.strip() for c in row):
            errors.append(f"{f}:{n}: expected two non-empty columns")
            continue
        keys.append(row[0])
    sets[f] = set(keys)
    if len(keys) != len(sets[f]):
        errors.append(f"{f}: duplicate source strings")
if not sets:
    errors.append("no translation files found")
base = next(iter(sets.values()), set())
for f, s in sets.items():
    if s != base:
        errors.append(f"{f}: source strings differ from the other languages")
if errors:
    print("\n".join(errors))
    sys.exit(1)
print(f"checked {len(sets)} translation files, {len(base)} strings each")
