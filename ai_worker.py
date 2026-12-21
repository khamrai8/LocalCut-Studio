"""User-local speech worker. Never import this module from the EXE."""
import importlib.metadata
import importlib.util
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import wave


def check(guard_path):
    spec = importlib.util.spec_from_file_location("localcut_release_guard", guard_path)
    guard = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(guard)
    info = guard.validate_python()
    # Scan locally installed native crypto libraries before importing AI modules.
    versions = {}
    for p in Path(sys.prefix).rglob("*.dll"):
        found = guard.native_ssl_versions(p)
        if found:
            versions[p.name] = found
    import av
    import faster_whisper
    import ctranslate2
    import onnxruntime
    info.update(packages={name: importlib.metadata.version(name) for name in
               ("av", "faster-whisper", "ctranslate2", "onnxruntime")},
                ffmpeg_version=getattr(av, "ffmpeg_version_info", None), native_ssl=versions)
    # Retain actual package versions in the local marker. No legal clearance implied.
    return info


def split_units(segments):
    units = []
    for seg in segments:
        chunk = []
        def flush():
            if chunk:
                units.append(dict(id=len(units), start=round(chunk[0].start, 3),
                                  end=round(chunk[-1].end, 3), text="".join(w.word for w in chunk), kind="발언"))
                chunk.clear()
        for w in seg.words or []:
            chunk.append(w)
            if re.search(r"[.!?。！？]\s*$", w.word):
                flush()
        flush()
        if not seg.words and seg.text.strip():
            units.append(dict(id=len(units), start=seg.start, end=seg.end, text=seg.text, kind="발언"))
    if not units:
        raise ValueError("No recognized speech.")
    return units


def main(argv):
    action, result, guard_path, *args = argv
    details = check(guard_path)
    if action == "check":
        return details
    from faster_whisper import WhisperModel
    model = WhisperModel("small", device="cpu", compute_type="int8", cpu_threads=4,
                         local_files_only=action != "prepare")
    if action == "prepare":
        return {"ready": True}
    if action != "transcribe" or len(args) != 3:
        raise ValueError("Invalid worker request")
    source, seconds, ffmpeg = args
    source, ffmpeg = Path(source), Path(ffmpeg)
    seconds = float(seconds)
    if not source.is_file() or not ffmpeg.is_file() or not math.isfinite(seconds) or seconds <= 0:
        raise ValueError("Invalid local media or FFmpeg")
    # Decode through the separately installed FFmpeg, not the PyAV media decoder.
    # Only local file/pipe protocols are allowed; worker receives plain audio samples.
    with tempfile.TemporaryDirectory(prefix="localcut-audio-") as d:
        audio_file = Path(d) / "audio.wav"
        p = subprocess.run([str(ffmpeg), "-nostdin", "-hide_banner", "-loglevel", "error",
                            "-protocol_whitelist", "file,pipe", "-i", str(source), "-vn",
                            "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(audio_file)],
                           capture_output=True, timeout=max(120, min(7200, int(seconds * 4 + 60))),
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if p.returncode:
            raise RuntimeError(p.stderr.decode("utf-8", "replace")[-1500:])
        import numpy as np
        with wave.open(str(audio_file), "rb") as wav:
            if (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) != (1, 2, 16000):
                raise ValueError("Unexpected PCM format")
            audio = np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2").astype(np.float32) / 32768
        segments, _ = model.transcribe(audio, language="ko", word_timestamps=True, vad_filter=False, beam_size=5)
        return split_units(segments)


if __name__ == "__main__":
    output = Path(sys.argv[2])
    output.write_text(json.dumps(main(sys.argv[1:]), ensure_ascii=False, allow_nan=False), encoding="utf-8")
