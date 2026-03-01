from sqlalchemy.orm import Session
from datetime import date, datetime
from .models import MasterData
from .interest_engine import run_monthly_batch
from .constants import get_interest_rate
from .models import AppMeta


def _to_date(v):
    if v is None:
        return None
    if isinstance(v, date):
        return v
    # openpyxl may give datetime
    if hasattr(v, "date"):
        try:
            return v.date()
        except Exception:
            pass
    return None


def _to_int(x, default=0):
    try:
        if x is None or str(x).strip() == "":
            return default
        return int(float(x))
    except Exception:
        return default


def _to_float(x, default=0.0):
    try:
        if x is None or str(x).strip() == "":
            return default
        return float(x)
    except Exception:
        return default


def run_batch_interest(db: Session) -> int:
    rows = db.query(MasterData).all()
    today = datetime.utcnow().date()
    updated = 0
    for m in rows:
        prev = float(m.previous_month_cumul_interest or 0.0)
        ct = (m.case_type or "").strip().lower()

        if ct == "insurance":
            rate = get_interest_rate(m.interest_type)
            m.interest_rate = rate  # audit
            mi = run_monthly_batch(m.case_value or 0.0, rate)
            m.monthly_interest_amount = mi
            m.current_cumul_interest = prev + mi
        elif ct == "other" and int(m.personel_alacak_flag or 0) == 1:
            m.monthly_interest_amount = 0.0
            m.current_cumul_interest = (
                prev
                + float(m.severance_interest_amount or 0.0)
                + float(m.moral_interest_amount or 0.0)
            )
        else:
            m.monthly_interest_amount = 0.0
            m.current_cumul_interest = prev

        m.last_reported_date = today
        updated += 1

    db.commit()
    return updated


def export_master_rows(db: Session) -> list[dict]:
    rows = db.query(MasterData).all()
    out = []
    for m in rows:
        out.append(
            {
                "id": m.id,
                "esas_no": m.esas_no,
                "case_type": m.case_type,
                "personel_alacak_flag": m.personel_alacak_flag,
                "interest_type": m.interest_type,
                "interest_rate": m.interest_rate,
                "case_value": m.case_value,
                "previous_month_cumul_interest": m.previous_month_cumul_interest,
                "monthly_interest_amount": m.monthly_interest_amount,
                "severance_interest_amount": m.severance_interest_amount,
                "moral_interest_amount": m.moral_interest_amount,
                "current_cumul_interest": m.current_cumul_interest,
                "last_reported_date": m.last_reported_date,
                "updated_at": m.updated_at,
            }
        )
    return out


def run_batch_interest(db: Session) -> int:
    return run_monthly_batch(db)


def insert_new_rows_only(
    db: Session, rows: list[dict], on_existing: str = "skip"
) -> tuple[int, int]:
    inserted = 0
    skipped = 0

    for r in rows:
        esas_no = str(r.get("esas_no") or "").strip()
        if not esas_no:
            continue

        exists = db.query(MasterData.id).filter(MasterData.esas_no == esas_no).first()
        if exists:
            if on_existing == "error":
                raise ValueError(f"Mevcut esas_no bulundu (insert-only): {esas_no}")
            skipped += 1
            continue

        m = MasterData()
        # minimum alanlar (senin read_import_xlsx çıktına göre artırılabilir)
        m.esas_no = esas_no
        m.court = r.get("court")
        m.type = r.get("type")
        m.opposite_person = r.get("opposite_person")
        m.case_value = r.get("case_value") or 0
        m.interest_type = r.get("interest_type")
        m.personel_alacak_flag = r.get("personel_alacak_flag") or 0

        # personel alanları
        m.severance_main_capital = r.get("severance_main_capital") or 0
        m.severance_days = r.get("severance_days") or 0
        m.deposit_interest = r.get("deposit_interest") or 0

        m.moral_main_capital = r.get("moral_main_capital") or 0
        m.moral_days = r.get("moral_days") or 0
        m.legal_interest = r.get("legal_interest") or 0

        # başlangıç kümülatif
        m.previous_month_cumul_interest = r.get("previous_month_cumul_interest") or 0
        m.current_cumul_interest = r.get("current_cumul_interest") or 0

        db.add(m)
        inserted += 1

    db.commit()
    return inserted, skipped


def upsert_meta(db, key: str, value: str):
    row = db.query(AppMeta).filter(AppMeta.key == key).first()
    if row:
        row.value = value
    else:
        row = AppMeta(key=key, value=value)
        db.add(row)
    db.commit()


def set_last_batch_run(db, run_time: datetime, updated_rows: int):
    upsert_meta(db, "last_batch_run_at", run_time.isoformat())
    upsert_meta(db, "last_batch_updated_rows", str(updated_rows))


def set_last_import_run(db, run_time: datetime):
    upsert_meta(db, "last_import_at", run_time.isoformat())


def set_last_export_run(db, run_time: datetime):
    upsert_meta(db, "last_export_at", run_time.isoformat())
