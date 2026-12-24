"""Install the complete DAPS bundle into a DeepSeek Harness project."""
import argparse
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

from release import metadata, tree


def install(project):
    if not project.is_dir():
        raise ValueError("Choose an existing project directory.")
    project = project.resolve()
    files = tree()
    names = sorted(metadata(files)[0])
    root = project / ".dsh" / "skills"
    shared = project / ".agents" / "skills"
    for folder in (root.parent, root, shared.parent, shared):
        if folder.is_symlink():
            raise ValueError(f"Refusing a linked skill directory: {folder}")
    conflicts = [
        str(p) for folder in (root, shared) if folder.is_dir()
        for p in folder.iterdir()
        if p.name.casefold() in {name.casefold() for name in names}
        or p.name.casefold() in {f"{name}.md".casefold() for name in names}
    ]
    if conflicts:
        raise ValueError("Move existing DAPS copies outside the project skill roots first:\n"
                         + "\n".join(conflicts))
    root.mkdir(parents=True, exist_ok=True)
    created = []
    with TemporaryDirectory(prefix=".daps-stage-", dir=root.parent) as temp:
        stage = Path(temp)
        for name, content in files.items():
            path = stage / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
        try:
            for name in names:
                dest = root / name
                dest.mkdir()  # Never replace existing entries, including empty folders.
                created.append(dest)
                shutil.copytree(stage / name, dest, dirs_exist_ok=True)
        except OSError:
            for dest in reversed(created):
                shutil.rmtree(dest)
            raise
    return root, names


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, help="Existing DSH project root")
    args = parser.parse_args()
    try:
        root, names = install(args.project)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")
    print(f"Installed {len(names)} DAPS Skills: {root}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
