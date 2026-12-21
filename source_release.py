"""Create a source-only release ZIP from an explicit project-file allowlist."""
import argparse
import hashlib
import tempfile
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from localcut import VERSION

# Intentionally not a directory glob: no user media, model, cache, runtime,
# executable, transcript, credentials or settings enter a release by accident.
FILES = """
.gitignore
.github/workflows/windows-build.yml
BUILD_WINDOWS.bat
BUILD_WINDOWS_FULL.bat
CHANGELOG.md
DISTRIBUTION_REVIEW.md
FIRST_RUN.bat
INSTALL_AI.bat
LICENSE
PORTABLE.md
PUBLIC_RELEASE.md
README.md
README_EN.md
README_KO.md
RELEASE_NOTES.md
REPACKAGE_WINDOWS.bat
REPACKAGE_WINDOWS_FULL.bat
SETUP.bat
START.bat
START_LOCALCUT.bat
THIRD_PARTY.md
THIRD_PARTY_CREDITS.md
WINDOWS_BINARY_TERMS.txt
WINDOWS_RUNTIME_TERMS.md
ai_runtime.py
ai_setup.py
ai_worker.py
binary_terms.py
brand.py
collect_notices.py
editor.py
i18n.py
launcher.py
license_review.py
localcut.py
maker.py
native_notices.py
package_release.py
portable_runtime.py
prepare_windows_distribution.py
project_paths.py
release_guard.py
requirements-ai.txt
requirements-build.txt
requirements.txt
smart_editor.py
source_release.py
ui_theme.py
verify_release.py
assets/localcut-icon.png
assets/localcut.ico
assets/localcut-wordmark.png
assets/screenshots/main.webp
assets/screenshots/interview-editor.webp
assets/screenshots/ai-shortening.webp
tests/README.md
tests/test_ai_addon.py
tests/test_binary_terms.py
tests/test_core.py
tests/test_i18n.py
tests/test_license_review.py
tests/test_native_distribution.py
tests/test_notice_collection.py
tests/test_package_release.py
tests/test_portable.py
tests/test_project_paths.py
tests/test_release_guard.py
tests/test_ui.py
tests/test_source_release.py
""".split()


def build(root, output):
    root, output = Path(root).resolve(), Path(output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    target = output / f"LocalCut-Studio-v{VERSION}-Source.zip"
    if target.exists():
        raise FileExistsError(f"Refusing to overwrite {target}")
    for rel in FILES:
        path = root / rel
        if not path.is_file() or any(p.is_symlink() or getattr(p, "is_junction", lambda: False)()
                                     for p in (path, *path.parents)
                                     if p != root and root in p.parents):
            raise ValueError(f"Missing or linked allowlisted source: {rel}")
    with tempfile.NamedTemporaryFile(prefix=".source-release-", suffix=".tmp", dir=output, delete=False) as handle:
        tmp = Path(handle.name)
    try:
        with ZipFile(tmp, "w", ZIP_DEFLATED, compresslevel=9) as z:
            for rel in sorted(FILES):
                z.write(root/rel, "LocalCut-Studio/"+rel)
        with ZipFile(tmp) as z:
            if z.testzip() is not None or set(z.namelist()) != {"LocalCut-Studio/"+p for p in FILES}:
                raise ValueError("Source ZIP verification failed")
        tmp.rename(target)
    finally:
        tmp.unlink(missing_ok=True)
    digest = hashlib.sha256(target.read_bytes()).hexdigest()
    checksum = target.with_suffix(".zip.sha256")
    checksum.write_text(f"{digest}  {target.name}\n", encoding="ascii")
    return target, checksum


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    for item in build(Path(__file__).resolve().parent, args.output):
        print(item)
