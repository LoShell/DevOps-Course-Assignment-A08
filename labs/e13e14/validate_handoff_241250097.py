"""Run actual-project C2/C3 injections against isolated copies of A reports."""
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

from verify_evidence_241250097 import read, require, sha, verify_run


def run_case(source, target, folder, expected, message=None):
    folder.mkdir(parents=True, exist_ok=False)
    output = folder / "fixed-md.json"
    command = ["python3", "labs/e13e14/handoff_a_to_b.py", "--a-result", str(source / "result.json"),
               "--target-sha", target, "--out", str(output)]
    (folder / "command.json").write_text(json.dumps(command, indent=2) + "\n")
    proc = subprocess.run(command, capture_output=True, text=True)
    (folder / "console.log").write_text(proc.stdout + proc.stderr)
    (folder / "exit-code.txt").write_text(str(proc.returncode) + "\n")
    require((proc.returncode == 0) == expected, f"Unexpected acceptance: {folder.name}")
    require(output.exists() == expected, "Rejected input produced a handoff")
    if message:
        require(message in proc.stderr, f"Wrong rejection reason: {folder.name}")
    return {"case": folder.name, "exit_code": proc.returncode,
            "expected_acceptance": expected, "output_created": output.exists(),
            "expected_error": message, "source_result_sha256": sha(source / "result.json")}


def refresh_stage_manifest(folder, envelope):
    stage_path = folder / "incremental-check.json"
    stage_path.write_text(json.dumps(envelope, indent=2) + "\n")
    result = read(folder / "result.json")
    for item in [x["artifact"] for x in result["stages"]] + result["artifacts"]:
        if item["uri"].endswith("/incremental-check.json"):
            item.update(sha256=sha(stage_path), bytes=stage_path.stat().st_size)
    (folder / "result.json").write_text(json.dumps(result, indent=2) + "\n")


def main(run):
    root = run / "C2-C3"
    root.mkdir(exist_ok=False)
    summary = {}
    for name in ("A08", "B08"):
        source = run / name / "evidence"
        info = verify_run(source, "SUCCEEDED")
        folder = root / name
        folder.mkdir()
        target = info["target"]
        cases = [run_case(source, target, folder / "positive-before", True),
                 run_case(source, info["base"], folder / "C2-wrong-target", False,
                          "A task belongs to another target commit")]
        for case, field, value, error in [
            ("C2-inner-commit", "data", info["base"], "Incremental report identity or target mismatch"),
            ("C2-other-job", "job_id", "job-another-isolated-run", "Incremental report identity or target mismatch"),
            ("C3-report-bytes", None, None, "Artifact hash or size mismatch"),
            ("C3-nested-artifact", None, None, "Artifact hash or size mismatch")]:
            copied = folder / (case + "-input")
            shutil.copytree(source, copied)
            report = read(copied / "incremental-check.json")
            if field == "data":
                report["data"]["commit"] = value
                refresh_stage_manifest(copied, report)
            elif field:
                report[field] = value
                refresh_stage_manifest(copied, report)
            else:
                changed = copied / ("incremental-check.json" if case == "C3-report-bytes" else "incremental-report.json")
                before = sha(changed)
                with changed.open("ab") as stream:
                    stream.write(b"\n")
                (folder / (case + "-hashes.json")).write_text(json.dumps({
                    "path": changed.name, "original_sha256": before, "altered_sha256": sha(changed),
                    "retained_old_manifest": True}, indent=2) + "\n")
            cases.append(run_case(copied, target, folder / case, False, error))
        cases.append(run_case(source, target, folder / "positive-after", True))
        require(read(folder / "positive-before/fixed-md.json") == read(folder / "positive-after/fixed-md.json"),
                "Fault injection changed original report")
        summary[name] = {"source": info, "cases": cases}
        print("C2_C3_PROJECT=PASS", name, "cases=", len(cases), flush=True)
    (root / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
