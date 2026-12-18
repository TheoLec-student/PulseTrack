"""Chemins du projet"""
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT_DIR / "data"
PROFILE_DIR = DATA_DIR   # fichiers bruts : data/<pseudo>/AAAA-MM-JJ.csv
DB_PATH = DATA_DIR / "data.db"
