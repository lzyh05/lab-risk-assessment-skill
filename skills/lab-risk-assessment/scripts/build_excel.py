#!/usr/bin/env python3
"""
Renders the final RA table as an .xlsx, matching the visual style of the
live Imperial College Chemistry LabArchives RA form (dark header, light
yellow data cells) so the output feels like a natural draft of that form
rather than a generic table.

Usage:
    python build_excel.py input.json output.xlsx

Input JSON shape:
{
  "experiment_title": "Experiment 3A: Acetylation of ferrocene",
  "source_file": "Experiment 3A_script_2025(2).pdf",
  "chemicals": [
    {
      # ... all the display fields calc.py produces (fw_display, dens_display,
      # vol_display, mass_display, mmol_display, equiv_display, index, name) ...
      "hazards": {
        "not_hazardous": false,
        "exposure_limit": false,
        "fatal_highly_toxic": "1,3",
        "toxic_harmful": null,
        "carcinogen_mutagen": "A",
        "corrosive_irritant": null,
        "highly_flammable": true,
        "pyrophoric_reactive": false,
        "oxidising": false,
        "lachrymator_stench": false,
        "environmental": true,
        "other": null
      },
      "hazard_source_notes": {
        "highly_flammable": "H220-H228 (PubChem GHS)"
      },
      "sds_not_found": false
    }
  ],
  "additional_controls": [
    "Acetic anhydride: H330, fatal if inhaled. Handle in a fume hood and do not leave apparatus containing it open for prolonged periods."
  ],
  "warnings": [
    "[85% aq. H3PO4] SDS not found on PubChem/Sigma/Roth - manual verification required"
  ]
}

Any missing/null field is rendered as a blank cell — never invent a value to
fill a gap. Blank cells in a draft are the honest signal to the person
reviewing it that they need to check that value themselves.
"""
import json
import sys
from datetime import date

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.comments import Comment
from openpyxl.utils import get_column_letter

HEADER_FILL = PatternFill("solid", fgColor="5B7480")
DATA_FILL = PatternFill("solid", fgColor="FFFFCC")
BANNER_FILL = PatternFill("solid", fgColor="FDEBD0")
HEADER_FONT = Font(color="FFFFFF", bold=True, size=10)
BANNER_FONT = Font(bold=True, italic=True, size=10, color="7B241C")
THIN = Side(style="thin", color="B0B0B0")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
WRAP_CENTER = Alignment(wrap_text=True, vertical="center", horizontal="center")
WRAP_LEFT = Alignment(wrap_text=True, vertical="top", horizontal="left")

COLUMNS = [
    ("Chemical\n(numbered to correspond with Scheme)", "name_col", 26),
    ("FW", "fw_display", 9),
    ("Dens.", "dens_display", 10),
    ("Vol.", "vol_display", 12),
    ("Mass", "mass_display", 12),
    ("mmol", "mmol_display", 10),
    ("Equiv", "equiv_display", 8),
    ("Not hazardous\n(SDS(2))", "not_hazardous", 9),
    ("Is Exposure Limit ≤50ppm\n(SDS(8.1) or EH40)", "exposure_limit", 10),
    ("Fatal and Highly Toxic\n(H300-H301,H304,H310-H311,H330-H331)", "fatal_highly_toxic", 12),
    ("Toxic / Harmful\n(H302-H303,H305-H309,H312-H313,H318,H332-H334,H370-H373)", "toxic_harmful", 12),
    ("Carcinogen/Teratogen/Mutagen\n(H340-H362)", "carcinogen_mutagen", 12),
    ("Corrosive/Irritant/Sensitiser\n(H314-H317,H319-H320,H335,H290)", "corrosive_irritant", 12),
    ("Highly Flammable\n(H220-H226,H228)", "highly_flammable", 10),
    ("Pyrophoric or Water/Air-reactive\n(H250-H261,EUH014)", "pyrophoric_reactive", 10),
    ("Oxidising\n(H270-H272)", "oxidising", 9),
    ("Lachrymator/Stench\n(SDS(2.3,9.1))", "lachrymator_stench", 10),
    ("Environmental Hazard\n(H400-H433)", "environmental", 10),
    ("Other (e.g. explosive)", "other", 22),
]

CHECKBOX_FIELDS = {
    "not_hazardous", "exposure_limit", "highly_flammable",
    "pyrophoric_reactive", "oxidising", "lachrymator_stench", "environmental",
}


def cell_value(chem, field):
    if field == "name_col":
        return f"({chem['index']}) {chem['name']}"
    if field in CHECKBOX_FIELDS:
        return "✓" if chem.get("hazards", {}).get(field) else None
    if field in ("fw_display", "dens_display", "vol_display", "mass_display", "mmol_display", "equiv_display"):
        return chem.get(field)
    # remaining hazard text fields: fatal_highly_toxic, toxic_harmful, carcinogen_mutagen,
    # corrosive_irritant, other
    return chem.get("hazards", {}).get(field)


def build(data, out_path):
    wb = Workbook()
    ws = wb.active
    ws.title = "RA Draft"

    ncols = len(COLUMNS)

    # Row 1: draft disclaimer banner
    title = data.get("experiment_title", "Reaction Risk Assessment")
    source = data.get("source_file", "")
    banner = (
        f"DRAFT (AI-generated) — {title}. Source: {source}. "
        f"Generated {date.today().isoformat()}. Every value must be checked and "
        f"re-confirmed by the experimenter before submission — do not submit as-is."
    )
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=ncols)
    c = ws.cell(row=1, column=1, value=banner)
    c.fill = BANNER_FILL
    c.font = BANNER_FONT
    c.alignment = WRAP_LEFT
    ws.row_dimensions[1].height = 30

    # Row 2: legend, matching the live form's explanatory box
    legend = (
        "Route numbers (columns 10-13): 1 = oral, 2 = skin & eyes, 3 = inhalation. "
        "Use comma-separated routes, e.g. \"1,3\" — never a bare \"123\". "
        "Type \"A\" where the hazard is assumed via all routes (new/uncharacterised compounds only). "
        "Indicate physical hazards with a ✓ in the relevant checkbox columns."
    )
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=ncols)
    c = ws.cell(row=2, column=1, value=legend)
    c.fill = HEADER_FILL
    c.font = Font(color="FFFFFF", italic=True, size=9)
    c.alignment = WRAP_LEFT
    ws.row_dimensions[2].height = 40

    # Row 3: header
    header_row = 3
    for col_idx, (label, _field, width) in enumerate(COLUMNS, start=1):
        cell = ws.cell(row=header_row, column=col_idx, value=label)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = WRAP_CENTER
        cell.border = BORDER
        ws.column_dimensions[get_column_letter(col_idx)].width = width
    ws.row_dimensions[header_row].height = 60

    # Data rows
    row = header_row + 1
    for chem in data["chemicals"]:
        for col_idx, (_label, field, _width) in enumerate(COLUMNS, start=1):
            value = cell_value(chem, field)
            cell = ws.cell(row=row, column=col_idx, value=value)
            cell.fill = DATA_FILL
            cell.border = BORDER
            cell.alignment = WRAP_LEFT if field in ("name_col", "other") else WRAP_CENTER
            note = chem.get("hazard_source_notes", {}).get(field)
            if note:
                cell.comment = Comment(note, "lab-risk-assessment skill")
        if chem.get("sds_not_found"):
            note_cell = ws.cell(row=row, column=len(COLUMNS))
            existing = note_cell.value or ""
            note_cell.value = (existing + " " if existing else "") + "SDS not found – manual verification required"
        row += 1

    # Additional Control Measures block, directly below the main table on the
    # same sheet (per plan: not a separate sheet).
    row += 1
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=ncols)
    c = ws.cell(row=row, column=1,
                value="Additional Control Measures — required for any chemical with H300, H310, H330, H220, H222, H250, H270, H271, and/or H317:")
    c.fill = HEADER_FILL
    c.font = HEADER_FONT
    c.alignment = WRAP_LEFT
    row += 1

    controls = data.get("additional_controls", [])
    controls_text = "\n\n".join(controls) if controls else "(No chemicals in this procedure triggered the high-hazard control-measures list.)"
    ws.merge_cells(start_row=row, start_column=1, end_row=row + max(1, len(controls)), end_column=ncols)
    c = ws.cell(row=row, column=1, value=controls_text)
    c.fill = DATA_FILL
    c.alignment = WRAP_LEFT
    ws.row_dimensions[row].height = max(30, 20 * max(1, len(controls)))
    row += max(1, len(controls)) + 2

    # Warnings block — anything calc.py or the SDS-lookup step flagged.
    warnings = data.get("warnings", [])
    if warnings:
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=ncols)
        c = ws.cell(row=row, column=1, value="Warnings — needs manual attention:")
        c.font = Font(bold=True, color="C0392B")
        row += 1
        for w in warnings:
            ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=ncols)
            c = ws.cell(row=row, column=1, value=f"• {w}")
            c.font = Font(italic=True, color="C0392B", size=9)
            c.alignment = WRAP_LEFT
            row += 1

    ws.freeze_panes = ws.cell(row=header_row + 1, column=2)
    wb.save(out_path)


def main():
    if len(sys.argv) != 3:
        print("Usage: python build_excel.py input.json output.xlsx", file=sys.stderr)
        sys.exit(1)
    with open(sys.argv[1]) as f:
        data = json.load(f)
    build(data, sys.argv[2])
    print(f"Wrote {sys.argv[2]}")


if __name__ == "__main__":
    main()
