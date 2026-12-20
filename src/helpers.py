"""Small helpers shared by the notebook."""

from pathlib import Path
import sqlite3

import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "ecommerce.db"
SQL_DIR = ROOT / "sql"
FIG_DIR = ROOT / "reports" / "figures"

# Soft pastel palette used for every chart
PINK, ROSE, YELLOW, PEACH, LILAC, MINT = "#F4A6C1", "#D9668F", "#F7D774", "#F8C8A0", "#CDB4DB", "#B8E0D2"
PALETTE = [ROSE, YELLOW, PINK, PEACH, LILAC, MINT]
TEXT = "#3A2E39"


def connect() -> sqlite3.Connection:
    if not DB_PATH.exists():
        raise FileNotFoundError("Database not found. Run:  python data/generate_data.py")
    return sqlite3.connect(DB_PATH)


def run_sql(con: sqlite3.Connection, name: str) -> pd.DataFrame:
    """Run a query file from the sql/ folder, e.g. run_sql(con, '03_monthly_kpis')."""
    return pd.read_sql((SQL_DIR / f"{name}.sql").read_text(), con)


def set_style() -> None:
    plt.rcParams.update({
        "figure.figsize": (11, 4.5), "figure.dpi": 110, "savefig.dpi": 110,
        "axes.facecolor": "#FFFDF7", "figure.facecolor": "white",
        "axes.edgecolor": "#E8D9DE", "axes.grid": True, "grid.color": "#F3E8EC",
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.titleweight": "bold", "axes.titlesize": 13, "axes.labelcolor": TEXT,
        "text.color": TEXT, "xtick.color": TEXT, "ytick.color": TEXT,
        "axes.prop_cycle": plt.cycler(color=PALETTE),
    })


def save(fig, name: str) -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG_DIR / f"{name}.png", bbox_inches="tight")


def lakh(x, _=None) -> str:
    """Axis formatter: 1,250,000 -> '12.5 L' (Indian lakh)."""
    return f"{x / 1e5:.1f} L"
