"""Instance FG-B3B4AE9CAC: night-shift job assignment, OR-Tools CP-SAT.
Run:  pip install ortools && python model.py
"""
import json
from ortools.sat.python import cp_model

INSTANCE = "FG-B3B4AE9CAC"
TARGET = 30
JOBS = [f"J{i}" for i in range(1, 19)]   # J1 J2 J3 J4 J5 J6 J7 J8 J9 J10 J11 J12 J13 J14 J15 J16 J17 J18
LINES = ["M1", "M2", "M3", "M4", "M5", "M6"]  # tier 1 (highest) to tier 6

# Running cost, one row per job, columns M1..M6
ROWS = {
    "J1": [1, 13, 8, 10, 10, 13],   "J2": [11, 7, 12, 1, 7, 9],
    "J3": [11, 2, 13, 9, 13, 8],    "J4": [9, 8, 2, 10, 12, 7],
    "J5": [10, 13, 10, 12, 7, 1],   "J6": [7, 3, 9, 9, 10, 9],
    "J7": [9, 13, 13, 1, 12, 10],   "J8": [3, 12, 11, 8, 7, 8],
    "J9": [2, 12, 10, 10, 8, 1],    "J10": [8, 11, 11, 8, 2, 11],
    "J11": [10, 12, 9, 3, 8, 7],    "J12": [12, 13, 2, 8, 8, 10],
    "J13": [10, 8, 8, 11, 7, 1],    "J14": [10, 11, 8, 11, 2, 9],
    "J15": [7, 8, 7, 11, 1, 13],    "J16": [13, 11, 1, 9, 10, 8],
    "J17": [8, 11, 13, 13, 10, 1],  "J18": [13, 11, 10, 12, 9, 1],
}
COST = {j: dict(zip(LINES, ROWS[j])) for j in JOBS}

# Section B (clearances), with Section G applied: J18 keeps M6
ALLOWED = {
    "J1": "M1 M6",        "J2": "M1 M4 M5",     "J3": "M1 M2 M4 M5",
    "J4": "M2 M3 M4",     "J5": "M1 M3 M5 M6",  "J6": "M2 M4 M5 M6",
    "J7": "M1 M3 M4",     "J8": "M1 M2 M5",     "J9": "M1 M2 M4 M6",
    "J10": "M2 M3 M4 M5", "J11": "M1 M3 M4",    "J12": "M1 M3 M4 M5",
    "J13": "M5 M6",       "J14": "M4 M5",       "J15": "M2 M5",
    "J16": "M1 M3 M4 M5", "J17": "M1 M3 M5 M6", "J18": "M1 M4 M6",
}
ALLOWED = {j: ALLOWED[j].split() for j in JOBS}
CAPACITY = 4                       # Section A
EXACT = {"M1": 3}                  # Section E2
APART = [("J15", "J9"), ("J1", "J14"), ("J3", "J7"), ("J14", "J2"), ("J16", "J18")]  # C
HIGHER = [("J12", "J7"), ("J16", "J15"), ("J4", "J15"), ("J8", "J4")]  # D: tier(a) < tier(b)

model = cp_model.CpModel()
x = {(j, l): model.NewBoolVar(f"{j}_{l}") for j in JOBS for l in LINES}
tier = {j: sum((i + 1) * x[j, l] for i, l in enumerate(LINES)) for j in JOBS}

for j in JOBS:
    model.AddExactlyOne(x[j, l] for l in LINES)
    for l in LINES:
        if l not in ALLOWED[j]:
            model.Add(x[j, l] == 0)
for l in LINES:
    model.Add(sum(x[j, l] for j in JOBS) <= CAPACITY)
for l, n in EXACT.items():
    model.Add(sum(x[j, l] for j in JOBS) == n)
for a, b in APART:
    for l in LINES:
        model.AddBoolOr([x[a, l].Not(), x[b, l].Not()])
for a, b in HIGHER:
    model.Add(tier[a] < tier[b])
model.Minimize(sum(COST[j][l] * x[j, l] for j in JOBS for l in LINES))

solver = cp_model.CpSolver()
status = solver.Solve(model)
assert status == cp_model.OPTIMAL, solver.StatusName(status)
plan = {j: next(l for l in LINES if solver.Value(x[j, l])) for j in JOBS}

# Independent check in plain Python
loads = {l: list(plan.values()).count(l) for l in LINES}
assert all(plan[j] in ALLOWED[j] for j in JOBS)
assert all(n <= CAPACITY for n in loads.values())
assert all(loads[l] == n for l, n in EXACT.items())
assert all(plan[a] != plan[b] for a, b in APART)
assert all(LINES.index(plan[a]) < LINES.index(plan[b]) for a, b in HIGHER)
total = sum(COST[j][plan[j]] for j in JOBS)

print("Instance:", INSTANCE, "| loads:", loads, "| cost:", total, "| target:", TARGET)
print(json.dumps({"assignment": plan, "objective": total}))
