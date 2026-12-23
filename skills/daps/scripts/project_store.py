"""Local DAPS project state and evidence storage (Python 3.11+, stdlib only)."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path, PureWindowsPath
import re
import stat
import uuid


_DEVICE = re.compile(r"^(?:CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³])(?:\..*)?$", re.I)
_INVALID = re.compile(r'[<>:"|?*\x00-\x1f]')


def root_path(root: str | Path) -> Path:
    """Resolve an existing project directory without creating anything."""
    if not isinstance(root, (str, Path)):
        raise ValueError("项目根目录必须是路径")
    try:
        path = Path(root).resolve(strict=True)
    except (OSError, RuntimeError) as exc:
        raise OSError(f"项目目录无法读取：{root}") from exc
    if not path.is_dir():
        raise ValueError(f"项目根路径不是目录：{root}")
    return path


def relative_name(rel: str) -> str:
    """Validate an uncreated project file name and use forward separators."""
    if not isinstance(rel, str) or not rel or rel != rel.strip():
        raise ValueError("证据路径必须是非空的项目内相对文件路径")
    win = PureWindowsPath(rel)
    if win.drive or win.root or rel.startswith(("/", "\\")):
        raise ValueError(f"证据路径不能是绝对路径或带盘符：{rel}")
    parts = rel.replace("\\", "/").split("/")
    if any(not p or p in (".", "..") for p in parts):
        raise ValueError(f"证据路径包含空段或自引用、上级目录：{rel}")
    if parts[0].casefold() == ".daps":
        raise ValueError("证据不能指向 .daps 状态目录")
    for part in parts:
        device_stem = part.split(".", 1)[0].rstrip(" .")
        if _INVALID.search(part) or part.endswith((" ", ".")) or _DEVICE.fullmatch(device_stem):
            raise ValueError(f"证据路径包含 Windows 歧义名称：{rel}")
    return "/".join(parts)


def evidence_path(root: str | Path, rel: str) -> Path:
    """Return a resolved existing evidence file strictly inside the project."""
    base = root_path(root)
    parts = relative_name(rel).split("/")
    candidate = base.joinpath(*parts)
    try:
        target = candidate.resolve(strict=True)
    except (OSError, RuntimeError) as exc:
        raise OSError(f"证据文件不存在或无法解析：{rel}") from exc
    if not target.is_relative_to(base) or target == base:
        raise ValueError(f"证据链接越出项目目录：{rel}")
    if not target.is_file():
        raise ValueError(f"证据路径不是普通文件：{rel}")
    return target


def fingerprint(root: str | Path, rel: str) -> str:
    """Stream a file's SHA-256 and reject an observed change during the read."""
    path = evidence_path(root, rel)
    digest = hashlib.sha256()
    try:
        path_before = path.stat()
        with path.open("rb") as stream:
            before = os.fstat(stream.fileno())
            if not stat.S_ISREG(before.st_mode):
                raise ValueError(f"证据路径不是普通文件：{rel}")
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
            after = os.fstat(stream.fileno())
            path_after = path.stat()
        resolved_after = evidence_path(root, rel)
        path_final = path.stat()
    except OSError as exc:
        raise OSError(f"读取证据失败：{rel}：{exc}") from exc
    # On Windows, fstat and path.stat can report different creation times for
    # the same newly written file. Compare times within each API, while also
    # checking the path still names the opened file before and after reading.
    handle_fields = ("st_dev", "st_ino", "st_size", "st_mtime_ns", "st_ctime_ns")
    path_fields = ("st_dev", "st_ino", "st_size", "st_mtime_ns")
    identity = ("st_dev", "st_ino")
    if (any(getattr(before, key) != getattr(after, key) for key in handle_fields)
            or any(getattr(path_before, key) != getattr(path_after, key) for key in path_fields)
            or any(getattr(path_after, key) != getattr(path_final, key) for key in path_fields)
            or any(getattr(path_before, key) != getattr(before, key)
                   or getattr(path_after, key) != getattr(after, key)
                   or getattr(path_final, key) != getattr(after, key) for key in identity)):
        raise ValueError(f"读取期间证据文件发生变化：{rel}")
    if resolved_after != path:
        raise ValueError(f"读取期间证据路径发生变化：{rel}")
    return digest.hexdigest()


def _state_dir(base: Path) -> Path:
    directory = base / ".daps"
    if directory.is_symlink():
        raise ValueError(".daps 状态目录不能是符号链接")
    if directory.exists() and not directory.is_dir():
        raise ValueError(".daps 状态路径不是目录")
    if directory.exists() and directory.resolve(strict=True) != directory:
        raise ValueError(".daps 状态目录不能是链接或重定向目录")
    return directory


def _read_file(target: Path) -> dict:
    if target.is_symlink():
        raise ValueError("项目状态文件不能是符号链接")
    try:
        with target.open("r", encoding="utf-8") as stream:
            value = json.load(stream)
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError("项目状态文件不是有效的 UTF-8 JSON") from exc
    if not isinstance(value, dict):
        raise ValueError("项目状态 JSON 必须是对象")
    revision = value.get("revision")
    if type(revision) is not int or revision < 1:
        raise ValueError("项目状态 revision 必须是正整数")
    return value


def read_state(root: str | Path) -> dict:
    """Read .daps/project.json without creating project state."""
    target = _state_dir(root_path(root)) / "project.json"
    try:
        return _read_file(target)
    except FileNotFoundError as exc:
        raise OSError("项目状态不存在：.daps/project.json") from exc


def write_state(root: str | Path, state: dict, expected_revision: int) -> None:
    """Compare revision under a short exclusive lock, then atomically save."""
    if not isinstance(state, dict):
        raise ValueError("待保存的项目状态必须是 JSON 对象")
    if type(expected_revision) is not int or expected_revision < 0:
        raise ValueError("expected_revision 必须是非负整数")
    if type(state.get("revision")) is not int or state["revision"] != expected_revision + 1:
        raise ValueError("新状态 revision 必须比预期版本大 1")
    try:
        payload = (json.dumps(state, ensure_ascii=False, allow_nan=False, indent=2) + "\n").encode("utf-8")
    except (TypeError, ValueError, UnicodeError) as exc:
        raise ValueError("项目状态不能序列化为有效 JSON") from exc
    if json.loads(payload) != state:
        raise ValueError("项目状态包含 JSON 无法原样保存的键或值")
    base = root_path(root)
    directory = _state_dir(base)
    created_dir = False
    try:
        if not directory.exists():
            try:
                directory.mkdir()
                created_dir = True
            except FileExistsError:
                _state_dir(base)
        lock = directory / ".write-lock"
        try:
            handle = lock.open("x", encoding="utf-8")
        except FileExistsError as exc:
            raise ValueError("另一次项目写入仍持有 .daps/.write-lock；请重新读取后重试") from exc
        temp = None
        try:
            lock_id = os.fstat(handle.fileno())
            handle.write(f"pid={os.getpid()}\n")
            handle.flush()
            target = directory / "project.json"
            if target.is_symlink():
                raise ValueError("项目状态文件不能是符号链接")
            if expected_revision == 0:
                if target.exists():
                    raise ValueError("项目状态已存在；初次写入拒绝覆盖")
            else:
                try:
                    current = _read_file(target)
                except FileNotFoundError as exc:
                    raise ValueError("项目状态不存在；无法按既有版本更新") from exc
                if current["revision"] != expected_revision:
                    raise ValueError(f"项目状态版本冲突：当前为 {current['revision']}，预期为 {expected_revision}")
            temp = directory / f".project-{uuid.uuid4().hex}.tmp"
            with temp.open("xb") as stream:
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temp, target)
            temp = None
            if _read_file(target) != state:
                raise OSError("项目状态已替换，但写后回读不一致；请重新读取核对")
        finally:
            if temp is not None:
                temp.unlink(missing_ok=True)
            handle.close()
            try:
                current_lock = lock.stat()
                if current_lock.st_ino == lock_id.st_ino and current_lock.st_dev == lock_id.st_dev:
                    lock.unlink()
            except FileNotFoundError:
                pass
    finally:
        if created_dir:
            try:
                directory.rmdir()
            except OSError:
                pass
