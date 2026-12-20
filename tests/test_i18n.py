"""Headless locale tests. Locale does not change media or project enum values."""
import json
from pathlib import Path
import tempfile
import tkinter as tk
import unittest
from unittest.mock import patch

import i18n
import maker


class LanguageTests(unittest.TestCase):
    def test_preferences_are_separate_and_remembered(self):
        with tempfile.TemporaryDirectory() as td:
            prefs=Path(td)/"settings.json"
            self.assertEqual(i18n.load_language(prefs),"ko")
            prefs.write_text(json.dumps({"other_setting":42}),encoding="utf-8")
            i18n.save_language("en",prefs)
            self.assertEqual(i18n.load_language(prefs),"en")
            self.assertEqual(json.loads(prefs.read_text())["other_setting"],42)
            i18n.save_language("ko",prefs)
            self.assertEqual(i18n.load_language(prefs),"ko")
            with self.assertRaises(ValueError):i18n.save_language("xx",prefs)
            prefs.write_text("not json",encoding="utf-8")
            self.assertEqual(i18n.load_language(prefs),"ko")

    def test_ui_labels_and_render_events(self):
        with patch.object(i18n,"LANGUAGE","en"):
            self.assertEqual(i18n.tr("사진"),"Photo")
            self.assertEqual(i18n.tr("도구"),"Tools")
            self.assertEqual(i18n.tr("장면 {scenes}개 · BGM {music}곡 · {minutes:02}:{seconds:02}",scenes=51,music=2,minutes=11,seconds=40),"51 scenes · 2 music tracks · 11:40")
            self.assertEqual(i18n.event_text("장면 13/51 변환 중"),"Rendering scene 13/51")
            self.assertEqual(i18n.event_text("BGM 믹싱 중"),"Mixing music")
            self.assertEqual(i18n.event_text("파일 없음: C:/Media/사진.jpg"),"Missing file: C:/Media/사진.jpg")
        with patch.object(i18n,"LANGUAGE","ko"):
            self.assertEqual(i18n.tr("사진"),"사진")
            self.assertEqual(i18n.event_text("장면 13/51 변환 중"),"장면 13/51 변환 중")

    def test_combobox_values_keep_canonical_keys(self):
        # A Tcl interpreter suffices, without a Tk display.
        root=tk.Tcl()
        for language in ("en","ko"):
            with patch.object(i18n,"LANGUAGE",language):
                for items in [
                    ("기존 오버레이","별도 하단 영역"),
                    ("상단","중앙","하단"),
                    ("표준 (CRF 19)","최고화질 (CRF 14)"),
                    ("끄기","약하게","보통","강하게"),
                    ("원본 유지","125%","자동 평준화"),
                    ("기존 FFmpeg","AI 일반","AI 강력","복합"),
                    ("약하게","균형","적극적으로"),
                ]:
                    choice=i18n.Choice(root,items,items[0])
                    self.assertEqual(choice.get(),items[0])
                    for raw,label in zip(items,choice.display):
                        choice.var.set(label)
                        self.assertEqual(choice.get(),raw)
                        choice.set(raw)
                        self.assertEqual(choice.var.get(),label)

    def test_project_values_and_user_captions_unchanged(self):
        data={"version":2,"scenes":[{"path":"사진.png","kind":"사진","duration":3,"caption":"사진","fade":False,"caption_mode":"별도 하단 영역","caption_position":"하단"}],"music":[]}
        baseline=json.dumps(data,ensure_ascii=False)
        for language in ("en","ko"):
            with patch.object(i18n,"LANGUAGE",language):
                scenes,music,legacy=maker.migrate(json.loads(baseline))
                self.assertFalse(legacy)
                self.assertEqual(json.dumps(dict(version=2,scenes=scenes,music=music),ensure_ascii=False),baseline)
                self.assertEqual(scenes[0]["caption"],"사진")


if __name__=="__main__":
    unittest.main()
