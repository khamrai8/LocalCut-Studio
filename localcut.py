"""Shared paths and application metadata for LocalCut Studio."""
import os
import shutil
from pathlib import Path

NAME = "LocalCut Studio"
VERSION = "0.3.1-alpha"
ROOT = Path(__file__).resolve().parent


def ffmpeg_path():
    """Use an explicitly configured FFmpeg, the official Python helper, or PATH."""
    custom = os.environ.get("LOCALCUT_FFMPEG")
    if custom:
        found = shutil.which(custom)
        if found:
            return found
        raise RuntimeError("LOCALCUT_FFMPEG does not point to an executable.")
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except (ImportError, RuntimeError):
        found = shutil.which("ffmpeg")
        if found:
            return found
        raise RuntimeError("FFmpeg not found. Run SETUP.bat or install FFmpeg.")


def caption_font():
    """Use a user-supplied caption font or a locally installed Korean-capable font."""
    configured = os.environ.get("LOCALCUT_FONT")
    if configured:
        path = Path(configured).expanduser()
        if path.is_file():
            return str(path)
        raise RuntimeError("LOCALCUT_FONT 경로의 글꼴 파일을 찾을 수 없습니다.")
    windows = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    for path in (
        ROOT / "fonts" / "caption.ttf",
        ROOT / "fonts" / "caption.otf",
        windows / "malgun.ttf",
        Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"),
        Path("/usr/share/fonts/truetype/nanum/NanumGothic.ttf"),
        Path("/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"),
    ):
        if path.is_file():
            return str(path)
    raise RuntimeError("한글 지원 글꼴을 설치하거나 fonts/caption.ttf에 복사하세요.")


def cache_dir():
    """Keep speech transcripts outside the source tree by default."""
    base = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local"))) if os.name == "nt" else Path(os.environ.get("XDG_CACHE_HOME", str(Path.home() / ".cache")))
    return base / "LocalCut-Studio" / "ai_cache"
