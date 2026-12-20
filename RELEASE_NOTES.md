# Draft release: LocalCut Studio v0.3.1-alpha

Your videos. Your AI. Your machine.

LocalCut Studio is a Windows-first desktop tool for assembling photo and video stories, editing interviews, and applying local AI-assisted speech cuts.

## Highlights

- Photos, videos, text cards and per-scene captions
- Multiple background music tracks with interview audio ducking
- FHD, QHD and 4K MP4 export
- Batch silence removal, speed changes, noise reduction and volume adjustment
- Optional local Whisper and Ollama speech shortening (Korean recognition)
- English and Korean user interface
- Portable JSON projects with project-relative media paths

## Getting started

Install Python 3.12, extract the source archive, run SETUP.bat, then START.bat. For optional AI features, install/start Ollama and run INSTALL_AI.bat after basic setup.

## Planned release assets

- Application source ZIP
- LocalCut-Studio-Demo-Project.zip — synthetic demo project and media
- LocalCut-Studio-Demo.mp4 — pre-rendered sample video

## Known limitations

This is an alpha build; review edited outputs. The selected-scene preview is not a real-time composite player. AI recognition is currently configured for Korean, and results may require manual review.

The 0.3.1 Windows interface and portable demo loading have been checked by the project owner. Fresh installation, Windows demo export and live AI processing for this exact version are pending verification. The development environment successfully rendered the synthetic demo and ran the headless tests.

## Publication checklist (remove before publishing release notes)

- [ ] Confirm repository name and account.
- [ ] Obtain owner approval for source license and confirm applicable third-party redistribution terms.
- [ ] Review source for personal paths, private material, organizational assets and credentials.
- [ ] Verify clean Windows installation and demo export.
- [ ] Complete live AI smoke test or retain the explicit untested limitation.
- [ ] Upload source, demo project and sample MP4 as separate release assets.
- [ ] Set the release tag to `v0.3.1-alpha` and mark it as a pre-release.

No public GitHub repository or release has been created by this draft.
