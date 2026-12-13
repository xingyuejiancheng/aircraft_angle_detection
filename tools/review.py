"""Run isolated ROS regressions and retain per-frame evidence."""
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys

COUNTS = {"dynamic": 144, "stress": 135, "gazebo": 10}


def parse(log, suite):
    frames = []
    reports = []
    decoder = json.JSONDecoder()
    for line in log.splitlines():
        if "TUG_FRAME " in line:
            frames.append(decoder.raw_decode(line.split("TUG_FRAME ", 1)[1])[0])
        elif '"passed"' in line and "{" in line:
            reports.append(decoder.raw_decode(line[line.index("{"):])[0])
    if len(reports) != 1 or reports[0].get("suite", "gazebo") != suite:
        raise ValueError("验收摘要缺失、重复或套件不符")
    report = reports[0]
    stamps = {f["stamp_ns"] for f in frames}
    report["trace_ok"] = len(frames) == len(stamps) == COUNTS[suite]
    report["frames"] = frames
    return report


def run(docker, directory, suite):
    target = "gazebo" if suite == "gazebo" else "perception"
    tag = f"aircraft-tug-{target}:review"
    digest = subprocess.check_output(docker + ["image", "inspect", "-f", "{{.Id}}", tag],
                                     text=True).strip()
    name = f"tug-{suite}-{directory.name}".lower()
    cmd = docker + ["run", "--name", name, "--rm", "--network", "none",
                    "-e", "ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST", digest]
    if suite == "stress":
        cmd.extend(["ros2", "launch", "tug_perception", "simulation.launch.py", "suite:=stress"])
    path = directory / (suite + ".log")
    with path.open("w") as log:
        try:
            code = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, timeout=120).returncode
        except subprocess.TimeoutExpired:
            subprocess.run(docker + ["rm", "-f", name], check=False)
            raise
    result = parse(path.read_text(), suite)
    result.update(image=digest, exit_code=code)
    result["passed"] = result["passed"] is True and code == 0 and result["trace_ok"]
    return result


def main():
    from render import render
    root = Path("reports/runs")
    directory = root / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    directory.mkdir(parents=True)
    print(directory, flush=True)
    results = {}
    for suite in COUNTS:
        try:
            result = run(sys.argv[1:], directory, suite)
        except (ValueError, OSError, subprocess.SubprocessError, KeyError) as exc:
            result = {"passed": False, "error": str(exc)}
        results[suite] = result
        (directory / (suite + ".json")).write_text(json.dumps(result, indent=2, ensure_ascii=False))
        print(suite, result.get("error", result["passed"]), flush=True)
    (directory / "index.html").write_text(render(results, directory.name))
    link = root / (directory.name + ".tmp")
    link.symlink_to(directory.name)
    link.replace(root / "latest")
    return int(not all(r["passed"] for r in results.values()))


if __name__ == "__main__":
    sys.exit(main())
