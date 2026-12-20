import json
import shutil
import tempfile
import unittest
from pathlib import Path
from project_paths import resolve_media_path, resolve_project_media, portable_project_data

class ProjectPathTests(unittest.TestCase):
    def test_demo_loaded_outside_install_folder(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);app=root/"app";app.mkdir()
            project=root/"Desktop"/"demo"/"demo-project.json"
            project.parent.mkdir(parents=True)
            actual=project.parent/"media"/"test.png";actual.parent.mkdir();actual.write_bytes(b"sample")
            data=[{"kind":"사진","path":"demo/media/test.png","caption":"사진"}]
            tracks=[{"path":"demo/media/test.png"}]
            scenes,music=resolve_project_media(data,tracks,project,app)
            self.assertEqual(Path(scenes[0]["path"]),actual)
            self.assertEqual(Path(music[0]["path"]),actual)
            self.assertEqual(data[0]["path"],"demo/media/test.png")
            self.assertEqual(scenes[0]["caption"],"사진")
            # Legacy paths are found beside the selected project even if there
            # is another demo with the same name under the installation.
            duplicate=app/"demo"/"media"/"test.png"
            duplicate.parent.mkdir(parents=True);duplicate.write_bytes(b"different")
            self.assertEqual(Path(resolve_media_path("demo/media/test.png",project,app)),actual)
            renamed=project.parent.parent/"renamed-demo";project.parent.rename(renamed)
            self.assertEqual(Path(resolve_media_path("demo/media/test.png",renamed/project.name,app)),renamed/"media"/"test.png")

    def test_project_local_and_application_relative(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);app=root/"app";app.mkdir();project=root/"project"/"movie.json";project.parent.mkdir()
            old=app/"legacy.wav";old.write_bytes(b"music")
            asset=project.parent/"local.png";asset.write_bytes(b"photo")
            self.assertEqual(Path(resolve_media_path("local.png",project,app)),asset)
            self.assertEqual(Path(resolve_media_path("legacy.wav",project,app)),old)
            self.assertEqual(resolve_media_path(str(old),project,app),str(old))
            self.assertEqual(resolve_media_path(r"Z:\notfound\file.png",project,app),r"Z:\notfound\file.png")

    def test_portable_save_and_move(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);folder=root/"movie";folder.mkdir()
            photo=folder/"media"/"photo.png";photo.parent.mkdir();photo.write_bytes(b"photo")
            external=root/"other.m4a";external.write_bytes(b"music")
            scenes=[{"kind":"사진","path":str(photo),"caption":"My caption"},{"kind":"메시지","path":"","title":"Intro"}]
            music=[{"path":str(external)}]
            project=folder/"movie.json"
            data=portable_project_data(scenes,music,project)
            self.assertEqual(data["scenes"][0]["path"],"media/photo.png")
            self.assertEqual(data["music"][0]["path"],str(external))
            self.assertEqual(scenes[0]["path"],str(photo))
            self.assertEqual(data["scenes"][1]["path"],"")
            project.write_text(json.dumps(data))
            moved=root/"moved";shutil.move(str(folder),str(moved))
            new_project=moved/"movie.json";loaded=json.loads(new_project.read_text())
            sc,mu=resolve_project_media(loaded["scenes"],loaded["music"],new_project,root)
            self.assertTrue(Path(sc[0]["path"]).is_file())
            self.assertEqual(Path(sc[0]["path"]),moved/"media"/"photo.png")
            self.assertEqual(sc[0]["caption"],"My caption")
            self.assertEqual(mu[0]["path"],str(external))

    def test_missing_path_is_not_silently_matched_by_filename(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);project=root/"movie.json"
            (root/"same.png").write_bytes(b"unrelated")
            actual=resolve_media_path("missing/same.png",project,root)
            self.assertEqual(Path(actual),root/"missing"/"same.png")
            self.assertFalse(Path(actual).exists())

if __name__=="__main__":unittest.main()
