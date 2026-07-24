# lab-risk-assessment

A [Claude Code / Claude Skill](https://www.anthropic.com/news/skills) that turns a narrative university synthesis-lab procedure (a PDF like "add ferrocene to acetic anhydride, heat, work up, purify...") into a draft **Reaction Risk Assessment (RA)** spreadsheet — the kind of hazard-classification table synthetic chemistry departments require students to complete and get approved before they're allowed to start an experiment.

It reads the procedure, extracts every chemical and its quantity, computes mmol/equivalence with a deterministic script (not LLM arithmetic), looks up GHS hazard data, maps it onto an institution-style 19-column hazard table, and flags anything it can't determine rather than guessing. The output is explicitly a **draft** — it's designed to save a student most of the busywork of a risk assessment while leaving the actual safety judgment to a human who checks it before submission.

## Why this exists

Filling in a risk assessment by hand means: reading a page of prose, picking out every reagent and its quantity, converting drops/concentrations/gas volumes into consistent units, computing moles and equivalence relative to a limiting reagent, looking up GHS hazard classifications for a dozen chemicals across multiple SDS sources, and mapping all of that onto a specific institutional form format with its own column conventions and shorthand (route-of-exposure codes, checkbox columns, an "Additional Control Measures" section for high-risk reagents). It's necessary, but it's also the kind of structured-extraction-plus-lookup-plus-formatting task an LLM-driven pipeline is well suited to accelerate — as long as it's honest about what it doesn't know.

## What makes this different from "just ask an LLM to fill in a spreadsheet"

A general-purpose run of the same task (no skill, just a capable model with web search) produces a *plausible-looking* risk assessment — but plausible isn't the bar for a safety document. In head-to-head testing against real historical filled forms (see [Evaluation](#evaluation) below), the unguided baseline:

- invented its own table layout instead of the institution's actual 19-column format
- fabricated specific-looking volumes for reagents the source procedure never quantifies
- used its own ad hoc notation for "this reagent is generated in excess/in-situ" instead of the institution's actual convention
- left arithmetic unrounded (raw floats like `115.852137026343 mmol`) instead of the sig-fig conventions a real form expects

None of these are things "write better instructions" alone fixes reliably — they're exactly the kind of tacit, institution-specific knowledge a skill is meant to encode once and reuse every time.

## How it works

```
narrative PDF
     │
     ▼
┌─────────────────────┐  LLM judgment: what's a chemical, what role does
│ 1. Extract           │  it play (reagent/catalyst/product/byproduct/
│                       │  workup), which quantity pattern does the text use
└─────────┬─────────────┘
          ▼
┌─────────────────────┐  Deterministic script: mmol, mass, volume, sig
│ 2. Calculate          │  figs, limiting-reagent selection, equivalence —
│    (scripts/calc.py) │  never done by the LLM by hand
└─────────┬─────────────┘
          ▼
┌─────────────────────┐  LLM + reference lookup: GHS H-codes from PubChem
│ 3. Hazard lookup      │  (tiered cross-checking against Sigma-Aldrich /
│    + column mapping  │  Carl Roth for high-stakes rows only)
└─────────┬─────────────┘
          ▼
┌─────────────────────┐  Rule-based: which H-codes trigger a mandatory
│ 4. Additional         │  "handle in fume hood" style control-measures
│    Control Measures  │  note (H300, H310, H330, H220, H222, H250, H270,
└─────────┬─────────────┘  H271, H317)
          ▼
┌─────────────────────┐  Deterministic script: styled .xlsx matching the
│ 5. Render             │  institutional form layout, with a draft
│    (scripts/          │  disclaimer banner and a warnings block for
│    build_excel.py)   │  anything uncertain
└─────────┬─────────────┘
          ▼
   draft .xlsx + list of what needs human review
```

Stages 1 and 3 need judgment (reading prose, making chemistry/safety calls); stages 2 and 5 are mechanical and deliberately routed through Python rather than left to LLM arithmetic — sig-fig rounding and picking the correct limiting reagent are exactly the kind of thing that's easy to get subtly wrong by hand, and a wrong number in a safety document is worse than a script dependency.

## Design principles

- **Never fabricate.** If a quantity, density, or hazard classification isn't recoverable from the source text or a real lookup, the cell stays blank and a warning explains why — not a plausible-sounding guess.
- **Institution-specific conventions are first-class.** The 12-hazard-category-to-H-code mapping, the 1/2/3/A route-of-exposure shorthand, the "XS" convention for excess/in-situ reagents, and the sig-fig display rules are all encoded explicitly rather than left to the model's general knowledge of chemistry documentation.
- **A draft, not a submission.** Every output carries a visible disclaimer and a "warnings" section listing exactly what still needs a human to check.

## Repository layout

```
skills/lab-risk-assessment/
├── SKILL.md                          — the skill definition (read this first)
├── references/
│   ├── hazard_mapping.md             — H-code → RA-column mapping, route
│   │                                    conventions, Additional Controls
│   │                                    trigger list
│   └── extraction_schema.md          — intermediate JSON schema + worked
│                                        examples (paraphrased, see note below)
├── scripts/
│   ├── calc.py                       — deterministic mmol/mass/vol/equiv +
│   │                                    significant-figure formatting
│   └── build_excel.py                — renders the final styled .xlsx
└── evals/
    ├── evals.json                    — test cases + assertions
    ├── README.md                     — why the source PDFs aren't included
    └── future-unseen/                — a held-out generalization test
        └── README.md

risk_assessment_skill_plan.md         — the original design spec this skill
                                         implements
```

**A note on source materials**: this skill was built and tested against real Imperial College Chemistry synthesis-lab procedures and real filled-in risk assessment forms. Those procedures are the department's copyrighted teaching materials, so the actual PDFs — and a couple of files that closely transcribe a real completed form's contents — are intentionally excluded from this repository (see `.gitignore`). What's included is the skill itself, the general-purpose reference material (rewritten to describe *patterns*, e.g. "a liquid reagent given by volume and density" rather than quoting procedure text verbatim), and a full write-up of what was tested and found. If you want to run the evals yourself, supply your own comparable procedures — see `skills/lab-risk-assessment/evals/README.md`.

## Usage

This is built as a [Claude Skill](https://www.anthropic.com/news/skills) — drop the `skills/lab-risk-assessment/` directory into your skills folder (e.g. `~/.claude/skills/` for Claude Code, or upload it as a custom skill on claude.ai) and it activates automatically when you hand Claude a lab procedure and ask for a risk assessment. `scripts/build_excel.py` requires `openpyxl`:

```bash
pip install openpyxl
```

Everything else (`calc.py`) is standard-library Python.

## Evaluation

This skill was developed with a test-and-iterate process: run it against real procedures, compare the output to real completed forms where available, and fix whatever the comparison exposed. Three rounds of testing found and fixed genuine bugs, not just stylistic issues:

| Found via | Bug | Fix |
|---|---|---|
| Comparing against a real filled form | A product's mmol was copied straight from the limiting reagent instead of accounting for reaction stoichiometry (e.g. a 1:2 reaction understated the product by half) | Added explicit "balance the equation first" guidance with a worked example |
| Same comparison | A solution reagent's mass calculation required a formula weight that doesn't meaningfully exist for "a solution" | `calc.py` now prefers density × volume for mass when a formula weight isn't applicable |
| Unseen-script generalization test | A reaction solvent (added before the reaction, not itself a reactant) was misclassified as a stoichiometric reagent, producing a nonsensical ~50x equivalence value | Sharpened the reagent-vs-solvent test to "does a bond in it break/form," not "when is it added" |
| Same test | A reagent measured into a syringe as a precise, known charge was marked as an open-ended "excess" quantity just because its addition was monitored to a visual endpoint | Clarified that a monitored endpoint alone doesn't imply an unmeasured/open-ended quantity — the test is whether a specific amount was actually measured out |

Head-to-head against an unguided baseline (same model, no skill, three real procedures, assertions graded against real completed forms where available): **96% average assertion pass rate with the skill vs. 78% without**, at roughly 19% lower token cost after a lookup-tiering pass (don't cross-check every commodity chemical against three SDS sources — reserve that effort for products, high-hazard triggers, and genuinely thin data).

## Limitations

- Coverage of edge cases is bounded by what's been tested — new reagent classes or procedure styles may expose gaps the way the DIBAL-H generalization test did.
- Hazard lookups depend on live web access to PubChem/supplier SDS pages; if those are unreachable, the skill flags chemicals as unverified rather than guessing.
- This produces a **draft**. It is not a substitute for the judgment of the person who will actually run the experiment, and no output from this skill should be submitted for approval without being checked by a human first.

## License

MIT — see [LICENSE](LICENSE).
