# Changelog

## 0.3.1-alpha

- Release-preparation documentation: English-first README, Korean guide, and actual Windows screenshots using a synthetic demo. No application code changes.

- Fix portable project media lookup: resolve relative media paths beside the selected project and support the original demo and legacy app-root-relative paths.
- Save media below the project JSON directory with relative paths; keep external and existing absolute paths.
- No changes to source media, rendering, AI processing or scene/music schema.
- Add tests for relocated projects, the extracted demo, absolute paths and missing media.

## 0.3.0-alpha

- Korean / English interface preference in Tools → Language; takes effect after restart.
- Localized main window, text card and layout dialogs, export controls, interview editor and AI shortening window.
- Canonical project values and AI options remain unchanged across languages. UI localization does not alter speech recognition language or user captions.
- Dark scrollbars in both orientations; hide horizontal scrollbars where all columns fit.
- Adjustable preview size with a smaller default; music pane initial height uses actual widget metrics.
- Added headless localization, persistence and canonical-value tests, plus English guide.
- Media-processing engines remain unchanged. Windows GUI testing for the new version is pending.

## 0.2.0-alpha

- Original mint/charcoal L + play logo, PNG, multi-size Windows ICO and README wordmark.
- Unified dark branded header; direct interview and AI shortening shortcuts.
- Responsive toolbar, fixed footer, independent scroll areas, resizable scene/BGM panes, larger responsive preview.
- Render progress by scene, explicit finishing stages, and protection against closing the main window during export.
- Redesigned interview and AI tool windows with scrollable settings and fixed action rows.
- Keeps media-processing engines, AI prompts and the existing project JSON format unchanged.
- Synthetic regression tests rerun. Live Windows GUI and optional AI processing still need verification.

## 0.1.0-alpha (release candidate)

First general-purpose LocalCut Studio source package.

- Integrates the previous video maker, interview editor, and AI shortening module (4.5).
- Uses generic application branding and optional user-provided caption fonts.
- Keeps the previous scene/music JSON format and legacy migration.
- Separates installation from normal startup; AI components are optional.
- Moves transcript caches outside the source directory and makes runtime Whisper load from the local cache.
- Generalizes the AI cut prompt for interviews and speeches, preserving key ideas and context.
- Removes third-party executable installers and organization-specific resources from the release archive.
- Adds synthetic core/media tests and source-only ignore rules.

Status: the project owner verified earlier Windows installation and export, and the 0.3.1 Windows main window, both tool windows and portable-demo loading. A fresh install, 0.3.1 Windows demo export and live AI test remain to be checked, along with license selection, repository-name availability and public release.
