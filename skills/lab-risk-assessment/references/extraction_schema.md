# Extraction schema and worked examples

This defines the intermediate JSON that sits between "reading the narrative
procedure" and "running scripts/calc.py". Building this JSON is an LLM
judgment task (deciding what counts as a chemical, what role it plays, which
quantity-expression pattern applies); everything downstream of it is
mechanical and handled by the script. Get this JSON right and the rest
follows automatically.

## Schema

```json
{
  "chemicals": [
    {
      "index": 1,
      "name": "Ferrocene",
      "role": "reagent",
      "quantity_type": "mmol",
      "raw_text": "ferrocene (0.538 mmol)",
      "value": 0.538,
      "value_high": null,
      "concentration_M": null,
      "fw": 186.03,
      "density_g_per_mL": null,
      "is_estimated": false,
      "is_xs": false,
      "hydrate_note": null
    }
  ]
}
```

Field notes:

- **role**: one of `reagent`, `catalyst`, `product`, `byproduct`, `workup`.
  Per plan section 3.2, the ONLY thing that determines whether a chemical
  gets an equivalence value is whether it's a workup chemical (**any**
  solvent use — extraction, washing, drying, recrystallisation, **or the
  reaction solvent itself**) or not. Catalysts and acid/base additives are
  NOT workup chemicals — they get full mmol/equiv treatment just like
  reagents, even though it's tempting to treat a "3 drops of acid" as
  incidental. See the 3A worked example below; this is the single most
  common mistake to avoid in one direction.
  The mistake in the *other* direction — easy to make once you've
  internalised the one above — is calling the **reaction solvent** a
  `reagent` just because it's charged in early and "sounds involved." The
  real test isn't when a substance is added or how central it feels to the
  procedure, it's: **does this substance appear as a reactant in the
  reaction's balanced equation** (i.e. does a bond in it break or form as
  part of the transformation)? Acetic anhydride in the 3A example passes
  that test — it's acylating ferrocene, atoms from it end up in the
  product. Dichloromethane used to dissolve a substrate before adding a
  separate reducing/oxidising/acylating reagent does not pass that test —
  it's just the medium everything sits in, chemically identical in
  function to the DCM used later to extract the product, even though one
  batch goes in before the reaction and the other goes in after. Both are
  `workup`, both get a blank Equiv, regardless of timing. A `reagent` row
  with an equivalence in the tens or hundreds (because it's actually acting
  as a bulk solvent, not a stoichiometric partner) is a strong sign this
  test was skipped — that number should read as implausible on sight, not
  get filled in and left there.
- **quantity_type**: one of `mass`, `volume`, `mmol`, `conc_volume`, `drops`,
  `gas_mmol`. Picking the right one determines which arithmetic path
  scripts/calc.py takes — see the table in the main SKILL.md.
- **value** / **value_high**: `value_high` is only set when the procedure
  gives a range (e.g. "80-100 mmol"); leave it null otherwise.
- **product identity**: most products are named in the procedure/reaction
  scheme, so their FW is a normal lookup. Occasionally a procedure
  deliberately withholds the product's identity ("Product N", "Compound X")
  because identifying it from spectra is part of the exercise. In that
  case, don't reason out what it "must be" from the chemistry and assign
  that guessed structure a specific FW/mass — the guess might be wrong
  (side reactions, over-reduction, etc. all happen in practice), and a
  precise-looking computed mass overstates certainty about something the
  course is deliberately leaving open. Leave FW and Mass blank, still
  report mmol on the normal stoichiometric basis (that part is safe — it
  doesn't depend on knowing the structure), and note in a warning that the
  product's identity is intentionally unconfirmed pending analysis.
- **fw**: look this up (PubChem or similar), not from the procedure text
  itself. Use full, unrounded precision if available — calc.py rounds for
  display but needs precision for the math. If a chemical is a hydrate, this
  MUST be the hydrate's FW, not the anhydrous form's — see the 2S example.
- **is_estimated**: set to `true` for `drops` and `gas_mmol` types (calc.py
  also sets this automatically), or for anything the procedure itself flags
  as approximate ("ca.", "approximately"). Downstream this both adds a "ca."
  prefix and relaxes mass/volume to 2 significant figures instead of 3.
- **is_xs**: true when the *total quantity used is genuinely open-ended and
  unbounded at the point of charging* — generated continuously/in-situ from
  an unmeasured source, or added from bulk "until reaction complete" with
  no defined stopping charge, such that there is no real number to put in
  the mmol column other than a rough estimate. See the 4A worked example
  (chlorine gas: the procedure literally says you may need to generate
  *more* of it, with no upper bound).

  This is easy to over-apply to any procedure that says "add dropwise
  until X happens" — but a monitored endpoint by itself does NOT make
  something XS. The real test is whether a **specific, known quantity was
  measured out** as the charge (drawn into a syringe, taken up in a
  burette, weighed into a vial), even if the endpoint-monitoring means not
  all of that measured charge necessarily reacts. If a real number was
  measured, that number is exactly what belongs in the mmol/Vol columns and
  the equivalence is a normal computed ratio — not "XS". This is
  structurally a titration: a pyrophoric hydride-reagent solution measured
  into a syringe and added dropwise until a colour change signals the
  reaction is done still has a real, reportable charge (e.g. 5 mL of a
  1 M solution against a 3 mmol limiting reagent gives 5 mmol / 1.67 equiv)
  precisely because a specific volume was actually measured out —
  monitoring the reaction to know when to stop adding doesn't erase that
  number, and marking it "XS" would delete real information a reviewer
  needs (how much of a hazardous reagent was actually drawn and handled).

  When genuinely unsure, default to `false` (treat it as a normal
  computable value) and add a note for human review rather than guessing
  XS — plan section 3.3 prefers a possibly-wrong number that a human will
  double-check over silently marking things XS, which discards information
  rather than merely risking an error.

## Product mmol: balance the equation, don't just copy the limiting reagent's mmol

For a `product` (or `byproduct`) row, `value` should be the *theoretical*
mmol at 100% conversion — but that is only equal to the limiting reagent's
mmol when the reaction's stoichiometric coefficients happen to be 1:1.
Plan section 3.1 already says equivalence for products is "usually 1.0 or an
integer multiple" — the "integer multiple" part matters and is easy to miss
if you're pattern-matching against a 1:1 example. Before filling in a
product's `value`, actually look at the balanced equation implied by the
procedure, not just at whichever reagent has the smallest stated mmol.

Concrete case that's easy to get wrong: an interhalogen synthesis where
iodine and chlorine combine as `I2 + Cl2 -> 2 ICl`. Iodine is charged at
15 mmol and is the limiting reagent (equiv 1.0) — but each mole of I2
produces *two* moles of ICl, so the product row should be 30 mmol (equiv
2.0 relative to iodine), not 15 mmol/1.0. Copying the limiting reagent's
mmol straight across would understate the product's mass by half — a real
error in a document whose whole purpose is quantifying what you're
handling, not just a rounding nuance.

When a reaction's coefficients aren't obvious from the prose alone, work
out the balanced equation from the chemistry itself (using the reagent
identities and the named product) before deciding on a product's mmol —
don't default to "same as the limiting reagent" as a shortcut.

## Worked example 1 — mass / volume / mmol / drops (a Friedel-Crafts-style acetylation)

Setup: an organometallic substrate given directly in mmol is combined with
a liquid acylating reagent measured by volume, catalysed by a few drops of
concentrated acid. Work-up quenches with an aqueous base, then extracts
with a halogenated solvent used both for the extraction itself and a
follow-up glassware rinse.

Extraction:

| name | role | quantity_type | value | fw | density | notes |
|---|---|---|---|---|---|---|
| Ferrocene | reagent | mmol | 0.538 | 186.03 | - | given directly |
| Acetic anhydride | reagent | volume | 0.5 mL | 102.09 | 1.08 g/mL | volume+density path |
| 85% aq. H3PO4 | catalyst | drops | 3 | 98.0 | 1.69 g/mL | catalyst, NOT exempt from equiv calc |
| Acetic acid | byproduct | mmol | 0.538 | 60.1 | 1.05 g/mL | 1:1 byproduct of acetylation, same basis as ferrocene |
| Acetylferrocene | product | mmol | 0.538 | 228.07 | - | 1:1 product, theoretical yield = limiting reagent mmol |
| 3M aq. NaOH | workup | conc_volume | 4 mL, 3 M | 40.00 | 1.11 g/mL | quench, not stoichiometric -> equiv blank |
| Dichloromethane | workup | volume | 10 mL (5+5 combined) | 84.93 | 1.33 g/mL | extraction solvent -> equiv blank |

Running this through calc.py reproduces the real historical RA numbers
exactly: ferrocene 0.100 g / 0.538 mmol / 1.0 equiv; acetic anhydride 0.540 g
/ 5.29 mmol / 9.8 equiv; acetic acid 0.0323 g / 0.538 mmol / 1.0 equiv;
acetylferrocene 0.123 g / 0.538 mmol / 1.0 equiv; NaOH 12.0 mmol / equiv
blank.

**Known trap in the historical form**: the same form has "85% aq. H3PO4 (3
drops)" filed as "ca. 3 mL" — that's a filing error by whoever filled the
form in by hand (3 drops x 0.5 mL/drop = 1.5 mL, not 3 mL). Compute 1.5 mL;
do not reproduce the 3 mL figure even though it appears in a real historical
example you might see referenced.

## Worked example 2 — "XS" / in-situ-generated gas (an interhalogen synthesis)

Setup: chlorine gas is generated continuously in situ from aqueous sodium
hypochlorite and hydrochloric acid, and streamed over solid iodine
(precisely weighed, 15 mmol) until all of it has reacted. The procedure
gives only a target range for the gas generated (80-100 mmol) and notes
more may need to be generated if the reaction hasn't gone to completion.

This is the canonical XS case: chlorine gas isn't weighed out or measured by
volume at all — it's produced continuously from two other reagents until a
qualitative endpoint (iodine fully consumed) is reached.

Extraction:

| name | role | quantity_type | value | is_xs | notes |
|---|---|---|---|---|---|
| Sodium hypochlorite 2M aq. | reagent | - | (volume not stated in text; flag for user) | true | generates Cl2 in situ, open-ended -> XS |
| Hydrochloric acid 6M | reagent | - | (volume not stated) | true | same reasoning |
| Chlorine gas | reagent | gas_mmol | value=80, value_high=100 | true | equiv = "XS" even though a representative mmol IS calculable |
| Iodine | reagent | mmol | 15 | false | this is the limiting reagent — precisely weighed, reaction run until fully consumed |
| Iodine monochloride | product | mmol | 15 | false | 1:1 product basis on iodine |

For chlorine gas: mmol column gets a representative value (calc.py uses the
midpoint of the range, 90 mmol, formatted as "ca. 90.0"), and Vol. is
back-calculated via the ideal gas law (25 degC, 1 atm): here that comes out
to roughly 2.0-2.4 L across the 80-100 mmol range. Equiv is "XS", not a
computed ratio, because the whole point of this reagent is that it's
supplied in whatever excess is needed to fully consume the iodine — a
computed equivalence number would be meaningless (arguably infinite, since
exact mmol used isn't controlled).

Note NaOCl and HCl volumes aren't given in this particular procedure extract
— when source values are genuinely absent, leave the row in the output with
value/fw/etc. as null and add a warning rather than inventing plausible
numbers.

## Worked example 3 — hydrate FW and ambiguous placeholder (a ferrocene synthesis via FeCl2)

Setup: the procedure body just says to add "finely ground iron chloride
(8 mmol)", but the chemicals/hazards table at the top of the same script
specifies the tetrahydrate form, not the anhydrous salt.

Extraction:

| name | role | quantity_type | value | fw | notes |
|---|---|---|---|---|---|
| Iron(II) chloride tetrahydrate | reagent | mmol | 8 | 198.81 | MUST use tetrahydrate FW, not anhydrous FeCl2 (126.75) |

Always cross-check the chemicals table at the top of the script (which often
states hydrate/anhydrous form explicitly even when the procedure body just
says "iron chloride") against the procedure body before picking an FW.

This same script also uses a literal `[solvent]` placeholder in several
steps — the student picks between two or three named options (e.g. a
"greener" ether-type solvent vs. a traditional one) depending on which
version of the experiment they're doing, and the actual choice isn't
determinable from the text alone. When you hit a
placeholder like this that depends on a choice the experimenter makes at run
time, do not guess a solvent. Ask the user which one they used (or leave the
row with `name: "[solvent — ask user which one was used]"` and a warning) —
this is exactly the kind of "don't fabricate uncertain data" situation plan
section 1 calls out.
