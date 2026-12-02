"""Read and verify the existing A08–B08 E12 job without submitting a new job."""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen


JOB_ID = "job-ce036ed08dc84d1681a5ea2fd4a38c18"
TRACE_ID = "trace-9add02d5527045ee8e68ea93fb5ae174"
BASE = "c9c8aead2c1cede2b6d0e66f4c74604b8d64ca0b"
TARGET = "5348a9125827e1afcc79b2b2e51f78407b637b07"
IMAGE = (
    "sha256:87e144519b11dbbcda65a163c42c78d7804e58ff8b805bb9b3538f30fd3d9a9b"
)
TARGET_NAME = "build/main.o"

FILES = (
    "full-check.json",
    "baseline-full/actual-graph.json",
    "baseline-full/declared-graph.json",
    "incremental-check.json",
    "target-full/actual-graph.json",
    "target-full/declared-graph.json",
    "target-full/findings.json",
    "repair.json",
    "candidate.patch",
    "recheck.json",
    "validation/validation.json",
    "validation/program-output.json",
)


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def get(api, path):
    with urlopen(Request(api + path), timeout=20) as response:
        return response.status, dict(response.headers.items()), response.read()


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def project_graph(edges):
    graph = {}
    for edge in edges:
        graph.setdefault(edge["target"], set()).add(edge["dependency"])
    return {target: sorted(deps) for target, deps in graph.items()}


def normalize(findings):
    return sorted(
        (item["type"], item["target"], item["dependency"])
        for item in findings
    )


def validate(status, manifest, documents):
    require(status["status"] == "SUCCEEDED", status)
    require(status["job_id"] == JOB_ID, status)
    require(status["trace_id"] == TRACE_ID, status)

    require(manifest["base_commit"] == BASE, manifest)
    require(manifest["target_commit"] == TARGET, manifest)
    require(manifest["trace_id"] == TRACE_ID, manifest)
    require(manifest["execution_image_id"] == IMAGE, manifest)

    expected_base_actual = [
        "include/common.h",
        "include/config.h",
        "src/main.c",
    ]
    expected_target_actual = [
        "include/common.h",
        "include/config.h",
        "include/version.h",
        "src/main.c",
    ]
    expected_declared = ["include/common.h", "src/main.c"]
    expected_findings = [
        ("MISSING", TARGET_NAME, "include/config.h"),
        ("MISSING", TARGET_NAME, "include/version.h"),
    ]

    base_actual = project_graph(documents["baseline-full/actual-graph.json"])
    base_declared = project_graph(documents["baseline-full/declared-graph.json"])
    target_actual = project_graph(documents["target-full/actual-graph.json"])
    target_declared = project_graph(documents["target-full/declared-graph.json"])

    require(base_actual[TARGET_NAME] == expected_base_actual, base_actual)
    require(base_declared[TARGET_NAME] == expected_declared, base_declared)
    require(target_actual[TARGET_NAME] == expected_target_actual, target_actual)
    require(target_declared[TARGET_NAME] == expected_declared, target_declared)

    incremental = documents["incremental-check.json"]
    require(incremental["schema_version"] == "e11e12-1", incremental)
    require(incremental["kind"] == "incremental-check", incremental)
    require(incremental["commit"] == TARGET, incremental)

    data = incremental["data"]
    require(TARGET_NAME in data["actual"], data["actual"])
    require(TARGET_NAME in data["declared"], data["declared"])
    require(data["actual"][TARGET_NAME] == expected_target_actual, data["actual"])
    require(data["declared"][TARGET_NAME] == expected_declared, data["declared"])
    require(normalize(data["findings"]) == expected_findings, data["findings"])

    full_findings = documents["target-full/findings.json"]["findings"]
    require(normalize(full_findings) == expected_findings, full_findings)

    artifacts = {item["uri"]: item["sha256"] for item in manifest["artifacts"]}
    repair = documents["repair.json"]["data"]
    input_report = repair["input_report"]
    expected_uri = f"artifact://{JOB_ID}/incremental-check.json"
    require(input_report["uri"] == expected_uri, input_report)
    require(
        input_report["sha256"] == artifacts[expected_uri],
        "repair did not consume this job's incremental report",
    )

    edits = {
        (item["target"], item["dependency"])
        for item in repair["edits"]
    }
    require(
        edits == {
            (TARGET_NAME, "include/config.h"),
            (TARGET_NAME, "include/version.h"),
        },
        repair["edits"],
    )

    recheck = documents["recheck.json"]["data"]
    require(recheck["validation"]["accepted"] is True, recheck)
    require(
        not any(item["type"] == "MISSING" for item in recheck["findings"]),
        recheck["findings"],
    )
    require(
        documents["validation/program-output.json"]
        == {"initial": "10", "after_header_change": "11"},
        documents["validation/program-output.json"],
    )

    patch = documents["candidate.patch"]
    require("include/config.h" in patch, "config.h missing from patch")
    require("include/version.h" in patch, "version.h missing from patch")

    return {
        "passed": True,
        "job_id": JOB_ID,
        "trace_id": TRACE_ID,
        "base_commit": BASE,
        "target_commit": TARGET,
        "execution_image_id": IMAGE,
        "baseline_target": TARGET_NAME,
        "baseline_actual": expected_base_actual,
        "target_actual": expected_target_actual,
        "missing_dependencies": [
            "include/config.h",
            "include/version.h",
        ],
        "program_output": {"initial": "10", "after_header_change": "11"},
        "scope": (
            "Read-only A08 verification of an existing B08 job; "
            "B08 source and complete raw trace bundle were not locally executed."
        ),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--api", default="http://127.0.0.1:18080")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    api = args.api.rstrip("/")
    out = args.out
    out.mkdir(parents=True, exist_ok=False)

    code, _, raw = get(api, "/health")
    require(code == 200, f"health HTTP {code}")
    health = json.loads(raw)
    require(health == {"status": "ok", "schema_version": "e11e12-1"}, health)
    (out / "health.json").write_bytes(raw)

    code, _, raw = get(api, f"/v1/jobs/{JOB_ID}")
    require(code == 200, f"status HTTP {code}")
    status = json.loads(raw)
    (out / "status.json").write_bytes(raw)

    code, _, raw = get(api, f"/v1/jobs/{JOB_ID}/artifacts")
    require(code == 200, f"artifacts HTTP {code}")
    manifest = json.loads(raw)
    (out / "artifacts.json").write_bytes(raw)
    hashes = {item["uri"]: item["sha256"] for item in manifest["artifacts"]}

    documents = {}
    for name in FILES:
        code, headers, raw = get(api, f"/v1/jobs/{JOB_ID}/files/{name}")
        require(code == 200, f"{name}: HTTP {code}")
        uri = f"artifact://{JOB_ID}/{name}"
        digest = hashlib.sha256(raw).hexdigest()
        require(
            hashes.get(uri) == headers.get("X-Content-SHA256") == digest,
            f"{name}: SHA-256 mismatch",
        )
        path = out / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        (path.with_name(path.name + ".http.json")).write_text(
            json.dumps(
                {"http_status": code, "headers": headers, "sha256": digest},
                ensure_ascii=False,
                indent=2,
            ) + "\n",
            encoding="utf-8",
        )
        documents[name] = raw.decode("utf-8") if name == "candidate.patch" else json.loads(raw)

    summary = validate(status, manifest, documents)
    (out / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
