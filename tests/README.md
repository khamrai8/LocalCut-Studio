# Verification

With a separately installed FFmpeg, pillow and Korean-capable font:

    python -m unittest discover -s tests -v

Tests exercise project migration/path resolution, synthetic MP4 creation, actual
FFmpeg audio processing and non-overwrite, captions, localization, AI cut logic,
local worker transcript format, mocked add-on install/rollback, offline settings,
cloud-model/redirect rejection, native SSL and audit gates, release inventory
and archive checks. Tests are offline; they do not install models or run Ollama.
Two desktop tests skip without Tk display. Windows build, exact package audit
results, setup UI and actual live speech/model execution must be tested separately.

0.4.4 adds hermetic tests for HACL* header extraction, Pillow codec credits,
terms hash acceptance, source release allowlist/audit and paired ZIP checks.
The actual Windows binary terms screen and CPython source download must still
be checked on Windows.
