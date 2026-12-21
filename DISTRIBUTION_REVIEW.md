# Binary distribution review — v0.4.4-alpha

## Scope and decision

One Standard Windows x64 candidate, with optional AI installed locally by the
user. The owner reported successful 0.4.3 EXE launch, export, AI add-on installation and live
AI shortening. 0.4.4 changes the build, notice and launch procedure, not editing,
project formats or the AI engine. The new Windows build still requires testing.

The application source remains MIT. AI libraries, FFmpeg executables, models,
external tools, company fonts and private media are excluded from the binary
distribution. Microsoft app-local CRT DLLs are also excluded in 0.4.4; users
install the supported x64 runtime directly from Microsoft. Exclusion does not
eliminate conditions on Microsoft code linked into other modules.

## Automated review evidence

- Build with CPython 3.14.11 x64 and its OpenSSL 3.5.10 release profile.
  A newer Python release requires updating the version-specific profile, not
  bypassing the security gate. Source-only and AI use retain their existing
  minimum checks.
- PyPI binary wheels, pip check and strict pip-audit; audit and installed
  package versions must agree. Not a fully hash-locked transitive dependency set.
- Collect installed package notices, Windows Python license and supplied Tcl/Tk
  notices, plus exact release source notices under ThirdPartyNotices/NativeSources.
- Download CPython and ten dependency source archives using the SHA-256 values
  recorded by the official release and Windows x64 SPDX SBOM:
  https://www.python.org/downloads/release/python-31411/
  https://www.python.org/ftp/python/3.14.11/python-3.14.11-amd64.exe.spdx.json
  Only selected notice documents are copied; the archives themselves are not
  redistributed, unpacked to disk or executed. The build fails on hash mismatch.
- Identify and omit known app-local Microsoft runtime DLLs, record their hashes,
  refuse their inclusion in the ZIP and supply a non-installing runtime launcher.
- Record actual native-file hashes, Windows file versions and Authenticode status
  where available, and match hashes to local installed Python/Pillow files when
  possible. Unmatched files or unavailable/unknown signatures require manual
  analysis. A locally built unsigned EXE is not a signed release.
- Reject blocked AI/native helper paths, stale recognizable OpenSSL DLLs,
  external media/models/settings and unexpected caches.
- Verify source notice manifests, audit, native hash linkage, ZIP integrity and
  SHA-256; generate a review-only ZIP and full file inventory.

## 0.4.4 additions

- Version-matched HACL* license header collection; require SHA3 and HMAC headers.
- Explicit FreeType License (FTL) selection and IJG attribution in product docs;
  inspect actual Pillow wheel license sections and record their hash and versions.
- Bundled Microsoft linked-code terms draft and exact Windows CPython license
  displayed on first normal frozen launch; hash-bound local acceptance.
  Diagnostic smoke test is limited to a synthetic export, not normal UI use.
- Source-only package: explicit allowlist, no third-party native binaries.
- Fresh output subfolder for each candidate; both ZIPs are cross-verified.
  Hashes are integrity evidence, not developer signatures.

## Remaining review before public binary distribution

| Component | Evidence supplied | Remaining verification |
| --- | --- | --- |
| CPython | Source LICENSE, Doc/license.rst, Windows LICENSE.txt if installed, binary hashes | Verify actual Windows interpreter provenance, HACL* and other embedded-code license completeness |
| OpenSSL, Expat, compression libraries, libffi, mpdecimal | Release-matched source license documents and manifest | Verify actual native and statically linked library versions; applicable security advisories |
| Tcl/Tk | Versioned sources, notice files and vendor paths | Check LibTomMath, zlib and other embedded code, any files not covered |
| Pillow | Installed wheel notices, native hash matches when available | Verify exact wheel build, embedded codecs, required notices and source obligations |
| PyInstaller | Installed notices, application hash | Verify exact bootloader exception and build origin |
| Microsoft | Removed CRT hashes, terms/prerequisite document | Confirm draft agreement against actual applicable Microsoft terms and downstream distribution rights; test without app-local DLLs |

Sources: https://docs.python.org/3.14/license.html ;
https://www.tcl-lang.org/software/tcltk/license.html ;
https://github.com/python-pillow/Pillow ;
https://pyinstaller.org/en/stable/license.html ;
https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files/ ;
https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist ;
https://www.openssl-library.org/policies/releasestrat/

Review the exact archive and its corresponding REVIEW packet, including
NativeSources/manifest.json, windows-runtime-evidence.json, native-inventory.json,
installed-packages.json and dependency-audit.json. Source archive SHA-256 and
local file matching do not independently establish the origin or license of
every native binary. Package audits do not cover all native CVEs, static
dependencies, zero-days or model risks. If any applicable requirement cannot
be established, do not publish that binary; seek qualified advice if needed.

## Optional AI add-on

The existing v042 user-local AI runtime and model caches remain compatible.
No AI runtime is copied into the application directory. AI installation still
uses upstream PyPI wheels, audits Python packages, checks recognizable native
SSL DLLs and tests imports before activation. Previously activated environments
are not continuously audited; use Install/update when appropriate. Ollama
local-only mode is recommended; loopback checks are not a network sandbox.
See https://docs.ollama.com/faq.

## Approval status

PENDING: actual 0.4.4 Windows build and clean-machine test (including accept/decline and direct EXE launch), exact native
provenance/notice and redistribution review, Microsoft linked-code terms,
and release decision. No automatic publication, code signing, legal clearance
or security certification is provided by this packaging process.
