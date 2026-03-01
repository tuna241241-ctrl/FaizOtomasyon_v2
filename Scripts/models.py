from sqlalchemy import Column, Integer, String, Float, Date, DateTime
from datetime import datetime
from .db import Base


class MasterData(Base):
    __tablename__ = "master_data"

    id = Column(Integer, primary_key=True, index=True)
    esas_no = Column(String, unique=True, index=True, nullable=False)

    court = Column(String, nullable=True)
    type = Column(String, nullable=True)
    opposite_person = Column(String, nullable=True)

    case_value = Column(Float, default=0.0)
    decide_value = Column(Float, default=0.0)

    interest_type = Column(String, nullable=True)
    interest_rate = Column(
        Float, default=0.0
    )  # derived from constants during batch (audit)

    monthly_interest_amount = Column(Float, default=0.0)
    interest_started_date = Column(Date, nullable=True)

    previous_month_cumul_interest = Column(Float, default=0.0)
    current_cumul_interest = Column(Float, default=0.0)

    expense = Column(Float, default=0.0)
    case_attorney_fee = Column(Float, default=0.0)
    enforcement_attorney_fee = Column(Float, default=0.0)

    case_date = Column(Date, nullable=True)
    last_reported_date = Column(Date, nullable=True)
    result_date = Column(Date, nullable=True)

    status = Column(String, nullable=True)
    high_court = Column(String, nullable=True)
    kind = Column(String, nullable=True)
    claim_type = Column(String, nullable=True)

    case_type = Column(String, nullable=False, default="insurance")  # insurance/other
    personel_alacak_flag = Column(Integer, default=0)  # 0/1

    severance_main_capital = Column(Float, default=0.0)
    severance_days = Column(Integer, default=0)
    deposit_interest = Column(Float, default=0.0)
    severance_interest_amount = Column(Float, default=0.0)

    moral_main_capital = Column(Float, default=0.0)
    legal_interest = Column(Float, default=0.0)
    moral_days = Column(Integer, default=0)
    moral_interest_amount = Column(Float, default=0.0)

    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Job(Base):
    __tablename__ = "job"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(String, unique=True, index=True, nullable=False)

    job_type = Column(String, nullable=False)  # import/batch/export
    status = Column(String, default="PENDING")
    progress = Column(Integer, default=0)
    message = Column(String, default="")

    input_path = Column(String, nullable=True)
    output_path = Column(String, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class AppMeta(Base):
    __tablename__ = "app_meta"
    id = Column(Integer, primary_key=True)
    key = Column(String, unique=True, nullable=False)
    value = Column(String, nullable=True)
    updated_at = Column(DateTime, nullable=True)
