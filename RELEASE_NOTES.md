# 0.4.4-alpha — source release and local binary review

No changes to video editing, project format, FFmpeg filters or AI shortening.
The owner tested the 0.4.3 Standard EXE, MP4 output, AI setup and shortening.

- Extract original HACL* copyright/license comments from the SHA-256-verified
  vendored CPython source; fail if expected SHA3/HMAC license headers are absent.
- Add FreeType and Independent JPEG Group product credits; require the actual
  versioned Pillow wheel codec license and record its component list and hash.
- Show the draft Windows binary terms and complete CPython Windows license on
  first normal EXE launch. Explicit user acceptance is local and bound to the
  exact document hashes; declining exits. Source mode does not impose these terms.
- Separate source-only publishing from local native binary review. Source ZIP
  uses an explicit allowlist, and FIRST_RUN.bat sets up and starts the application
  after the user installs Python. No third-party runtime binary is redistributed
  in this ZIP. Source setup performs a strict dependency audit and subsequent
  startup checks that the installed versions still match that report.
- Each binary build gets a new output folder. Validate candidate and review ZIPs
  against the recorded file hashes and archive checksum.

The owner subsequently confirmed that the 0.4.4 Windows build launches and
operates on their PC, including the first-run terms dialog. A clean-machine
test of the source setup and binary distribution has not been recorded.

Public release scope: **source only**. The Standard Windows binary remains a
local review candidate. Do not attach it or a REVIEW ZIP to this release.
A local acceptance UI does not establish Microsoft's redistribution rights.
See [PUBLIC_RELEASE.md](PUBLIC_RELEASE.md).

## Getting started

- Install compatible Python 3.14 x64 from python.org (minimum 3.14.11,
  with OpenSSL 3.5 LTS at least 3.5.10).
- Extract the source ZIP and run FIRST_RUN.bat. Use START.bat afterwards.
- Install FFmpeg separately when prompted. AI is optional and installed locally.
- The source archive includes the MIT license and third-party credits.
- This is alpha software; validate exports and AI edits before use.
