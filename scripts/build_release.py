"""Builds the release zip that Jaime uploads to S3 deploy/ for the EC2 instances.

    python scripts/build_release.py

Creates build/app-<git short hash>.zip containing app/, worker/, migrations/,
deploy/, requirements.txt and a VERSION file (shown in the page footer).
Works on Windows and Linux. Shell and service files are stored with Linux line
endings so they run on Amazon Linux even when built on Windows.
"""
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INCLUDE_DIRS = ["app", "worker", "migrations", "deploy"]
INCLUDE_FILES = ["requirements.txt"]
LINUX_TEXT = {".sh", ".service", ".conf", ".json", ".py", ".ini", ".mako", ".txt", ".html", ""}


def git_version():
    try:
        version = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True).strip()
        dirty = subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT, text=True).strip()
        return version + ("-dirty" if dirty else "")
    except Exception:
        return "unknown"


def files_to_ship():
    for folder in INCLUDE_DIRS:
        for path in sorted((ROOT / folder).rglob("*")):
            if path.is_file() and "__pycache__" not in path.parts:
                yield path
    for name in INCLUDE_FILES:
        yield ROOT / name


def main():
    version = git_version()
    if version.endswith("-dirty"):
        print("Warning: you have uncommitted changes; the release will not match a commit.")
    out_dir = ROOT / "build"
    out_dir.mkdir(exist_ok=True)
    target = out_dir / f"app-{version}.zip"
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in files_to_ship():
            arcname = path.relative_to(ROOT).as_posix()
            data = path.read_bytes()
            if path.suffix in LINUX_TEXT:
                data = data.replace(b"\r\n", b"\n")
            info = zipfile.ZipInfo(arcname)
            info.compress_type = zipfile.ZIP_DEFLATED
            # Keep scripts executable after unzip on Linux.
            mode = 0o755 if path.suffix == ".sh" else 0o644
            info.external_attr = (0o100000 | mode) << 16
            zf.writestr(info, data)
        zf.writestr("VERSION", version + "\n")
    print(f"Built {target.relative_to(ROOT)} ({target.stat().st_size // 1024} KB), version {version}")
    print(f"Upload:  aws s3 cp {target.relative_to(ROOT).as_posix()} s3://<bucket>/deploy/")


if __name__ == "__main__":
    sys.exit(main())
