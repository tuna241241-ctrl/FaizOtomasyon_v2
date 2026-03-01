from datetime import date
from sqlalchemy.orm import Session

from .models import MasterData
from .constants import get_interest_rate


def run_monthly_batch(db: Session) -> int:
    """
    Tüm master_data satırları için:
      1) previous_month_cumul_interest = current_cumul_interest
      2) personel_alacak_flag'e göre faiz hesapla
      3) last_reported_date = today
    Return: güncellenen satır sayısı
    """
    today = date.today()

    rows = db.query(MasterData).all()
    updated_count = 0

    for r in rows:
        # 1) batch öncesi kopya
        r.previous_month_cumul_interest = float(r.current_cumul_interest or 0.0)

        prev = float(r.previous_month_cumul_interest or 0.0)

        # 2) hesap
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

        r.last_reported_date = today
        updated_count += 1

    db.commit()
    return updated_count
