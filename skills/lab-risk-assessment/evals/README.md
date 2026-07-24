# Evals

`evals.json` defines 3 test cases against real Imperial College Chemistry
synthesis-lab procedures (ferrocene acetylation, an interhalogen synthesis,
and a ferrocene synthesis with a hydrate reagent + solvent placeholder).
Each case's `files` field points at `files/<name>.pdf`.

**Those source PDFs are not included in this repository.** They're a
university department's copyrighted teaching materials, not something this
project has the right to redistribute publicly. `evals.json`, the
assertions, and the write-up in this repo's README describe what each test
checks and what the skill actually produced when run against them — that's
reproducible even without redistributing the originals. If you have your
own access to comparable procedures (your own department's scripts, or a
textbook synthesis you write up yourself in the same narrative style), drop
them in `files/` under the matching name and the eval prompts will work
as-is.

See `future-unseen/README.md` for the same arrangement applied to a fourth,
held-out generalization test.
