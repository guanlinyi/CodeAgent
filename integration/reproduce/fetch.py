"""Checkout only named revisions into an empty, disposable run."""

import concurrent.futures as cf
import json
import os
from pathlib import Path
import subprocess as sp
import sys
import time

base = Path(__file__).parent
run = Path(os.getenv("RUN", "/runset"))
src = run / "input"
out = run / "output"


def lock(name):
    return [r.split() for r in (base / name).read_text().splitlines() if r.strip()]


def checkout(dest, repo, sha):
    path = src / dest
    path.mkdir(parents=True, exist_ok=True)
    log = out / (dest.replace("/", "_") + ".log")
    with log.open("a") as f:

        def git(*args):
            return sp.check_output(
                ["git", "-c", "http.version=HTTP/1.1", *args],
                cwd=path,
                stderr=f,
                text=True,
                timeout=900,
            ).strip()

        git("init", "-q")
        url = f"https://github.com/{repo}.git"
        if dest.endswith("STM32H7"):
            git(
                "sparse-checkout",
                "set",
                "Drivers/CMSIS",
                "Drivers/STM32H7xx_HAL_Driver",
                "Drivers/BSP/STM32H7xx_Nucleo",
                "Drivers/BSP/Components",
                "Middlewares/Third_Party/LwIP",
                "Middlewares/ST/STM32_Audio",
            )
        for i in range(3):
            try:
                git("fetch", "-q", "--depth=1", "--no-tags", url, sha)
                git("checkout", "-q", "--detach", sha)
                if git("rev-parse", "HEAD") != sha:
                    raise ValueError("revision mismatch")
                print(dest, sha, flush=True)
                return True
            except (sp.SubprocessError, OSError) as e:
                print(e, file=f)
                time.sleep(i + 1)
    return False


def fetch(row):
    key, repo, sha = row
    try:
        ok = checkout(*row)
        deps = {}
        if ok and key == "h745":
            for rel, remote, rev in lock("deps.lock"):
                if rel.startswith("vendor/lts/") and not deps["vendor/lts"]:
                    continue
                deps[rel] = checkout(key + "/" + rel, remote, rev)
        data = dict(repo=repo, commit=sha, verified=ok, dependencies=deps)
    except Exception as exc:
        data = dict(verified=False, error=str(exc))
    (out / (key + ".json")).write_text(json.dumps(data, indent=2))


if __name__ == "__main__":
    out.mkdir(exist_ok=True, parents=True)
    with cf.ThreadPoolExecutor(4) as pool:
        list(
            pool.map(
                fetch,
                [
                    r
                    for r in lock("sources.lock")
                    if not sys.argv[1:] or r[0] in sys.argv[1:]
                ],
            )
        )
