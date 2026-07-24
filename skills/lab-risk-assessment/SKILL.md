---
name: lab-risk-assessment
description: Generates a draft Imperial College Chemistry Reaction Risk Assessment (RA/RRA) Excel table from a narrative synthesis lab procedure — extracts every chemical and its quantity from the prose, computes mmol/equivalence with a deterministic script, looks up GHS hazard (H-code) data, and fills the RA table plus Additional Control Measures in the exact LabArchives format. Use this skill whenever the user uploads or references a lab/synthesis procedure (PDF, Word doc, or pasted text) and wants a risk assessment, RA, RRA, COSHH-style hazard table, or says things like "fill in my RA", "do the risk assessment for this experiment", "generate the hazard table for this synthesis", or pastes a chemicals-and-hazards list from a lab script — even if they don't name the skill explicitly or use these exact words. This is a specialised chemistry/lab-safety workflow, not a generic spreadsheet task — prefer it over building an ad hoc table by hand whenever the source is a real experimental procedure.
---

# Lab Risk Assessment (RA) Generator

## What this produces, and what it doesn't

The output is a **draft** — an Excel file matching the Imperial College
Chemistry RA table format, pre-filled as accurately as possible so a student
or researcher can review and correct it rather than starting from a blank
sheet. It is explicitly not a finished, submittable document: real lab
safety sign-off requires a human who actually did the experiment to confirm
every value. Say so in the output (the banner row in `build_excel.py`
already does this) and never quietly paper over a gap with an invented
number — a blank cell or a warning is the honest result when data can't be
found or a step in the procedure is genuinely ambiguous.

## Working efficiently

Two habits keep this pipeline fast without costing accuracy:

- **Don't multiply intermediate files.** `calc.py` reads from stdin or a
  file and writes to stdout — pipe the extracted-chemicals JSON straight
  through it (and straight into `build_excel.py`'s input assembly) rather
  than writing and re-reading a numbered file at every stage. Save a file
  when the user might want to inspect it or when you're genuinely
  checkpointing a large multi-stage procedure (e.g. two reaction stages),
  not as a default habit.
- **Keep warnings and per-row notes to one sentence each.** State what's
  uncertain and why in a single line; don't write a justifying paragraph for
  every judgment call. The reviewer can ask for more detail on any specific
  row — the warnings list's job is to tell them *where* to look, not to
  pre-argue the case.

## Pipeline overview

This is a five-stage pipeline. Stages 1 and 3 require judgment (an LLM
reading prose and making chemistry/safety calls); stages 2 and 5 are
mechanical and are handled by the bundled scripts so arithmetic and
formatting mistakes can't creep in.

1. **Extract** chemicals + raw quantities from the procedure text into an
   intermediate JSON (LLM judgment).
2. **Calculate** FW-based mass/volume/mmol/equivalence via `scripts/calc.py`
   (deterministic — always shell out to this, never compute equivalences or
   do sig-fig rounding by hand).
3. **Look up hazards** (GHS H-codes) per chemical and map them onto the
   12-column RA schema (LLM judgment + `references/hazard_mapping.md`).
4. **Detect high-hazard triggers** and draft Additional Control Measures text.
5. **Render** the final table via `scripts/build_excel.py` (deterministic).

### Stage 1: Extract chemicals into intermediate JSON

Read `references/extraction_schema.md` before starting — it has the full
JSON schema plus three worked examples (mass/volume/drops, an in-situ
"excess" gas case, and a hydrate-FW case) pulled from real Imperial
procedures. The short version:

- Every substance in the procedure with an explicit quantity goes in the
  table: reactants, catalysts/acid-base additives (these are **not**
  exempt from equivalence calculation — a common mistake is to treat
  catalysts as incidental), products, byproducts, and workup chemicals
  (extraction/wash/dry/recrystallisation solvents **and the reaction
  solvent itself** — see below).
- Classify each as `reagent` / `catalyst` / `product` / `byproduct` /
  `workup`. The role determines whether it gets an equivalence value later
  — workup chemicals go in the table but their Equiv cell stays blank
  (they're not part of the reaction stoichiometry). The test for `workup`
  vs `reagent` isn't *when* something is added, it's whether it's actually
  a reactant (a bond in it breaks/forms in the transformation) — a solvent
  used to dissolve a substrate before the real reagent goes in is `workup`
  just as much as the solvent used to extract the product afterward, even
  though it's added earlier and feels more "involved". An equivalence in
  the tens or hundreds on a `reagent` row is a tell that this got missed —
  see `references/extraction_schema.md` for the full reasoning and a case
  where getting this wrong produced exactly that.
- Pick a `quantity_type` per the pattern the text actually uses — mass,
  volume+density, mmol given directly, concentration×volume ("3 M NaOH,
  4 mL"), drops (1 drop ≈ 0.5 mL, mark `is_estimated`), or a gas given only
  as an mmol figure (back-calculate volume via ideal gas law, PV=nRT at
  25°C/1atm — `calc.py` does this automatically for `quantity_type:
  "gas_mmol"`).
- Watch for hydrates: if the procedure or the chemicals table names a
  hydrate form ("iron(II) chloride tetrahydrate"), use the hydrate's FW,
  not the anhydrous form's, even if the procedure body just says "iron
  chloride".
- Watch for "excess"/in-situ language ("generate a slow stream of X...
  until Y is consumed") — set `is_xs: true`. The Equiv cell becomes "XS"
  rather than a computed ratio, because there's no fixed charge to compare
  against a limiting reagent. But don't over-apply this: a monitored
  addition endpoint ("add dropwise until the colour disappears") doesn't
  make something XS if a specific quantity was actually measured out first
  (drawn into a syringe, taken up in a burette) — that's a titration, not
  an open-ended charge, and the measured amount is exactly the number that
  belongs in the table. XS is for when there's no such number, not for
  "the addition was monitored." See `references/extraction_schema.md` for
  a worked contrast between the two.
- For product/byproduct rows, don't default to "same mmol as the limiting
  reagent" — balance the reaction equation first. A product's theoretical
  mmol is the limiting reagent's mmol scaled by that product's stoichiometric
  coefficient, which is only 1 when the reaction happens to be 1:1 (see
  `references/extraction_schema.md` for a worked case where it isn't).
- If the procedure uses a runtime placeholder ("[solvent]", "your choice
  of...") where the actual chemical used depends on a choice the
  experimenter made and isn't recoverable from the text, don't guess — ask
  the user which one they used, or leave the field flagged for manual
  input. Guessing here is exactly the kind of fabrication this skill exists
  to avoid.
- Look up each chemical's formula weight (and density, where relevant) —
  PubChem is the most reliable source (search by name, get CID, read
  MolecularWeight). Use full unrounded precision here; `calc.py` handles
  display rounding.

### Stage 2: Calculate

Write the extracted chemicals to a JSON file matching the `calc.py` input
schema (see `references/extraction_schema.md` for the exact shape) and run:

```
python3 scripts/calc.py chemicals.json > calculated.json
```

This fills in `fw_display`, `dens_display`, `vol_display`, `mass_display`,
`mmol_display`, and `equiv_display` for every row, using unrounded values
internally and applying the display precision rules (FW: 2dp; Vol/Mass/mmol:
3 sig figs, 2 for "ca." estimates; Equiv: 1dp or "XS") automatically. It also
finds the limiting reagent (the minimum-mmol row among non-XS
reagent/catalyst/product/byproduct rows) and computes every other row's
equivalence against it. Read the `warnings` array in its output — anything
listed there (missing FW, uncomputable equivalence, etc.) needs to be
surfaced to the user, not silently dropped.

Do not attempt this arithmetic yourself, even for a "simple" case — the
whole point of routing it through a script is that sig-fig rounding and
picking the right limiting reagent are easy to get subtly wrong by hand, and
a wrong number in a safety document is worse than a script dependency.

### Stage 3: Hazard lookup and column mapping

For every chemical, start with **PubChem PUG View** (structured JSON, GHS
Classification pulled from supplier SDSs — get the CID from the name, then
fetch the GHS Classification section). This alone is enough for most rows;
don't automatically follow it with a Sigma-Aldrich and Carl Roth fetch for
every single chemical — each of those is a full SDS-page fetch, and paying
that cost for a commodity solvent whose PubChem data is already clear and
uncontroversial doesn't change what ends up in the table, it just burns
tokens. Spend the extra two-source cross-check where it actually earns its
keep:

- the reaction's **product(s) and byproduct(s)** (often newly-characterised
  or thinly-documented, so a second source matters more),
- any chemical whose H-codes land on the **Additional Control Measures
  trigger list** (stage 4) — the highest-stakes rows in the table,
- any chemical where **PubChem alone returns nothing or looks incomplete**.

For everything else, one solid source is a reasonable draft-quality bar —
flag it as single-sourced in a warning if you want the reviewer to know, but
don't spend a fetch confirming what isn't in question. If PubChem (and, for
the tiered cases above, Sigma/Roth) all come back empty for a chemical:
record `"sds_not_found": true` and add a warning `"[chemical] SDS not found
- manual verification required"`. Do not estimate hazards from a
structurally similar compound — an incorrect hazard classification is a
safety-relevant error, and the plan this skill implements deliberately chose
"flag it" over "guess conservatively" for this reason.

When you do cross-check multiple sources, merge H-codes by union (if Sigma
lists a code Roth doesn't, keep it — don't drop codes because only one
source has them). When you cite a code's source in a comment/note, use the
format `H314 (Sigma×1, Roth×1)` so a reviewer can see how many independent
sources agree.

Once you have the merged H-code set for a chemical, map it onto the RA
table's 12 hazard columns using `references/hazard_mapping.md` — read that
file for the exact ranges and the route-numbering convention (1=oral,
2=skin & eyes, 3=inhalation, "A"=assumed hazardous via all routes for new
compounds only). Getting this mapping right matters more than it might
seem: it's the part of the RA a demonstrator actually reads to judge whether
a student understood the hazards, so codes need to land in the correct
column, and anything not covered by columns 1-11 needs to go in the "Other"
column rather than being dropped.

### Stage 4: Additional Control Measures

`references/hazard_mapping.md` also lists the trigger H-codes (H300, H310,
H330, H220, H222, H250, H270, H271, H317). For every chemical whose merged
H-code set includes any of these, draft one line of control-measures text
in the format described there, and collect them into an `additional_controls`
list for the final JSON.

### Stage 5: Render

Assemble everything into the JSON shape `scripts/build_excel.py` expects
(see the docstring at the top of that script for the exact fields —
`experiment_title`, `source_file`, `chemicals` with both the calc.py display
fields and a `hazards` sub-object per the mapping stage, `additional_controls`,
`warnings`), then run:

```
python3 scripts/build_excel.py combined.json output.xlsx
```

This produces the styled workbook: a draft-disclaimer banner, the route/
checkbox legend, the 19-column header matching the live LabArchives form,
one row per chemical, and the Additional Control Measures block directly
below the main table on the same worksheet (not a separate sheet — this
matches how the real form is laid out, and keeps the reviewer from having
to hunt across sheets). Any `sds_not_found` chemical gets an inline note in
its row, and any unresolved `warnings` are listed at the bottom in red.

Hand the resulting file to the user along with a short summary of what
needs their attention — don't just say "done," specifically call out which
cells are blank/estimated/flagged and why, since that's the part of a draft
they actually need to act on.

## Reference files

- `references/hazard_mapping.md` — the authoritative H-code → RA-column
  table (12 columns), route-numbering convention, and the Additional
  Control Measures trigger list. Read this during stage 3.
- `references/extraction_schema.md` — the intermediate JSON schema plus
  three worked examples from real Imperial procedures (standard
  mass/volume/drops case, the XS/in-situ-gas case, and the hydrate-FW /
  ambiguous-placeholder case). Read this during stage 1.

## Scripts

- `scripts/calc.py` — stage 2 (mmol/mass/vol/equivalence + sig figs).
  Run standalone: `python3 scripts/calc.py input.json`. Reads from a file
  argument or stdin, writes JSON to stdout.
- `scripts/build_excel.py` — stage 5 (final .xlsx rendering). Requires
  `openpyxl` (`pip install openpyxl` if not already available).
