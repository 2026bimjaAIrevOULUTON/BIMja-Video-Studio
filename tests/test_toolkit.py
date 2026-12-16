"""Toolkit tests: recipe model, wording checks, sequences, frame-rate conversion and a full render.

They use only synthetic media. Tests skip when the toolkit's Python dependencies or FFmpeg are
missing, so the plugin checks still run on a bare system Python.
"""
import importlib.util
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

HAVE_DEPS = all(importlib.util.find_spec(m) for m in ("pydantic", "PIL", "numpy"))
HAVE_FFMPEG = bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))
HAVE_MCP = importlib.util.find_spec("mcp") is not None

needs_deps = unittest.skipUnless(HAVE_DEPS, "toolkit dependencies not installed (pip install .)")
needs_media = unittest.skipUnless(HAVE_DEPS and HAVE_FFMPEG, "toolkit dependencies or FFmpeg missing")


@needs_deps
class ModelTests(unittest.TestCase):
    def test_placement_maps_source_points_through_reframe(self):
        from bimja_video_studio.presets import canvas, place
        pl = place(1920, 1080, canvas("9:16"), "pad")
        self.assertEqual((pl.width, pl.height), (1080, 608))
        x, y = pl.map(0.5, 0.5)
        self.assertAlmostEqual(x, 540, delta=1)
        self.assertAlmostEqual(y, 960, delta=1)
        crop = place(1920, 1080, canvas("9:16"), "crop", focus=(0.25, 0.5))
        self.assertLessEqual(crop.x, 0)
        self.assertGreaterEqual(crop.x + crop.width, 1080)

    def test_recipe_rejects_unknown_preset_grade_and_fields(self):
        from pydantic import ValidationError
        from bimja_video_studio import recipe
        base = {"timeline": [{"type": "opener", "title": "Review"}]}
        recipe.load(base)
        for bad in ({"presets": ["8:3"]}, {"grade": "teal-orange"}, {"surprise": 1},
                    {"transition": {"type": "spin"}}):
            with self.assertRaises(ValidationError):
                recipe.load({**base, **bad})
        seg = recipe.load({"timeline": [{"type": "sequence", "path": "x", "fps": 6}]}).timeline[0]
        self.assertEqual(seg.retime, "interpolate")

    def test_wording_checks(self):
        from bimja_video_studio.style import lint_text
        found = lint_text({"t": "The big reveal of the podium"}, "client")
        self.assertEqual(found[0]["level"], "error")
        self.assertEqual(lint_text({"t": "Reveal"}, "internal")[0]["level"], "warning")
        self.assertEqual(lint_text({"t": "Revealing pipework"}, "client"), [])
        prot = lint_text({"t": "Project Falcon tower"}, "public", ["falcon"])
        self.assertEqual(prot[0]["rule"], "protected")
        self.assertEqual(prot[0]["level"], "error")
        self.assertNotIn("falcon", json.dumps(prot).lower())

    def test_captions_chunk_to_line_length(self):
        from bimja_video_studio.captions import chunk
        cues = chunk("This view shows the riser zone on level two and the plant deck access route beyond it.",
                     2.0, 6.0, 30)
        self.assertGreater(len(cues), 1)
        self.assertAlmostEqual(cues[0].start, 2.0)
        self.assertAlmostEqual(cues[-1].end, 8.0, delta=0.05)
        for c in cues:
            self.assertTrue(all(len(line) <= 30 for line in c.text.split("\n")))


@needs_deps
class SequenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_finds_navisworks_and_unreal_numbering_with_gaps(self):
        from bimja_video_studio import samples, sequence
        nav = samples.make_sequence(self.tmp / "nav", frames=6, width=64, height=36, skip=[3])
        self.assertEqual(nav["frames"], 5)
        sq = sequence.find(self.tmp / "nav")
        self.assertEqual((sq.first, sq.last, sq.missing), (0, 5, [3]))
        unreal = self.tmp / "unreal"
        samples.make_sequence(unreal, frames=3, width=64, height=36, prefix="Shot.", start=1)
        for f in unreal.iterdir():
            f.rename(f.with_name(f.name.replace("Shot.0000", "Shot.")))
        sq = sequence.find(unreal)
        self.assertEqual(sq.count, 3)
        self.assertEqual(sq.prefix, "Shot.")


@needs_deps
class VoiceTests(unittest.TestCase):
    def test_voice_terms(self):
        from bimja_video_studio import voices
        self.assertEqual(voices.status("en_US-ljspeech-high").use, "commercial")
        self.assertEqual(voices.status("/x/en_US-lessac-medium.onnx").use, "no")
        self.assertEqual(voices.status("en_GB-jenny_dioco-medium").use, "no")
        self.assertEqual(voices.status("de_DE-thorsten-high").use, "unverified")
        self.assertTrue(voices.url_for("en_US-ljspeech-high").endswith("/en/en_US/ljspeech/high/en_US-ljspeech-high"))

    def test_licence_findings_by_audience(self):
        from bimja_video_studio.narration import length_scale, licence_findings
        self.assertEqual(licence_findings("piper", "", "client"), [])
        self.assertEqual(licence_findings("piper", "en_US-lessac-high", "client")[0]["level"], "error")
        self.assertEqual(licence_findings("piper", "en_US-lessac-high", "internal")[0]["level"], "warning")
        self.assertEqual(licence_findings("edge-tts", "", "public")[0]["level"], "error")
        self.assertEqual(licence_findings("edge-tts", "", "internal")[0]["level"], "warning")
        self.assertAlmostEqual(length_scale("+10%"), 1 / 1.1, places=3)
        self.assertEqual(length_scale("+0%"), 1.0)


@needs_media
class MediaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from bimja_video_studio import samples
        cls.tmp = Path(tempfile.mkdtemp())
        samples.make_sequence(cls.tmp / "orbit", frames=12, width=640, height=360)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_retime_modes_reach_target_frame_count(self):
        from bimja_video_studio import ffmpeg, retime
        for mode in retime.MODES:
            res = retime.retime(self.tmp / "orbit", self.tmp / f"rt_{mode}.mp4", 24, mode, source_fps=6)
            meta = ffmpeg.probe(res["video"])
            self.assertAlmostEqual(meta["duration"], 2.0, delta=0.05, msg=mode)
            self.assertEqual(res["frames"], 48, mode)
            self.assertEqual(("warning" in res), mode == "interpolate")

    def test_rife_falls_back_to_ffmpeg_when_not_installed(self):
        from bimja_video_studio import retime
        if retime.rife_binary():
            self.skipTest("RIFE installed")
        res = retime.retime(self.tmp / "orbit", self.tmp / "rt_rife.mp4", 12, "interpolate", 6, engine="rife",
                            quality="fast")
        self.assertEqual(res["engine"], "ffmpeg")
        self.assertTrue(any("RIFE" in n for n in res["notes"]))

    def test_encode_sequence(self):
        from bimja_video_studio import qa, sequence
        from bimja_video_studio.presets import canvas
        res = sequence.encode(self.tmp / "orbit", self.tmp / "enc.mp4", 24, canvas("9:16"), "pad", hold_last=0.5)
        self.assertEqual((res["width"], res["height"]), (1080, 1920))
        self.assertAlmostEqual(res["duration"], 1.0, delta=0.05)
        chk = qa.check(res["video"], 1.0, None)
        self.assertTrue(chk["ok"], chk["problems"])

    def test_full_render_two_presets(self):
        from bimja_video_studio import audio, recipe
        from bimja_video_studio.render import RecipeError, render
        audio.tone_bed(self.tmp / "bed.wav", 8)
        r = {
            "title": "Massing study", "presets": ["16:9", "9:16"], "fps": 24,
            "transition": {"type": "fade", "duration": 0.4},
            "timeline": [
                {"type": "opener", "duration": 1.5, "kicker": "REVIEW", "title": "Massing study"},
                {"type": "sequence", "path": "orbit", "fps": 6, "retime": "blend", "overlays": [
                    {"type": "callout", "target": [0.47, 0.25], "label": "Tower A", "at": 0.2, "duration": 1.4},
                    {"type": "highlight", "box": [0.38, 0.5, 0.64, 0.74], "at": 0.2, "duration": 1.4}]},
                {"type": "end_card", "duration": 1.5, "title": "Next steps", "lines": ["Confirm setback"]}],
            "overlays": [{"type": "lower_third", "title": "Coordination", "at": 1.2, "duration": 1.5}],
            "progress_bar": True,
            "audio": {"music": "bed.wav", "narration": {"lines": [{"text": "Option B massing.", "segment": 1}]}},
            "output": {"name": "t", "x264_preset": "ultrafast"},
        }
        rep = render(recipe.load(r), self.tmp, self.tmp / "out", log=lambda m: None)
        self.assertAlmostEqual(rep["duration"], 4.2, delta=0.01)
        self.assertEqual(len(rep["outputs"]), 2)
        for o in rep["outputs"]:
            self.assertTrue(o["check"]["ok"], o["check"]["problems"])
            self.assertTrue(Path(o["captions"]).read_text().startswith("1\n"))
            self.assertTrue(Path(o["contact_sheet"]).is_file())
        self.assertAlmostEqual(rep["audio"]["output_lufs"], -14, delta=1.0)
        self.assertTrue(any("placeholder" in w for w in rep["warnings"]))
        with self.assertRaises(RecipeError):
            bad = dict(r, timeline=[{"type": "opener", "title": "The big reveal"}])
            render(recipe.load(bad), self.tmp, self.tmp / "out2", log=lambda m: None)

    def test_piper_narration(self):
        """Real voice end to end. Runs when piper and the default voice are installed
        (`pip install piper-tts` and `bvs voices download`), as in CI."""
        from bimja_video_studio import narration, recipe, voices
        from bimja_video_studio.render import render
        try:
            voices.resolve("")
        except FileNotFoundError:
            self.skipTest("default Piper voice not downloaded")
        if not narration.providers()["piper"]["available"]:
            self.skipTest("piper not installed")
        r = {
            "title": "Voice check", "presets": ["16:9"], "fps": 24,
            "timeline": [{"type": "sequence", "path": "orbit", "fps": 6, "retime": "repeat"},
                         {"type": "end_card", "duration": 2.5, "title": "Next steps"}],
            "audio": {"narration": {"provider": "piper", "lines": [
                {"text": "Option B places two towers on a six metre podium.", "at": 0.2}]}},
            "output": {"name": "voice", "x264_preset": "ultrafast"},
        }
        rep = render(recipe.load(r), self.tmp, self.tmp / "voice", log=lambda m: None)
        line = rep["narration"][0]
        self.assertEqual((line["provider"], line["real"]), ("piper", True))
        self.assertGreater(line["duration"], 1.5)
        self.assertFalse(any("placeholder" in w for w in rep["warnings"]))
        chk = rep["outputs"][0]["check"]
        self.assertTrue(chk["ok"], chk["problems"])
        self.assertAlmostEqual(rep["audio"]["output_lufs"], -14, delta=1.0)


@unittest.skipUnless(HAVE_DEPS and HAVE_MCP, "MCP SDK not installed")
class ServerTests(unittest.TestCase):
    def test_paths_stay_inside_workspace(self):
        tmp = Path(tempfile.mkdtemp())
        old = os.environ.get("BVS_WORKSPACE")
        os.environ["BVS_WORKSPACE"] = str(tmp)
        try:
            from bimja_video_studio import server
            self.assertEqual(server.inside("a/b"), (tmp / "a/b").resolve())
            for bad in ("/etc/passwd", "../outside", "a/../../x"):
                with self.assertRaises(ValueError):
                    server.inside(bad)
            self.assertIn("error", server.inspect_sequence("/etc"))
        finally:
            if old is None:
                os.environ.pop("BVS_WORKSPACE", None)
            else:
                os.environ["BVS_WORKSPACE"] = old
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
