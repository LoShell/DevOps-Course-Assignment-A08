"""Audit the supplied B08 receipt; this does not execute B08 services."""
import argparse
import json
from pathlib import Path

from verify_evidence_241250097 import read, require, sha, verify_manifest, verify_run


def audit(root, original_a, interface_source):
    manifest_count = verify_manifest(root)
    evidence = root / "evidence"
    work, data = evidence / "work", evidence / "data"
    metadata = read(root / "正式验收核验.json")
    runs = {}
    for name, recorded in metadata["tests"].items():
        result = verify_run(evidence / recorded["evidence_path"], recorded["status"])
        require(result["job_id"] == recorded["job_id"]
                and result["trace_id"] == recorded["trace_id"], "Receipt summary job mismatch")
        require(result["artifacts"] == recorded["artifact_count"], "Receipt summary artifact count mismatch")
        if "error_code" in recorded and isinstance(result["error"], dict):
            require(result["error"]["code"] == recorded["error_code"], "Wrong rejection error")
        runs[name] = result
    fixed = data / "e13-b08-handoff/fixed-md.json"
    stale = data / "e13-b08-handoff/stale.json"
    changed = data / "e13-b08-handoff/tampered.json"
    good_request = read(data / "e13-b08-handoff/accepted.json")
    old_request = read(data / "e13-b08-handoff/stale-request.json")
    bad_request = read(data / "e13-b08-handoff/tampered-request.json")
    require(sha(fixed) == good_request["fixed_report_sha256"], "B08 positive request hash mismatch")
    require(sha(stale) == old_request["fixed_report_sha256"], "C2 must pass byte integrity first")
    require(read(stale)["commit"] != old_request["target"], "C2 has no stale target injection")
    require(changed.read_bytes() == fixed.read_bytes() + b"\n", "C3 mutation is not the documented newline")
    require(bad_request["fixed_report_sha256"] == sha(fixed) != sha(changed), "C3 did not retain original hash")
    for name, error in [("C2-old-report", "STALE_REPORT"), ("C3-altered-report", "ARTIFACT_HASH_MISMATCH")]:
        result = read(work / name / "result.json")
        require(result["status"] == "FAILED" and result["error"]["code"] == error, "Wrong B08 rejection")
        require(not any(s["name"] in ("fixed-md", "repair", "recheck") for s in result["stages"]),
                "Rejected report reached downstream stage")
        require(not (work / name / "fixed-md-input.json").exists(), "Rejected report was consumed")
    consumer = work / "C1-A08-report"
    consumed = read(consumer / "fixed-md-input.json")
    require((consumer / "fixed-md-input.json").read_bytes() == fixed.read_bytes(), "B08 consumed different bytes")
    a_results = [p for p in original_a.rglob("result.json")
                 if read(p).get("schema_version") == "e11e12-1"]
    require(len(a_results) == 1, "Missing original A report result")
    source_folder = a_results[0].parent
    source = verify_run(source_folder, "SUCCEEDED")
    source_report = source_folder / "incremental-check.json"
    provenance = consumed["source_report"]
    require((provenance["job_id"], provenance["trace_id"], provenance["sha256"]) ==
            (source["job_id"], source["trace_id"], sha(source_report)), "A-to-B source linkage mismatch")
    require(provenance["uri"] == f"artifact://{source['job_id']}/incremental-check.json", "Wrong source URI")
    require(consumed["data"] == read(source_report)["data"], "Handoff changed A findings")
    interface = interface_source.read_text(encoding="utf-8")
    require("if 'fixed_report_sha256' in request:" in interface
            and "envelope=load_artifact(fixed, request['fixed_report_sha256'])" in interface,
            "Pinned B08 source does not expose the expected report-hash interface")
    logs = (work / "deployment/services.log").read_text(encoding="utf-8")
    role_checks = {}
    for name in ("E14-fixed", "E14-B08", "E14-A08", "E14-recovery"):
        result = runs[name]
        entries = []
        for line in logs.splitlines():
            pos = line.find('{"role"')
            if pos >= 0:
                item = json.loads(line[pos:])
                if item.get("job_id") == result["job_id"]:
                    entries.append(item)
        roles = {item["role"] for item in entries if item.get("status") == "SUCCEEDED"
                 and item.get("trace_id") == result["trace_id"]}
        require(roles == {"draft", "buildchecker", "echecker", "mdfixer"}, "Incomplete four-role logs")
        role_checks[name] = sorted(roles)
    return {"status": "PASS", "scope": "independent audit of supplied B08 execution evidence",
            "manifest_files": manifest_count, "runner_sha": metadata["runner_sha"],
            "image": metadata["teaching_image_id"], "original_A_report": source,
            "fixed_report_sha256": sha(fixed), "tampered_report_sha256": sha(changed),
            "stale_report_sha256": sha(stale), "runs": runs, "four_role_logs": role_checks,
            "B08_source_interface": {
                "repository": "Delario17/B08-E7-to-the-end",
                "commit": "53681fa76800f51fc954db576f1b2be404085b89",
                "path": "labs/e11e12/pipeline.py",
                "downloaded_source_sha256": sha(interface_source),
                "verification": "GitHub source at supplied SHA checks fixed_report_sha256 via load_artifact before consumption"},
            "limits": ["B08 services were executed by B08; audited by 241250097",
                       "B08 four-service results do not prove A08 cloud deployment acceptance",
                       "Release tag and final integration repository require group agreement"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--original-a", type=Path, required=True)
    parser.add_argument("--interface-source", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = audit(args.root, args.original_a, args.interface_source)
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("B08_RECEIPT_AUDIT=PASS", "manifest_files=", result["manifest_files"], "runs=", len(result["runs"]))
