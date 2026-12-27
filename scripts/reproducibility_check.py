"""Run the pipeline twice in clean folders and compare every output with the committed copy."""
import json, platform, shutil, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import pandas
from retailbrain.core import run, sha256

OUTPUTS = sorted(["working/" + n for n in ("combined_unverified.csv", "preliminary_unverified_summary.csv",
    "row_level_audit.csv", "rejected_and_duplicate_audit.csv", "verified_transactions.csv",
    "report_coverage_audit.csv")] + ["final/weekly_sales_summary.csv", "final/product_performance.csv",
    "final/data_quality_summary.csv", "evidence/Reconciliation_Bridge.csv", "evidence/Detected_Anomalies.csv",
    "tests/validation_results.csv"])


def fresh():
    with tempfile.TemporaryDirectory() as folder:
        tmp = Path(folder)
        for name in ("raw", "config"):
            shutil.copytree(ROOT / name, tmp / name)
        run(tmp)
        return {o: sha256(tmp / o) for o in OUTPUTS}


def main():
    run(ROOT)
    committed = {o: sha256(ROOT / o) for o in OUTPUTS}
    one, two = fresh(), fresh()
    lines, bad = [], 0
    for o in OUTPUTS:
        ok = committed[o] == one[o] == two[o]
        bad += not ok
        lines.append(f"{'PASS' if ok else 'FAIL'}  {one[o]}  {o}")
    header = f"Python {platform.python_version()}, pandas {pandas.__version__}, {platform.system()}"
    (ROOT / "evidence" / "Reproducibility_Check.txt").write_text(
        f"{header}\nTwo clean-folder runs compared with the project outputs\n" + "\n".join(lines) +
        f"\n{len(OUTPUTS) - bad}/{len(OUTPUTS)} identical\n", encoding="utf-8", newline="\n")
    inputs = sorted((ROOT / "raw").glob("*.csv")) + [ROOT / "config" / "business_rules.json"] + sorted((ROOT / "retailbrain").glob("*.py"))
    hashes = {p.relative_to(ROOT).as_posix(): sha256(p) for p in inputs}
    import hashlib
    run_id = hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest()[:12]
    (ROOT / "evidence" / "run_manifest.json").write_text(json.dumps(
        {"run_id": run_id, "inputs_and_code": hashes, "outputs": one}, indent=2) + "\n", encoding="utf-8", newline="\n")
    version = ROOT / "working" / "versions" / run_id
    version.mkdir(parents=True, exist_ok=True)
    for o in ("working/row_level_audit.csv", "working/verified_transactions.csv"):
        shutil.copy(ROOT / o, version / Path(o).name)
    print(f"{len(OUTPUTS) - bad}/{len(OUTPUTS)} outputs identical; run_id {run_id}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
