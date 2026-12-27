"""Run every step, stop on the first failure, and save the real console output."""
import os, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
STEPS = [["retailbrain_pipeline.py"], ["scripts/independent_verification.py"],
         ["scripts/question_and_change_tests.py"], ["scripts/reproducibility_check.py"],
         ["scripts/build_visuals.py"], ["-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py", "-v"]]
log, code = [], 0
for step in STEPS:
    r = subprocess.run([sys.executable, *step], cwd=ROOT, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    log.append(f"$ python {' '.join(step)}\n{r.stdout}{r.stderr}exit code: {r.returncode}\n")
    print(log[-1])
    if r.returncode:
        code = r.returncode
        break
(ROOT / "tests" / "test_run_output.txt").write_text("\n".join(log), encoding="utf-8")
sys.exit(code)
