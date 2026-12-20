"""Synthetic smoke tests; no private media, downloaded AI models or network."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from PIL import Image, ImageCms
import maker
import editor
import smart_editor


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class CoreTests(unittest.TestCase):
    def test_project_v2_round_trip(self):
        project = {
            "version": 2, "scenes": [{"path": "sample.png", "kind": "사진", "duration": 3,
              "caption": "sample", "fade": False, "caption_mode": "별도 하단 영역"}],
            "music": [{"path": "sample.wav", "start": 0, "end": 3, "volume": 25, "duck": 15}],
        }
        scenes, music, legacy = maker.migrate(json.loads(json.dumps(project)))
        self.assertEqual(scenes, project["scenes"])
        self.assertEqual(music, project["music"])
        self.assertFalse(legacy)

    def test_project_v1_migration(self):
        project = dict(version=1, selected=["b.jpg", "a.jpg"], folder="photos",
                       middle=["Middle"], midcount=1, ending=["End"], duration=30,
                       title="Intro", subtitle="Sub", music="music.mp3",
                       captions=[[5, 6, "caption", "하단", 42, "white"]])
        scenes, music, legacy = maker.migrate(project)
        self.assertTrue(legacy)
        self.assertEqual([Path(s["path"]).name for s in scenes if s["kind"] == "사진"], ["a.jpg", "b.jpg"])
        self.assertAlmostEqual(sum(s["duration"] for s in scenes), 30)
        self.assertEqual(scenes[1]["timed_captions"][0][2], "caption")
        self.assertEqual(music[0]["end"], 30)

    def test_ai_candidate_selection(self):
        units = [dict(id=i, start=i*10, end=(i+1)*10, text=f"unit {i}") for i in range(5)]
        blocks = [
            dict(first=0,last=0,category="extra",confidence=99,reason="protect first"),
            dict(first=1,last=3,category="repeat",confidence=95,reason="duplicate"),
            dict(first=4,last=4,category="extra",confidence=99,reason="protect last"),
        ]
        removed, keep = smart_editor.select_topics(units, blocks, 50, [True]*3, "균형")
        self.assertEqual(set(removed), {1,2,3})
        self.assertGreaterEqual(sum(b-a for a,b in keep), 17.5)
        # Disabled removal categories are honored.
        removed, keep = smart_editor.select_topics(units, blocks, 50, [False]*3, "균형")
        self.assertEqual(removed, {})
        self.assertEqual(keep, [(0,50)])

    def test_ai_floor_and_exclusion(self):
        units=[dict(id=0,start=0,end=1),dict(id=1,start=1,end=99),dict(id=2,start=99,end=100)]
        block=dict(first=1,last=1,category="exclude",confidence=99,reason="exclude topic")
        removed,keep=smart_editor.select_topics(units,[block],100,[True]*3,"적극적으로")
        self.assertEqual(removed,{})
        self.assertEqual(keep,[(0,100)])

    def test_caption_safety(self):
        scene=dict(kind="사진", caption_mode="별도 하단 영역", caption_size=48)
        layer, band=maker.caption_layer("첫 줄\nSecond line",scene,1920,1080)
        self.assertEqual(layer.mode, "RGBA")
        self.assertGreater(band,0)
        self.assertLess(band,1080)
        card=maker.card_image(dict(title="LocalCut Studio",subtitle="한글 테스트"))
        self.assertEqual(card.size,(1920,1080))


class MediaTests(unittest.TestCase):
    def test_synthetic_media_render_and_audio_processing(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            clip=root/"source.mp4"
            photo=root/"photo.png"
            bgm=root/"music.wav"
            output=root/"combined.mp4"
            Image.new("RGBA",(480,720),(100,180,220,200)).save(photo,icc_profile=ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes())
            maker.run(["-f","lavfi","-i","color=c=teal:s=320x240:r=30","-f","lavfi","-i","sine=frequency=440:sample_rate=48000","-t","1","-c:v","libx264","-pix_fmt","yuv420p","-c:a","aac",clip])
            maker.run(["-f","lavfi","-i","sine=frequency=220:sample_rate=48000","-t","1",bgm])
            originals={p:digest(p) for p in (clip,photo,bgm)}
            scenes=[
                dict(path="",kind="메시지",duration=1,caption="",fade=False,title="LocalCut Studio"),
                dict(path=str(photo),kind="사진",duration=1,caption="한글\nCaption",fade=True,caption_mode="별도 하단 영역",timed_captions=[[0.2,0.6,"Test","상단",40,"white"]]),
                dict(path=str(clip),kind="인터뷰",duration=1,caption="",fade=False),
            ]
            music=[dict(path=str(bgm),start=0,end=3,volume=25,duck=15)]
            maker.render(scenes,music,output,resolution=(1920,1080),crf=19,preset="veryfast")
            dur, audio=maker.probe(output)
            self.assertAlmostEqual(dur,3,delta=.3)
            self.assertTrue(audio)
            # Rendering must refuse to overwrite an existing target.
            before=digest(output)
            with self.assertRaises(ValueError):
                maker.render(scenes,music,output)
            self.assertEqual(digest(output),before)
            edited=root/"audio-edited.mp4"
            old,new=editor.process(clip,edited,-35,.8,.25,1,6,"150%",False)
            self.assertAlmostEqual(old,new,delta=.1)
            self.assertTrue(edited.is_file())
            self.assertTrue(maker.probe(edited)[1])
            for p,hash_value in originals.items():
                self.assertEqual(digest(p),hash_value)


if __name__ == "__main__":
    unittest.main()
