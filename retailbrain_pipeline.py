"""Entry point: python retailbrain_pipeline.py"""
import logging, sys
from pathlib import Path
from retailbrain.core import run

ROOT = Path(__file__).resolve().parent

if __name__ == "__main__":
    (ROOT / "logs").mkdir(exist_ok=True)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[logging.FileHandler(ROOT / "logs" / "pipeline.log", encoding="utf-8"),
                                  logging.StreamHandler()])
    df, _, _ = run(ROOT)
    print(f"Completed. Rows: {len(df)} | " + " | ".join(f"{k}: {v}" for k, v in df.status.value_counts().items()))
