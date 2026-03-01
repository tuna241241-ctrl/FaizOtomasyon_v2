# Faiz oranları: TEK kaynak
INTEREST_RATES = {
    "YASAL": 0.09,
    "LEGAL": 0.09,
    "AVANS": 0.12,
    "DEFAULT": 0.12,
    "TICARI": 0.18,
    "MEVDUAT": 0.25,
    "DEPOSIT": 0.25,
}


def get_interest_rate(interest_type: str) -> float:
    if not interest_type:
        return 0.0
    key = interest_type.strip().lower()
    return float(INTEREST_RATES.get(key, 0.0))
