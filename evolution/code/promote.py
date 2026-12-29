"""Verify a release contract and atomically publish a reviewed local adapter set."""

from pathlib import Path
import json, hashlib, sys, subprocess, tempfile, os
from integration.tools.registry import HERE, manifest
from integration.code.cli import PKG


def validate(contract, records, tools):
    if not contract or set(records) != set(contract):
        raise ValueError("missing cases")
    for case, required in contract.items():
        r = records[case]
        if r["project"] != case or r["tools"] != tools:
            raise ValueError("wrong release or case")
        checks = r["checks"]
        if (
            not required
            or not set(required) <= set(checks)
            or not all(v is True for v in checks.values())
        ):
            raise ValueError("failed " + case)


def promote(contract_path, evidence):
    if not __debug__:
        raise RuntimeError("assertions disabled")
    contract = json.loads(contract_path.read_text())
    records = {
        k: json.loads((evidence / k / "output/eval.json").read_text()) for k in contract
    }
    tools = manifest()
    validate(contract, records, tools)
    for folder in ("evolution/tests", "integration/tests"):
        subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", folder],
            cwd=PKG,
            check=True,
        )
    if manifest() != tools:
        raise RuntimeError("candidate changed")
    payload = json.dumps(
        dict(tools=tools, contract=contract, records=records), sort_keys=True
    ).encode()
    release = hashlib.sha256(payload).hexdigest()
    record = dict(version=release, tools=tools, cases=list(contract))
    artifacts = HERE / "versions"
    artifacts.mkdir(exist_ok=True)
    (artifacts / (release + ".json")).write_bytes(payload)
    with tempfile.NamedTemporaryFile("w", dir=HERE, delete=False) as tmp:
        json.dump(record, tmp, indent=2)
    os.replace(tmp.name, HERE / "active.json")
    return record


if __name__ == "__main__":
    print(promote(Path(sys.argv[1]), Path(sys.argv[2])))
