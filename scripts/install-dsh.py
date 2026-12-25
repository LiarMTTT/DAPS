"""Install the complete DAPS bundle into a DeepSeek Harness project."""
import argparse
from pathlib import Path
import shutil
import stat
import sys
from tempfile import TemporaryDirectory

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))  # Python -I omits the script's directory.
from release import metadata, tree

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "daps" / "scripts"))
from art_rules import install as install_art_rule


def _redirected(path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    return stat.S_ISLNK(info.st_mode) or getattr(info, "st_reparse_tag", None) in (0xA000000C, 0xA0000003)


def install(project):
    if not project.is_dir():
        raise ValueError("Choose an existing project directory.")
    project = project.absolute()
    for part in (*reversed(project.parents), project):
        if _redirected(part):
            raise ValueError(f"Refusing a linked project path: {part}")
    files = tree()
    names = sorted(metadata(files)[0])
    root = project / ".dsh" / "skills"
    shared = project / ".agents" / "skills"
    for folder in (root.parent, root, shared.parent, shared):
        if _redirected(folder):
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
            # A DSH project install is the explicit installation action. Write
            # its documented user-global rule before declaring success.
            install_art_rule("dsh")
        except (OSError, ValueError):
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
