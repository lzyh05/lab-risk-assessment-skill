# Held-out "unseen script" test case

`exp3S.pdf` — Experiment 3S, DIBAL-H reduction of cinnamaldehyde.

> **Note:** `exp3S.pdf` and `ground_truth_3S.md` are intentionally excluded
> from version control (see `.gitignore`) — they're derived from a
> university department's copyrighted teaching materials. This README
> documents the methodology and findings; to reproduce the test you'll need
> your own copy of a similarly-scoped, previously-unseen procedure plus a
> reference completed RA to grade against.

Purpose: none of the skill's worked examples (references/extraction_schema.md)
or the eval set (evals/evals.json) cover this experiment or reagent class.
It's a generalization check — does the skill's guidance hold up on a script
it has no matching precedent for, rather than one whose exact numbers were
used to write the reference material.

Notable things in this script that don't map cleanly onto the existing
worked examples:
- 1M DIBAL-H (5 mL) is drawn into a syringe, added dropwise "until the
  yellow coloration no longer appears" (an endpoint-driven addition, like
  the XS gas case), but the *unused remainder* of that same 5 mL charge is
  explicitly quenched separately with MeOH — so this isn't a clean XS case
  either (a real volume was measured/drawn) nor a clean fixed-charge case
  (not all of it reacts). Worth seeing how the skill's extraction handles
  this rather than assuming it falls into an existing bucket.
- Cinnamaldehyde is given directly in mmol (3 mmol) with no mass/volume in
  the text — standard `mmol` quantity_type, should be routine.
- Workup: DCM (dilution + extraction), water, 1M H2SO4, brine, MgSO4 — mix of
  workup roles similar to prior examples.

**Still needed before this can be used as a real eval**: a reference/ground-truth
filled RA (screenshot or completed form) for this experiment, the same way
the 3A and 4A screenshots gave ground truth for those evals. Waiting on the
user to provide that when this becomes an active test case.
