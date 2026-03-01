from pathlib import Path
from openpyxl import Workbook, load_workbook
from openpyxl.utils import get_column_letter

TEMPLATE_COLUMNS = [
    "court","type","esas_no","opposite_person",
    "case_value","decide_value",
    "interest_type",
    "interest_started_date","previous_month_cumul_interest",
    "expense","case_attorney_fee","enforcement_attorney_fee",
    "case_date","result_date","status","high_court","kind","claim_type",
    "case_type","personel_alacak_flag",
    "severance_main_capital","severance_days","deposit_interest","severance_interest_amount",
    "moral_main_capital","legal_interest","moral_days","moral_interest_amount",
]

def create_template_xlsx(path: str | Path) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "Template"
    ws.append(TEMPLATE_COLUMNS)
    # simple column sizing
    for i, name in enumerate(TEMPLATE_COLUMNS, start=1):
        ws.column_dimensions[get_column_letter(i)].width = max(14, min(28, len(name) + 2))
    wb.save(str(path))

def read_import_xlsx(path: str | Path) -> list[dict]:
    wb = load_workbook(filename=str(path), data_only=True)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        return []
    headers = [str(h).strip() if h is not None else "" for h in rows[0]]
    out: list[dict] = []
    for r in rows[1:]:
        if r is None:
            continue
        d = {}
        empty = True
        for i, h in enumerate(headers):
            if not h:
                continue
            v = r[i] if i < len(r) else None
            if v is not None and str(v).strip() != "":
                empty = False
            d[h] = v
        if not empty:
            out.append(d)
    return out

def write_export_xlsx(path: str | Path, rows: list[dict]) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "MasterData"
    if not rows:
        ws.append(["empty"])
        wb.save(str(path))
        return
    headers = list(rows[0].keys())
    ws.append(headers)
    for r in rows:
        ws.append([r.get(h) for h in headers])
    for i, h in enumerate(headers, start=1):
        ws.column_dimensions[get_column_letter(i)].width = max(14, min(34, len(h) + 2))
    wb.save(str(path))
