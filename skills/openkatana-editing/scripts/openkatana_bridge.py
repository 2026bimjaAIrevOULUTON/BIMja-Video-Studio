"""BIMja's local pass-through to an exact, separately installed OpenKatana engine.

Original BIMja glue; does not bundle or relicense the upstream engine.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

PIN = "b9282bf0740a7df5b5a8862b5e289ef4cd642641"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", type=Path, required=True)
    parser.add_argument("--python", default=sys.executable, help="Engine virtualenv Python")
    parser.add_argument("--workspace", type=Path, required=True)
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("catalog")
    sub.add_parser("doctor")
    call = sub.add_parser("call")
    call.add_argument("tool")
    call.add_argument("--arguments", type=Path, required=True)
    args = parser.parse_args()
    engine, workspace = args.engine.resolve(), args.workspace.resolve()
    try:
        revision = subprocess.check_output(["git", "-C", str(engine), "rev-parse", "HEAD"], text=True).strip()
        if revision != PIN:
            parser.error(f"Expected engine {PIN}; found {revision}. Review upgrades explicitly.")
        if subprocess.check_output(["git", "-C", str(engine), "status", "--porcelain", "--untracked-files=no"], text=True).strip():
            parser.error("Engine has tracked changes; verify them before claiming pinned behavior.")
        if workspace == engine or engine in workspace.parents:
            parser.error("Use a project workspace outside the engine checkout.")
        cmd = [args.python, "-m", "openkatana"]
        if args.action == "doctor":
            cmd += ["doctor"]
        elif args.action == "catalog":
            cmd += ["tools", "--workspace", str(workspace)]
        else:
            argument_file = args.arguments.resolve()
            payload = json.loads(argument_file.read_text(encoding="utf-8"))
            if not isinstance(payload, dict):
                parser.error("Arguments must be a JSON object.")
            cmd += ["call", args.tool, "--arguments", str(argument_file), "--workspace", str(workspace)]
        return subprocess.run(cmd, cwd=engine, check=False).returncode
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"BIMja engine unavailable: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
