# Verification

Run from project root using the same Python environment as the application:

    python -m unittest discover -s tests -v

Tests check legacy/current project formats, AI cut guardrails, captions, photo/video/message export, BGM mixing and ducking, independent noise/gain adjustment, and non-overwrite behavior. Synthetic media is generated in a temporary folder and deleted automatically.

These tests do not launch a desktop GUI, download models, execute Ollama, test Windows batch scripts or test DeepFilterNet. Actual AI judgment and Windows release installation require manual validation.


Brand tests also check the PNG/ICO dimensions and transparency. The Tk desktop smoke test checks the fixed export button at 900×600 and 1280×720 and opens both editing tools. It skips when no desktop display is available; the current 0.2.0 build has not yet passed this desktop test on Windows.

Localization tests check saved independent language preferences, English UI labels,
localized render event display, project JSON preservation and reversible canonical
dropdown choices in both Korean and English. They use a headless Tcl interpreter
without needing a desktop or AI models.
