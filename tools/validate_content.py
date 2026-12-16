"""Validate content/questions.json.

1. Schema checks (required fields, unique ids, blanks match templates).
2. Re-derive each answer from its `calc` spec and compare to the stated answer.

Run from the project root:  python tools/validate_content.py
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from chemdi.checking import count_sig_figs
from chemdi.formatting import format_sig

MASSES = json.loads((ROOT / "content/atomic_masses.json").read_text(encoding="utf-8"))
ELEMENTS = MASSES["elements"]
NA = MASSES["avogadro"]

MASS_TO_G = {"g": 1, "mg": 1e-3, "kg": 1e3}


def parse_formula(formula):
    """'Co(NH3)6Cl3' -> {'Co': 1, 'N': 6, 'H': 18, 'Cl': 3}"""
    stack = [{}]
    i = 0
    while i < len(formula):
        ch = formula[i]
        if ch == "(":
            stack.append({})
            i += 1
        elif ch == ")":
            i += 1
            m = re.match(r"\d+", formula[i:])
            mult = int(m.group()) if m else 1
            i += len(m.group()) if m else 0
            group = stack.pop()
            for el, n in group.items():
                stack[-1][el] = stack[-1].get(el, 0) + n * mult
        else:
            m = re.match(r"([A-Z][a-z]?)(\d*)", formula[i:])
            if not m:
                raise ValueError(f"Cannot parse formula {formula!r} at {i}")
            el, n = m.group(1), int(m.group(2) or 1)
            if el not in ELEMENTS:
                raise KeyError(f"Element {el} missing from atomic_masses.json")
            stack[-1][el] = stack[-1].get(el, 0) + n
            i += len(m.group())
    return stack[0]


def molar_mass(formula):
    return sum(ELEMENTS[el] * n for el, n in parse_formula(formula).items())


def compute(calc):
    kind = calc["kind"]
    given = calc.get("given", {})
    # kinds that need no single formula
    if kind == "molar_mass_from_data":
        return given["mass_g"] / given["mol"]
    if kind == "compare_molecules":
        counts = {s["formula"]: s["mass_g"] / molar_mass(s["formula"]) for s in calc["samples"]}
        return max(counts, key=counts.get)

    f = calc["formula"]
    comp = parse_formula(f)
    if kind == "molar_mass":
        return molar_mass(f)
    if kind == "formula_count":
        return comp[calc["element"]]
    if kind == "mass_per_molecule":
        return molar_mass(f) / NA
    if kind == "particles_to_mol":
        return given["value"] / NA
    if kind == "particles_to_mass":
        return given["value"] / NA * molar_mass(f) / MASS_TO_G[calc["target_unit"]]
    if kind == "mol_to_mass":
        return given["value"] * molar_mass(f) / MASS_TO_G[calc["target_unit"]]
    if kind == "mass_to_mol":
        mol = given["value"] * MASS_TO_G[given["unit"]] / molar_mass(f)
        return mol * comp[calc["element"]] if "element" in calc else mol
    if kind in ("mass_to_particles", "mol_to_particles"):
        if kind == "mass_to_particles":
            mol = given["value"] * MASS_TO_G[given["unit"]] / molar_mass(f)
        else:
            mol = given["value"]
        particles = mol * NA
        p = calc["particle"]
        if p == "formula_units":
            return particles
        if p == "atoms_of_element":
            return particles * comp[calc["element"]]
        if p == "total_atoms":
            return particles * sum(comp.values())
        raise ValueError(f"Unknown particle type {p}")
    raise ValueError(f"Unknown calc kind {kind}")


def main():
    data = json.loads((ROOT / "content/questions.json").read_text(encoding="utf-8"))
    qs = data["questions"]
    errors, seen = [], set()
    print(f"{'id':<10}{'stated':>14}{'computed':>14}{'diff %':>9}  status")
    for q in qs:
        qid = q["id"]
        if qid in seen:
            errors.append(f"{qid}: duplicate id")
        seen.add(qid)
        for field in ("tier", "type", "skills", "prompt", "calc"):
            if field not in q:
                errors.append(f"{qid}: missing {field}")

        if q["type"] == "fill_in_steps":
            used = set(re.findall(r"\{(b\d+)\}", " ".join(s["template"] for s in q["steps"])))
            if used != set(q["blanks"]):
                errors.append(f"{qid}: blanks {sorted(q['blanks'])} != template placeholders {sorted(used)}")
            stated = list(q["blanks"].values())[-1]["answer"]  # final blank = final answer
            for b, spec in q["blanks"].items():
                sf = spec.get("sig_figs")
                if sf is None and not spec.get("exact"):
                    errors.append(f"{qid}.{b}: needs sig_figs (or exact: true for a counted number)")
                elif sf is not None and count_sig_figs(format_sig(spec["answer"], sf)) != sf:
                    errors.append(f"{qid}.{b}: answer {spec['answer']} cannot be written with {sf} sig figs unambiguously")
        else:
            stated = q["answer"]["value"]

        computed = compute(q["calc"])
        if q["type"] == "short_text":
            ok = stated == computed
            if not ok:
                errors.append(f"{qid}: stated {stated} vs computed {computed}")
            print(f"{qid:<10}{stated:>14}{computed:>14}{'':>9}  {'ok' if ok else 'MISMATCH'}")
            continue
        tol = q.get("tolerance_pct", 1.0)
        diff = 0.0 if stated == computed else abs(stated - computed) / abs(computed) * 100
        ok = diff <= tol if tol > 0 else stated == computed
        if not ok:
            errors.append(f"{qid}: stated {stated} vs computed {computed:.6g} ({diff:.2f}% > {tol}%)")
        print(f"{qid:<10}{stated:>14.5g}{computed:>14.5g}{diff:>9.3f}  {'ok' if ok else 'MISMATCH'}")

    print(f"\n{len(qs)} questions checked.")
    if errors:
        print("\nPROBLEMS:")
        for e in errors:
            print(" -", e)
        sys.exit(1)
    print("All answers reproduce within tolerance.")


if __name__ == "__main__":
    main()
