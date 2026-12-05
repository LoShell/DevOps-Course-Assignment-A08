"""Read-only verification of E13/E14 byte manifests and report/repair links."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    value = json.loads(path.read_text(encoding="utf-8-sig"))
    require(isinstance(value, dict), f"Expected object: {path}")
    return value


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def contained(root, name):
    require(isinstance(name, str) and "\\" not in name, "Invalid artifact path")
    relative = PurePosixPath(name)
    require(bool(name) and not relative.is_absolute() and ".." not in relative.parts,
            "Artifact path escapes result directory")
    path = root.joinpath(*relative.parts).resolve()
    require(path.is_relative_to(root.resolve()) and path.is_file(), f"Missing artifact: {name}")
    return path


def check_artifact(root, item, job):
    prefix = f"artifact://{job}/"
    require(isinstance(item, dict) and isinstance(item.get("uri"), str)
            and item["uri"].startswith(prefix), "Artifact belongs to another job")
    path = contained(root, item["uri"][len(prefix):])
    require(sha(path) == item["sha256"], f"Artifact SHA mismatch: {path.name}")
    require(path.stat().st_size == item["bytes"], f"Artifact byte count mismatch: {path.name}")
    return path


def verify_run(folder, expected_status=None):
    folder = folder.resolve()
    result = read(folder / "result.json")
    request = read(folder / "request.json")
    if result.get("schema_version") == "e14-compose-1":
        return verify_compose(folder, result, request, expected_status)
    require(result.get("schema_version") == "e11e12-1", "Wrong result schema")
    if expected_status:
        require(result["status"] == expected_status, "Unexpected run status")
    job, trace = result["job_id"], result["trace_id"]
    require(bool(job) and bool(trace), "Missing job or trace")
    if "target_commit" in result:
        require(result["target_commit"] == request["target"], "Wrong target commit")
        require(result["base_commit"] == request["base"], "Wrong base commit")
    artifacts = result["artifacts"]
    require(bool(artifacts), "Empty artifact manifest")
    require(len({item["uri"] for item in artifacts}) == len(artifacts), "Duplicate artifact URI")
    for item in artifacts:
        check_artifact(folder, item, job)
    stages = []
    envelopes = {}
    for stage in result["stages"]:
        name = stage["name"]
        require(name not in envelopes, "Duplicate stage")
        path = check_artifact(folder, stage["artifact"], job)
        require(path == (folder / (name + ".json")).resolve(), "Wrong stage path")
        envelope = read(path)
        require(envelope.get("schema_version") == "e11e12-1", "Wrong stage schema")
        require((envelope.get("job_id"), envelope.get("trace_id"), envelope.get("kind"),
                 envelope.get("status")) == (job, trace, name, "SUCCEEDED"), "Stage identity mismatch")
        expected_commit = request["base"] if name == "full-check" else request["target"]
        require(envelope.get("commit") == expected_commit, "Stage commit mismatch")
        if name in ("incremental-check", "fixed-md"):
            require(envelope["data"].get("commit") == request["target"], "Report payload commit mismatch")
        for item in envelope.get("artifacts", []):
            check_artifact(folder, item, job)
        stages.append(name)
        envelopes[name] = envelope
    mode = request["mode"]
    if result["status"] == "SUCCEEDED":
        expected = {"e12": ["draft", "full-check", "incremental-check", "repair", "recheck"],
                    "e11-a": ["full-check", "incremental-check"],
                    "e11-b": ["draft", "fixed-md", "repair", "recheck"]}[mode]
        require(stages == expected, "Incomplete or reordered stage chain")
        if mode in ("e12", "e11-b"):
            input_name = "fixed-md" if mode == "e11-b" else "incremental-check"
            report = check_artifact(folder, envelopes["repair"]["data"]["input_report"], job)
            require(report == (folder / (input_name + ".json")).resolve(), "Repair used another report")
            verdict = read(folder / "validation/validation.json")
            require(verdict.get("accepted") is True, "Patch was not accepted")
            require(envelopes["recheck"]["data"]["validation"] == verdict, "Validation link mismatch")
            findings = envelopes["recheck"]["data"]["findings"]
            require(not any(item["type"] == "MISSING" for item in findings), "Recheck still has missing dependencies")
            require(findings == read_findings(folder / "final-full/findings.json"), "Recheck findings mismatch")
            patched = folder / "target-project/Makefile"
            if patched.is_file():
                require(sha(patched) == envelopes["recheck"]["data"]["patched_makefile_sha256"],
                        "Patched Makefile SHA mismatch")
    return {"status": result["status"], "job_id": job, "trace_id": trace,
            "base": result.get("base_commit"), "target": result.get("target_commit"),
            "stages": stages, "artifacts": len(artifacts), "error": result.get("error")}


def read_findings(path):
    value = json.loads(path.read_text(encoding="utf-8-sig"))
    return value.get("findings") if isinstance(value, dict) else value


def verify_compose(folder, result, request, expected_status):
    if expected_status:
        require(result["status"] == expected_status, "Unexpected Compose status")
    job, trace = result["job_id"], result["trace_id"]
    require(result["target_commit"] == request["target"]
            and result["base_commit"] == request["base"], "Compose revision mismatch")
    def checked(item):
        path = contained(folder, item["uri"])
        require(sha(path) == item["sha256"], f"Compose artifact SHA mismatch: {path.name}")
        if "bytes" in item:
            require(path.stat().st_size == item["bytes"], "Compose artifact size mismatch")
        return path
    artifacts = result["artifacts"]
    require(bool(artifacts), "Empty Compose manifest")
    require(len({item["uri"] for item in artifacts}) == len(artifacts), "Duplicate Compose artifact")
    for item in artifacts:
        checked(item)
    envelopes = {}
    for stage in result["stages"]:
        name = stage["name"]
        require(name not in envelopes, "Duplicate Compose stage")
        path = checked(stage["artifact"])
        require(path == (folder / (name + ".json")).resolve(), "Wrong Compose stage path")
        envelope = read(path)
        expected_commit = request["base"] if name == "full-check" else request["target"]
        require((envelope.get("name"), envelope.get("status"), envelope.get("job_id"),
                 envelope.get("trace_id"), envelope.get("commit")) ==
                (name, "SUCCEEDED", job, trace, expected_commit), "Compose stage identity mismatch")
        envelopes[name] = envelope
    if result["status"] == "SUCCEEDED":
        require(list(envelopes) == ["draft", "full-check", "incremental-check", "repair", "recheck"],
                "Incomplete Compose chain")
        increment = envelopes["incremental-check"]["data"]
        expected_report = "incremental/incremental-check.json"
        require(increment["report"].endswith("/" + expected_report), "Unexpected transferred report path")
        report_path = contained(folder, expected_report)
        require(sha(report_path) == increment["sha256"], "Transferred report hash mismatch")
        report = read(report_path)
        require((report["schema_version"], report["kind"], report["status"], report["commit"],
                 report["data"]["commit"], report["job_id"], report["trace_id"]) ==
                ("e11e12-1", "incremental-check", "SUCCEEDED", request["target"],
                 request["target"], job, trace), "Compose report provenance mismatch")
        require(increment == read(folder / "incremental-response.json"), "Incremental response mismatch")
        repair = envelopes["repair"]["data"]
        require(repair == read(folder / "repair-response.json"), "Repair response mismatch")
        patch_path = contained(folder, "repair-work/candidate.patch")
        require(sha(patch_path) == repair["sha256"], "Repair patch SHA mismatch")
        verdict = read(folder / "repair-work/validation/validation.json")
        require(repair["validation"] == verdict and verdict["accepted"] is True, "Compose patch not accepted")
        recheck = envelopes["recheck"]["data"]
        findings = read_findings(folder / "final-full/findings.json")
        require(recheck["remaining_missing"] == 0, "Compose reports remaining missing dependencies")
        require(recheck["result"] == read(folder / "recheck-response.json"), "Recheck response mismatch")
        require(recheck["result"]["result"]["findings"] == findings, "Compose findings mismatch")
        require(not any(item["type"] == "MISSING" for item in findings), "Compose recheck contains MISSING")
    return {"status": result["status"], "job_id": job, "trace_id": trace,
            "base": result["base_commit"], "target": result["target_commit"],
            "stages": list(envelopes), "artifacts": len(artifacts), "error": result.get("error")}


def verify_manifest(root):
    count = 0
    for line in (root / "SHA256SUMS.txt").read_text(encoding="utf-8-sig").splitlines():
        expected, name = line.split(None, 1)
        path = contained(root, name.lstrip("*"))
        require(sha(path) == expected, f"Package SHA mismatch: {name}")
        count += 1
    require(count > 0, "Empty package manifest")
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--manifest", action="store_true")
    parser.add_argument("--status", choices=["SUCCEEDED", "FAILED", "TIMED_OUT"])
    args = parser.parse_args()
    output = {"manifest_files": verify_manifest(args.folder)} if args.manifest else verify_run(args.folder, args.status)
    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
