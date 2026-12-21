# Third-party acknowledgments (Windows Standard)

LocalCut Studio's original application source is MIT-licensed. The binary build
contains separately licensed libraries. Full notices for the actual installed
wheel and interpreter are in ThirdPartyNotices; this file is an attribution
supplement, not a replacement for their license texts.

## Fonts and JPEG

This software is based in part on the work of the FreeType Team.
https://freetype.org/

For FreeType, use the FreeType License (FTL), rather than the GPL alternative,
subject to its conditions. The shipped Pillow wheel's notice includes the FTL
and notices for its bundled dependencies.

This software is based in part on the work of the Independent JPEG Group.

JPEG support also uses libjpeg-turbo; its notices are included in the actual
Pillow wheel license. See https://libjpeg-turbo.org/.

## Other acknowledgments

CPython includes formally verified HACL* cryptographic implementations. The
version-matched copyright and MIT permission notices are collected verbatim
from the vendored CPython source files in
ThirdPartyNotices/NativeSources/cpython/Modules/_hacl/.
https://github.com/hacl-star/hacl-star

PyInstaller bundles this application using its bootloader license exception.
The exact installed license and applicable third-party terms live in
ThirdPartyNotices. See https://pyinstaller.org/en/stable/license.html.

For OpenSSL, Tcl/Tk, compression libraries and other dependencies, see
THIRD_PARTY.md and the complete collected notice files. The Windows source-only
distribution does not ship those runtime libraries. The acknowledgments apply
when those dependencies are used.
