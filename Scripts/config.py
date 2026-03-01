from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]

INPUT_DIR = BASE_DIR / "Input" / "Input"
FAILED_DIR = BASE_DIR / "Input" / "Failed"
OUTPUT_DIR = BASE_DIR / "Output"

DB_PATH = BASE_DIR / "faiz.db"
SQLALCHEMY_DATABASE_URL = f"sqlite:///{DB_PATH.as_posix()}"

INPUT_DIR.mkdir(parents=True, exist_ok=True)
FAILED_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
