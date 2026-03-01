from sqlalchemy.orm import Session
from .models import Job

def create_job(db: Session, job_id: str, job_type: str, input_path: str | None = None) -> Job:
    j = Job(job_id=job_id, job_type=job_type, status="PENDING", progress=0, message="", input_path=input_path)
    db.add(j)
    db.commit()
    db.refresh(j)
    return j

def set_job(db: Session, job_id: str, *, status=None, progress=None, message=None, output_path=None) -> None:
    j = db.query(Job).filter(Job.job_id == job_id).first()
    if not j:
        return
    if status is not None:
        j.status = status
    if progress is not None:
        j.progress = max(0, min(100, int(progress)))
    if message is not None:
        j.message = message
    if output_path is not None:
        j.output_path = output_path
    db.commit()

def get_job(db: Session, job_id: str) -> Job | None:
    return db.query(Job).filter(Job.job_id == job_id).first()
