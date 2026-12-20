"""Project-local media paths and backward-compatible legacy lookup."""
from copy import deepcopy
from pathlib import Path, PureWindowsPath
from localcut import ROOT


def _absolute_or_foreign(raw):
    """Keep native absolute paths and foreign Windows drive/UNC paths intact."""
    path=Path(raw)
    return path.is_absolute() or PureWindowsPath(raw).is_absolute()


def resolve_media_path(raw, project_file, app_dir=ROOT):
    """Resolve a stored relative path without guessing by filename or searching disks.

    Prefer the directory of the opened project, then the old exported
    'demo/media/...' convention, then the legacy application/CWD convention.
    Absolute paths are unchanged, including unresolved foreign-platform paths.
    """
    if not isinstance(raw,str) or not raw:
        raise ValueError("Invalid or empty media path")
    if _absolute_or_foreign(raw):
        return raw
    base=Path(project_file).resolve().parent
    # JSON portable paths can use either separator.
    rel=Path(raw.replace("\\","/"))
    candidates=[base/rel]
    if len(rel.parts)>2 and tuple(x.casefold() for x in rel.parts[:2])==('demo','media'):
        # Earlier official demo stored paths from the app root. It remains
        # portable even if the extracted demo folder has been renamed.
        candidates.append(base.joinpath(*rel.parts[1:]))
    if len(rel.parts)>1 and rel.parts[0].casefold()==base.name.casefold():
        candidates.append(base.parent/rel)
    candidates.extend([Path(app_dir).resolve()/rel,Path.cwd()/rel])
    for candidate in candidates:
        if candidate.is_file():
            return str(candidate.resolve())
    # Keep a deterministic missing path instead of leaving it CWD-dependent.
    return str(candidates[0].resolve())


def resolve_project_media(scenes,music,project_file,app_dir=ROOT):
    """Return independent scene/music copies with selected media resolved."""
    scenes,music=deepcopy(scenes),deepcopy(music)
    for item in scenes+music:
        if item.get("kind")=="메시지":
            continue
        item["path"]=resolve_media_path(item["path"],project_file,app_dir)
    return scenes,music


def portable_project_data(scenes,music,project_file):
    """Save media under the JSON folder as relative paths; leave external files absolute.

    All paths are copied. Never move, rename, or write media; missing paths stay
    represented without silently relinking unrelated files.
    """
    base=Path(project_file).resolve().parent
    scenes,music=deepcopy(scenes),deepcopy(music)
    for item in scenes+music:
        if item.get("kind")=="메시지":
            continue
        raw=item["path"]
        # Cross-platform device paths cannot be reliably rewritten here.
        if PureWindowsPath(raw).is_absolute() and not Path(raw).is_absolute():
            continue
        path=Path(raw).resolve()
        try:
            item["path"]=path.relative_to(base).as_posix()
        except ValueError:
            item["path"]=str(path)
    return dict(version=2,scenes=scenes,music=music)
