ALLOWED_CASE_TYPES = {"insurance", "other"}

def _lower(x):
    return str(x).strip().lower() if x is not None else ""

def _is_blank(x):
    return x is None or str(x).strip() == ""

def _to_int(x, default=0):
    try:
        if _is_blank(x):
            return default
        return int(float(x))
    except Exception:
        return default

def _to_float(x, default=0.0):
    try:
        if _is_blank(x):
            return default
        return float(x)
    except Exception:
        return default

def validate_import_rows(rows: list[dict]) -> list[str]:
    errors: list[str] = []
    if not rows:
        return ["Excel içinde veri yok."]

    for idx, r in enumerate(rows, start=2):  # header is row 1
        esas_no = str(r.get("esas_no") or "").strip()
        if not esas_no:
            errors.append(f"Satır {idx}: esas_no boş olamaz.")
            continue

        case_type = _lower(r.get("case_type") or "insurance")
        if case_type not in ALLOWED_CASE_TYPES:
            errors.append(f"Satır {idx}: case_type sadece insurance/other olabilir.")

        prev = _to_float(r.get("previous_month_cumul_interest"), None)
        if prev is None:
            errors.append(f"Satır {idx}: previous_month_cumul_interest zorunlu ve numeric olmalı.")

        if case_type == "insurance":
            if _is_blank(r.get("interest_type")):
                errors.append(f"Satır {idx}: insurance için interest_type zorunlu (rate constants.py'den gelir).")
            cv = _to_float(r.get("case_value"), None)
            if cv is None:
                errors.append(f"Satır {idx}: insurance için case_value zorunlu ve numeric olmalı.")

        if case_type == "other" and _to_int(r.get("personel_alacak_flag"), 0) == 1:
            sev = _to_float(r.get("severance_interest_amount"), None)
            mor = _to_float(r.get("moral_interest_amount"), None)
            if sev is None:
                errors.append(f"Satır {idx}: other+personel için severance_interest_amount zorunlu ve numeric olmalı.")
            if mor is None:
                errors.append(f"Satır {idx}: other+personel için moral_interest_amount zorunlu ve numeric olmalı.")

    return errors
