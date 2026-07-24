# H-code -> RA table column mapping

This is the exact 12-column hazard classification scheme used on the Imperial
College Chemistry RA (Reaction Risk Assessment) form, transcribed from the
live LabArchives table headers. It is the authoritative lookup for deciding
which column a given GHS H-code (or EU H-code / EUH-code) belongs in. Do not
re-derive this mapping from general GHS knowledge — use this table, because
it matches the specific form the output has to conform to.

| # | Column header | Cell content | H-codes / other triggers covered |
|---|---|---|---|
| 1 | Not hazardous | checkbox (v) | SDS(2) — chemical has no GHS hazard classification |
| 2 | Is Exposure Limit <=50ppm | checkbox (v) | SDS(8.1) or a workplace exposure limit (WEL) in EH40 that is <=50ppm |
| 3 | Fatal and Highly Toxic | route number(s): 1/2/3/A | H300, H301, H304, H310, H311, H330, H331 |
| 4 | Toxic / Harmful | route number(s): 1/2/3/A | H302, H303, H305, H306, H307, H308, H309, H312, H313, H318, H332, H333, H334, H370, H371, H372, H373 |
| 5 | Carcinogen / Teratogen / Mutagen | route number(s): 1/2/3/A | H340 through H362 (H340, H341, H350, H351, H360, H361, H362) |
| 6 | Corrosive / Irritant / Sensitiser | route number(s): 1/2/3/A | H314, H315, H316, H317, H319, H320, H335, H290 |
| 7 | Highly Flammable / Flammable | checkbox (v) | H220, H221, H222, H223, H224, H225, H226, H228 |
| 8 | Pyrophoric or Water/Air-reactive | checkbox (v) | H250, H251, H252, H260, H261, EUH014 |
| 9 | Oxidising | checkbox (v) | H270, H271, H272 |
| 10 | Lachrymator / Stench | checkbox (v) | SDS(2.3, 9.1) — CLEAPSS-style lachrymator/stench classification, not a GHS H-code |
| 11 | Environmental Hazard | checkbox (v) | H400 through H433 (aquatic toxicity / environmental hazard series) |
| 12 | Other (e.g. explosive) | free text: `Hxxx: <short official phrase>` | Anything not covered by columns 1-11 (e.g. H200-series explosives, H336 drowsiness, H351 suspected carcinogen if not already placed in column 5, physical hazards to metals like H290 if not already used in column 6) |

## How to use this table

1. For each chemical, take the merged H-code set from the SDS lookup step.
2. Walk columns 3-11 in order. For every H-code that falls in a column's
   range, mark that column:
   - Columns 3-6: write the exposure-route number(s) — see "Route numbers"
     below. If the same chemical has codes that map to the same column via
     different routes, combine into one comma-separated cell, e.g. "1,3".
   - Columns 7-11: a single checkmark is enough; the specific H-code doesn't
     need to be written in the cell (the column header already documents the
     code range).
3. Any H-code that isn't covered by columns 1-11 goes in column 12 (Other) as
   `Hxxx: <short description>`. Never write a code in Other if it already
   belongs in one of columns 3-11 — that would be a duplicate.
4. Column 1 and column 2 are independent of the H-code walk — they come from
   whether the SDS/PubChem source classifies the substance as posing no GHS
   hazard, or as having a workplace exposure limit under EH40.

## Route numbers (columns 3-6 only)

- **1** = oral
- **2** = skin & eyes
- **3** = inhalation
- **A** = "assumed hazardous via all routes". Its primary use is a
  newly-synthesised compound (typically the reaction product or an
  intermediate) that has no real exposure data of its own. It's also
  reasonable for a chemical that is genuinely a mixture with no single
  well-defined SDS (e.g. "60-80 petroleum ether" — a hydrocarbon
  boiling-range mixture, not one compound with one route profile) where
  route-specific data isn't just hard to find, it isn't meaningfully
  determinable at all. What "A" is NOT for: a well-characterised single
  commercial reagent just because its SDS is incomplete or a fetch failed —
  in that case, look harder or flag it in warnings instead of guessing. Two
  independent real historical forms for well-known solvents (DCM, diethyl
  ether) show "A" used more loosely than this — treat those as the same
  kind of human shortcut plan section 9 already warns not to imitate, not
  as evidence the rule is looser than stated.
- When a procedure's own hazard table gives an unqualified instruction like
  "Assume toxic" for a new/uncharacterised compound with no further
  severity detail, place the "A" in **Fatal and Highly Toxic** (column 3)
  rather than the milder Toxic/Harmful (column 4) — in a safety document,
  an unqualified "assume toxic" for something nobody has characterised yet
  should read as the more conservative assumption, not the less severe
  one. If the procedure gives more specific language (e.g. "harmful" vs
  "fatal"), follow that instead.
- Multiple routes: comma-separated with no spaces removed weirdly, e.g. "1,3"
  or "1,2,3". Never concatenate them into a bare number like "123" — that is
  a documented transcription error in older RA forms and is ambiguous
  (is it route 1-2-3, or a made-up route "123"?).

## Additional Control Measures trigger list

If a chemical's merged H-code set includes ANY of:

```
H300, H310, H330, H220, H222, H250, H270, H271, H317
```

generate one line of additional-controls text for it. Put these lines in a
block directly below the main table, on the same worksheet (matching the
live form's "3.2 If you are using any high hazard class compounds..." box) —
do not create a separate sheet for this.

Format:
```
<Chemical name>: <H-code(s) that triggered this>, <short plain-English hazard meaning>. <one concrete control measure, e.g. "Handle in a fume hood and avoid leaving open vessels for extended periods.">
```

Example (matching the tone/structure seen on a real completed form — this
exact wording is illustrative, not to be copied verbatim for other
chemicals):
```
Acetic anhydride: H330, fatal if inhaled. Handle in a fume hood at all
times and avoid leaving apparatus containing it open for extended periods.
```
