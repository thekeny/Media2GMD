import argparse
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory


ROOT_DIR = Path(__file__).resolve().parents[1]
BRANCH = "master"
WORKFLOW = "build-windows.yml"
ARTIFACT = "Media2GMD-windows-x64"


def gh(*args):
    result = subprocess.run(
        ["gh", *args], cwd=ROOT_DIR, check=True,
        stdout=subprocess.PIPE, encoding="utf-8",
    )
    return result.stdout.strip()


def publish(tag, notes):
    repo = "repos/{owner}/{repo}"
    commit = gh("api", f"{repo}/branches/{BRANCH}", "--jq", ".commit.sha")
    run_id = gh(
        "run", "list", "--workflow", WORKFLOW, "--branch", BRANCH,
        "--commit", commit, "--event", "push", "--status", "success",
        "--limit", "1", "--json", "databaseId", "--jq", ".[].databaseId",
    )
    if not run_id:
        raise ValueError(
            f"No successful Windows build for {BRANCH} ({commit})."
        )

    existing_tag = gh(
        "api", f"{repo}/git/matching-refs/tags/{tag}",
        "--jq", f'.[] | select(.ref == "refs/tags/{tag}") | .ref',
    )
    if existing_tag:
        raise ValueError(f"Tag {tag} already exists. Choose a new version.")

    with TemporaryDirectory(prefix="media2gmd-release-") as temp_dir:
        gh("run", "download", run_id, "--name", ARTIFACT, "--dir", temp_dir)
        exe = Path(temp_dir) / "Media2GMD.exe"
        if not exe.is_file() or exe.stat().st_size == 0:
            raise ValueError(f"Build {run_id} has no usable {exe.name}.")

        return gh(
            "release", "create", tag, str(exe), "--target", commit,
            "--title", tag, "--notes-file", str(notes),
        )


def main():
    parser = argparse.ArgumentParser(
        description="Publish the current master build as a GitHub Release.",
    )
    parser.add_argument("version", help="Release version, e.g. 1.2.3")
    parser.add_argument("notes", type=Path, help="Release notes Markdown file")
    args = parser.parse_args()

    version = args.version.removeprefix("v")
    number = r"(?:0|[1-9][0-9]*)"
    if not re.fullmatch(rf"{number}\.{number}\.{number}", version):
        parser.error("version must be in X.Y.Z or vX.Y.Z format")

    notes = args.notes.resolve()
    if not notes.is_file():
        parser.error(f"release notes file not found: {notes}")

    try:
        print(publish(f"v{version}", notes))
    except subprocess.CalledProcessError as exc:
        return exc.returncode
    except FileNotFoundError as exc:
        print(f"Error: install GitHub CLI (gh): {exc}", file=sys.stderr)
        return 1
    except (OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
