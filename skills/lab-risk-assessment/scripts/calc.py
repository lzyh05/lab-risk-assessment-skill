#!/usr/bin/env python3
"""
Deterministic mmol / equivalence / significant-figure calculator for the
lab-risk-assessment skill.

Why this exists as a script rather than being done by the LLM inline:
arithmetic (especially sig-fig rounding and picking the correct limiting
reagent) is exactly the kind of thing LLMs quietly get wrong, and a wrong
number in a risk assessment is worse than a missing one. This script is the
single source of truth for every number that ends up in the FW/Dens/Vol/
Mass/mmol/Equiv columns.

Usage:
    python calc.py input.json > output.json

Input JSON schema (a list of chemical rows) — see references/extraction_schema.md
for the full spec and worked examples. Minimal shape:

{
  "chemicals": [
    {
      "index": 1,
      "name": "Ferrocene",
      "role": "reagent",              # reagent | catalyst | product | byproduct | workup
      "quantity_type": "mmol",        # mass | volume | mmol | conc_volume | drops | gas_mmol
      "value": 0.538,                 # primary numeric value (meaning depends on quantity_type)
      "value_high": null,             # optional, for ranges e.g. "80-100 mmol" -> value=80, value_high=100
      "concentration_M": null,        # required for quantity_type == "conc_volume"
      "fw": 186.03,                   # formula weight, unrounded if possible; null if unknown
      "density_g_per_mL": null,       # null if not applicable/unknown
      "is_estimated": false,          # true for drops / "ca." values -> allows lower sig figs, adds "ca." prefix
      "is_xs": false                  # true if procedure marks this as excess / in-situ-generated / open-ended
    }
  ]
}

Output: the same list, with fw_display, dens_display, vol_display,
mass_display, mmol_display, equiv_display filled in, plus a "warnings" list
of anything that needs human attention (e.g. missing FW, ambiguous XS call).
"""
import json
import sys
from decimal import Decimal, ROUND_HALF_UP

R = 0.082057  # L*atm/(mol*K)
T_KELVIN = 298.15  # 25 degrees C
P_ATM = 1.0
DROP_TO_ML = 0.5


def fmt_sig(x, sig):
    """Format a number to `sig` significant figures as a fixed-point string,
    preserving trailing zeros the way a scientist would write them (e.g.
    5.29, not 5.3; 12.0, not 12).

    Uses decimal.Decimal rather than a log10-based rounder or Python's
    general '%g' format: log10 is numerically unstable exactly at powers of
    ten (0.1, 100, ...), and '%g' silently switches to exponential notation
    (e.g. "2.4e+03") once the exponent reaches the significant-figure count,
    which is unreadable in a chemistry table where everyone expects "2400".
    """
    if x is None:
        return None
    if x == 0:
        return "0." + "0" * (sig - 1) if sig > 1 else "0"
    d = Decimal(str(x))
    sign, digits, exponent = d.as_tuple()
    adjusted_exp = exponent + len(digits) - 1  # position of the most significant digit
    quant_exp = adjusted_exp - sig + 1
    quant = Decimal(1).scaleb(quant_exp)
    rounded = d.quantize(quant, rounding=ROUND_HALF_UP)
    return format(rounded, "f")


def fmt_volume(vol_mL, sig):
    """Format a volume given in mL, switching to litres above 1000 mL so gas
    volumes (often several litres) don't read as an ugly 4-5 digit mL figure."""
    if vol_mL >= 1000:
        return f"{fmt_sig(vol_mL / 1000, sig)} L"
    return f"{fmt_sig(vol_mL, sig)} mL"


def fmt_fw(fw):
    if fw is None:
        return None
    return f"{fw:.2f}"


def compute_mmol_and_mass(row, warnings):
    """Returns (mmol_raw, mass_raw_g, vol_raw_mL) using unrounded FW throughout."""
    qtype = row["quantity_type"]
    fw = row.get("fw")
    density = row.get("density_g_per_mL")
    value = row.get("value")
    value_high = row.get("value_high")

    if qtype == "mass":
        mass_g = value
        if fw is None:
            warnings.append(f"[{row['name']}] mass given but FW unknown -> cannot compute mmol")
            return None, mass_g, None
        mmol = mass_g / fw * 1000
        return mmol, mass_g, None

    if qtype == "volume":
        vol_mL = value
        if density is None:
            warnings.append(f"[{row['name']}] volume given but density unknown -> cannot compute mass/mmol")
            return None, None, vol_mL
        mass_g = vol_mL * density
        if fw is None:
            warnings.append(f"[{row['name']}] volume given but FW unknown -> cannot compute mmol")
            return None, mass_g, vol_mL
        mmol = mass_g / fw * 1000
        return mmol, mass_g, vol_mL

    if qtype == "mmol":
        mmol = value
        mass_g = (mmol / 1000 * fw) if fw is not None else None
        return mmol, mass_g, None

    if qtype == "conc_volume":
        conc = row.get("concentration_M")
        vol_mL = value
        if conc is None:
            warnings.append(f"[{row['name']}] conc_volume type but concentration_M missing")
            return None, None, vol_mL
        mmol = conc * (vol_mL / 1000) * 1000  # = conc * vol_mL
        # Prefer density x volume for mass: a reagent dispensed as "X M
        # solution" (e.g. 1M DIBAL-H in a hydrocarbon solvent) often has no
        # single meaningful FW for "the solution", but density x volume of
        # solution dispensed is exactly the mass figure a risk assessment
        # wants. Fall back to FW-based mass only when density isn't given
        # but FW is (e.g. a solution of a well-characterised solute where
        # pure-solute mass is the more useful figure).
        if density is not None:
            mass_g = vol_mL * density
        elif fw is not None:
            mass_g = mmol / 1000 * fw
        else:
            mass_g = None
        return mmol, mass_g, vol_mL

    if qtype == "drops":
        drops = value
        vol_mL = drops * DROP_TO_ML
        row["is_estimated"] = True
        if density is None:
            warnings.append(f"[{row['name']}] drops converted to volume but density unknown -> cannot compute mass/mmol")
            return None, None, vol_mL
        mass_g = vol_mL * density
        mmol = (mass_g / fw * 1000) if fw is not None else None
        if fw is None:
            warnings.append(f"[{row['name']}] drops converted but FW unknown -> cannot compute mmol")
        return mmol, mass_g, vol_mL

    if qtype == "gas_mmol":
        # value (and optional value_high) are mmol of gas; back-calculate volume via PV=nRT
        mmol_point = value if value_high is None else (value + value_high) / 2
        n_mol = mmol_point / 1000
        vol_L = n_mol * R * T_KELVIN / P_ATM
        vol_mL = vol_L * 1000
        row["is_estimated"] = True
        if value_high is not None:
            n_lo, n_hi = value / 1000, value_high / 1000
            vol_lo_L = n_lo * R * T_KELVIN / P_ATM
            vol_hi_L = n_hi * R * T_KELVIN / P_ATM
            row["_vol_range_L"] = (vol_lo_L, vol_hi_L)
        return mmol_point, None, vol_mL

    warnings.append(f"[{row['name']}] unknown quantity_type '{qtype}'")
    return None, None, None


def process(chemicals):
    warnings = []

    # Pass 1: compute raw (unrounded) mmol/mass/vol for every row.
    for row in chemicals:
        mmol_raw, mass_raw, vol_raw = compute_mmol_and_mass(row, warnings)
        row["_mmol_raw"] = mmol_raw
        row["_mass_raw"] = mass_raw
        row["_vol_raw"] = vol_raw
        if row.get("is_xs") and row["quantity_type"] not in ("gas_mmol",):
            # XS rows still get a representative mmol value; no special handling needed here.
            pass

    # Pass 2: determine limiting reagent = min mmol among stoichiometric roles
    # (reagent, catalyst, product, byproduct), EXCLUDING rows marked is_xs
    # (an excess/in-situ reagent can't be the limiting one) and workup rows.
    stoich_roles = {"reagent", "catalyst", "product", "byproduct"}
    candidates = [
        r for r in chemicals
        if r["role"] in stoich_roles and not r.get("is_xs") and r["_mmol_raw"] is not None
    ]
    if not candidates:
        warnings.append("No non-XS stoichiometric rows with a computable mmol value -> cannot establish limiting reagent / equivalence basis")
        limiting_mmol = None
    else:
        limiting_row = min(candidates, key=lambda r: r["_mmol_raw"])
        limiting_mmol = limiting_row["_mmol_raw"]

    # Pass 3: build display values.
    for row in chemicals:
        est = row.get("is_estimated", False)
        prefix = "ca. " if est else ""

        row["fw_display"] = fmt_fw(row.get("fw"))
        row["dens_display"] = (f"{row['density_g_per_mL']} g/mL" if row.get("density_g_per_mL") is not None else None)

        if row.get("_vol_range_L") is not None:
            lo_mL, hi_mL = row["_vol_range_L"][0] * 1000, row["_vol_range_L"][1] * 1000
            lo_str = fmt_volume(lo_mL, 2)
            hi_str = fmt_volume(hi_mL, 2)
            row["vol_display"] = f"ca. {lo_str}-{hi_str}"
        elif row["_vol_raw"] is not None:
            sig = 2 if est else 3
            row["vol_display"] = f"{prefix}{fmt_volume(row['_vol_raw'], sig)}"
        else:
            row["vol_display"] = None

        if row["_mass_raw"] is not None:
            sig = 2 if est else 3
            row["mass_display"] = f"{prefix}{fmt_sig(row['_mass_raw'], sig)} g"
        else:
            row["mass_display"] = None

        if row["_mmol_raw"] is not None:
            row["mmol_display"] = f"{prefix}{fmt_sig(row['_mmol_raw'], 3)}"
        else:
            row["mmol_display"] = None

        # Equivalence
        if row["role"] == "workup":
            row["equiv_display"] = None  # deliberately left blank per plan section 3.1
        elif row.get("is_xs"):
            row["equiv_display"] = "XS"
        elif row["_mmol_raw"] is not None and limiting_mmol:
            equiv = row["_mmol_raw"] / limiting_mmol
            row["equiv_display"] = f"{prefix}{equiv:.1f}"
        else:
            row["equiv_display"] = None
            if row["role"] in stoich_roles:
                warnings.append(f"[{row['name']}] stoichiometric role but equivalence could not be computed")

        # Clean up internal-only keys before output
        for k in ("_mmol_raw", "_mass_raw", "_vol_raw", "_vol_range_L"):
            row.pop(k, None)

    return chemicals, warnings


def main():
    data = json.load(sys.stdin) if len(sys.argv) < 2 else json.load(open(sys.argv[1]))
    chemicals, warnings = process(data["chemicals"])
    out = {"chemicals": chemicals, "warnings": warnings}
    json.dump(out, sys.stdout, indent=2)
    print()


if __name__ == "__main__":
    main()
