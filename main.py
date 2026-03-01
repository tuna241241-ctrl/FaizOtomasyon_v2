import os
import shutil
import uuid
import threading
from pathlib import Path
from sqlalchemy import func
from Scripts.models import MasterData
import traceback
from datetime import datetime, date

from Scripts.constants import get_interest_rate

from fastapi import FastAPI, UploadFile, File, Depends, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session


from Scripts.db import engine, Base, get_db, SessionLocal
from Scripts.config import INPUT_DIR, FAILED_DIR, OUTPUT_DIR
from Scripts.jobs import create_job, set_job, get_job
from Scripts.excel_io import create_template_xlsx, read_import_xlsx, write_export_xlsx
from Scripts.validators import validate_import_rows
from Scripts.service import (
    run_batch_interest,
    export_master_rows,
    insert_new_rows_only,
    set_last_batch_run,
    set_last_export_run,
    set_last_import_run,
    AppMeta,
)

app = FastAPI(title="Hukuk Faiz Otomasyonu (Local Demo)")

BASE_DIR = Path(__file__).resolve().parent
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")


@app.get("/")
def index():
    return FileResponse(BASE_DIR / "static" / "index.html")


Base.metadata.create_all(bind=engine)


@app.get("/api/template/download")
def template_download():
    path = OUTPUT_DIR / "master_template.xlsx"
    create_template_xlsx(path)
    return FileResponse(path, filename="master_template.xlsx")


@app.get("/api/jobs/{job_id}")
def job_status(job_id: str, db: Session = Depends(get_db)):
    j = get_job(db, job_id)
    if not j:
        raise HTTPException(status_code=404, detail="Job not found")
    return {
        "job_id": j.job_id,
        "job_type": j.job_type,
        "status": j.status,
        "progress": j.progress,
        "message": j.message,
        "output_ready": bool(j.output_path) and j.status == "DONE",
    }


@app.post("/api/import")
def import_excel(file: UploadFile = File(...), db: Session = Depends(get_db)):
    job_id = str(uuid.uuid4())
    saved_path = INPUT_DIR / f"{job_id}_{file.filename}"
    create_job(db, job_id, "import", input_path=str(saved_path))

    with open(saved_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    threading.Thread(
        target=_import_job, args=(job_id, str(saved_path)), daemon=True
    ).start()
    return {"job_id": job_id}


def _import_job(job_id: str, saved_path: str):
    db = SessionLocal()
    try:
        set_job(db, job_id, status="RUNNING", progress=10, message="Excel okunuyor...")
        rows = read_import_xlsx(saved_path)

        set_job(db, job_id, progress=35, message="Validasyon...")
        errors = validate_import_rows(rows)
        if errors:
            failed_path = FAILED_DIR / os.path.basename(saved_path)
            shutil.move(saved_path, failed_path)
            set_job(
                db, job_id, status="FAILED", progress=100, message="; ".join(errors)
            )
            return

        set_job(db, job_id, progress=70, message="UPSERT (insert/update) yapılıyor...")
        inserted, skipped = insert_new_rows_only(db, rows, on_existing="skip")

        set_last_import_run(db, datetime.now())

        set_job(
            db,
            job_id,
            status="DONE",
            progress=100,
            message=f"Import OK. Inserted={inserted}, Skipped={skipped}",
        )
    except Exception as e:
        set_job(db, job_id, status="FAILED", progress=100, message=f"Import hata: {e}")
    finally:
        db.close()


@app.post("/api/batch/run")
def api_batch_run():
    try:
        job_id = create_job(status="PENDING", progress=0, message="Queued")
        threading.Thread(target=_batch_job, args=(job_id,), daemon=True).start()
        return {"job_id": job_id}
    except Exception as e:
        # terminal log'a tam traceback bas
        print("BATCH RUN endpoint error:", repr(e))
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Batch endpoint hata: {e}")


def _batch_job(job_id: str):
    db = SessionLocal()
    try:
        set_job(db, job_id, status="RUNNING", progress=5, message="Batch başlatıldı...")

        rows = db.query(MasterData).all()
        total = len(rows)
        if total == 0:
            set_job(
                db, job_id, status="DONE", progress=100, message="Master tablo boş."
            )
            return

        today = date.today()
        updated = 0

        for i, r in enumerate(rows, start=1):
            # previous = current kopyala
            r.previous_month_cumul_interest = float(r.current_cumul_interest or 0.0)
            prev = float(r.previous_month_cumul_interest or 0.0)

            if int(r.personel_alacak_flag or 0) == 0:
                rate = get_interest_rate(r.interest_type)
                case_value = float(r.case_value or 0.0)
                monthly = case_value * rate * 30.0 / 360.0
                r.monthly_interest_amount = monthly
                r.current_cumul_interest = prev + monthly
            else:
                main = float(r.severance_main_capital or 0.0)
                days = float(r.severance_days or 0.0)
                dep_rate = float(r.deposit_interest or 0.0)
                sev_interest = main * days * dep_rate / 360.0
                r.severance_interest_amount = sev_interest
                r.current_cumul_interest = prev + sev_interest

                # moral (aynı mantık)
                moral_main = float(r.moral_main_capital or 0.0)
                moral_days = float(r.moral_days or 0.0)
                legal_rate = float(r.legal_interest or 0.0)
                moral = moral_main * moral_days * legal_rate / 360.0
                r.moral_interest_amount = moral

                r.current_cumul_interest = prev + sev_interest + moral

            r.last_reported_date = today
            updated += 1

            # progress %
            pct = int((i / total) * 95)  # 5..100 aralığına yayıyoruz
            set_job(
                db,
                job_id,
                progress=min(100, 5 + pct),
                message=f"Hesaplanıyor... ({i}/{total})",
            )

        db.commit()

        # meta tabloya son batch run datetime yaz (aşağıdaki meta fonksiyonunu ekleyeceğiz)
        set_last_batch_run(db, datetime.now(), updated)

        set_job(
            db,
            job_id,
            status="DONE",
            progress=100,
            message=f"Batch OK. Updated={updated}",
        )

    except Exception as e:
        set_job(db, job_id, status="FAILED", progress=100, message=f"Batch hata: {e}")
    finally:
        db.close()


@app.post("/api/export")
def export_run(db: Session = Depends(get_db)):
    job_id = str(uuid.uuid4())
    create_job(db, job_id, "export")
    threading.Thread(target=_export_job, args=(job_id,), daemon=True).start()
    return {"job_id": job_id}


def _export_job(job_id: str):
    db = SessionLocal()
    try:
        set_job(
            db, job_id, status="RUNNING", progress=20, message="Veriler hazırlanıyor..."
        )
        rows = export_master_rows(db)
        set_job(db, job_id, progress=75, message="Excel yazılıyor...")
        out_path = OUTPUT_DIR / f"master_report_{job_id}.xlsx"
        write_export_xlsx(out_path, rows)

        set_last_export_run(db, datetime.now())

        set_job(
            db,
            job_id,
            status="DONE",
            progress=100,
            message="Export hazır.",
            output_path=str(out_path),
        )
    except Exception as e:
        set_job(db, job_id, status="FAILED", progress=100, message=f"Export hata: {e}")
    finally:
        db.close()


@app.get("/api/export/download/{export_job_id}")
def export_download(export_job_id: str, db: Session = Depends(get_db)):
    j = get_job(db, export_job_id)
    if not j or j.status != "DONE" or not j.output_path:
        raise HTTPException(status_code=404, detail="Export hazır değil")
    return FileResponse(j.output_path, filename=os.path.basename(j.output_path))


@app.get("/api/meta/last-reported")
def last_reported_meta(db: Session = Depends(get_db)):
    last_date = db.query(func.max(MasterData.last_reported_date)).scalar()
    return {"last_reported_date": last_date.isoformat() if last_date else None}


@app.get("/api/meta/dashboard")
def api_meta_dashboard():
    db = SessionLocal()
    try:

        def get(key):
            r = db.query(AppMeta).filter(AppMeta.key == key).first()
            return r.value if r else None

        return {
            "last_batch_run_at": get("last_batch_run_at"),
            "last_import_at": get("last_import_at"),
            "last_export_at": get("last_export_at"),
        }
    finally:
        db.close()
