"""Exercise the local finishing CLI with synthetic pictures and distinct audio tones."""
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib

SCRIPT = Path(__file__).resolve().parents[1] / "skills/bimja-reel-studio/scripts/finish.py"


def ffmpeg(*args):
    return subprocess.check_output(["ffmpeg", "-nostdin", "-v", "error", *args], timeout=30)


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "requires FFmpeg and ffprobe")
class FinishTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.out = self.root / "new job"
        self.film = self.out / "film.mp4"
        source = self.root / "source clip.mp4"
        # Only frames 12 through 35 are grey. An off-by-one trim leaves a white frame.
        ffmpeg("-f", "lavfi", "-i", "color=white:s=160x90:r=24:d=2,"
               "drawbox=color=0x555555:t=fill:enable='between(n,12,35)'",
               "-f", "lavfi", "-i", "sine=frequency=220:duration=2",
               "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", source)
        self.command = [sys.executable, SCRIPT, source, "--out", self.out]

    def finish(self, *args):
        result = subprocess.run([*self.command, *args], capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        report = json.loads((self.out / "verification.json").read_text())
        self.assertEqual(report["sha256"], hashlib.sha256(self.film.read_bytes()).hexdigest())
        self.assertTrue((self.out / "contact.png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))
        return report

    def test_trim_pad_captions_and_replace_audio(self):
        voice = self.root / "voice.wav"
        ffmpeg("-f", "lavfi", "-i", "sine=frequency=880:duration=1", voice)
        captions = self.root / "review's captions.srt"
        captions.write_text("1\n00:00:00,100 --> 00:00:00,900\nBIMja\n\n", encoding="utf-8")
        report = self.finish("--start", "0.5", "--duration", "1", "--size", "180x320",
                             "--captions", captions, "--audio", voice)
        self.assertEqual((report["width"], report["height"], report["frames"]), (180, 320, 24))
        self.assertEqual(Fraction(report["fps"]), 24)
        self.assertTrue(report["audio"])

        pixels = ffmpeg("-i", self.film, "-an", "-pix_fmt", "gray", "-f", "rawvideo", "-")
        frame = 180 * 320
        self.assertEqual(len(pixels), 24 * frame)
        for i in (0, 23):
            image = pixels[i * frame:(i + 1) * frame]
            self.assertLess(max(image[:180 * 80]), 20)  # black upper padding
            self.assertTrue(65 < image[160 * 180 + 90] < 105)
            self.assertLess(max(image), 120)  # outside the cue
        self.assertGreater(max(pixels[12 * frame:13 * frame]), 180)  # burned into picture

        pcm = ffmpeg("-i", self.film, "-vn", "-ac", "1", "-ar", "8000", "-f", "s16le", "-")
        # Measure the middle half-second to avoid AAC startup and end padding.
        samples = struct.unpack("<4000h", pcm[4000:12000])

        def amplitude(hz):
            angle = 2 * math.pi * hz / 8000
            real = sum(x * math.cos(i * angle) for i, x in enumerate(samples))
            imag = sum(x * math.sin(i * angle) for i, x in enumerate(samples))
            return math.hypot(real, imag) / len(samples)

        self.assertGreater(amplitude(880), 100)
        self.assertLess(amplitude(220), amplitude(880) * 0.01)

    def test_keep_audio_and_measure_levels(self):
        report = self.finish("--keep-audio", "--lufs", "-18")
        self.assertTrue(report["audio"])
        self.assertEqual(report["frames"], 48)
        self.assertAlmostEqual(float(report["integratedLUFS"]), -18, delta=1)
        self.assertLess(float(report["truePeakDBTP"]), 0)

    def test_manifest_order_fractional_rate_and_integrity(self):
        def chunk(kind, data):
            return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

        manifest = {"schema": "bimja-render-manifest@1", "sourceRevision": "test-fixture",
                    "sourceGitSha": None, "provenanceLimitations": ["Synthetic test data."],
                    "contentKind": "illustrative-graphics", "renderer": "deterministic-html",
                    "rendererVersion": "fixture-1", "seed": 1, "width": 96, "height": 64,
                    "fps": 30000 / 1001, "fpsNumerator": 30000, "fpsDenominator": 1001,
                    "frameCount": 3, "frames": []}
        for i, name in enumerate(("third.png", "first.png", "second.png")):
            pixels = (bytes([0]) + bytes([45 + 80 * i]) * 96) * 64
            header = struct.pack(">IIBBBBB", 96, 64, 8, 0, 0, 0, 0)
            png = (bytes.fromhex("89504e470d0a1a0a") + chunk(b"IHDR", header)
                   + chunk(b"IDAT", zlib.compress(pixels)) + chunk(b"IEND", b""))
            (self.root / name).write_bytes(png)
            manifest["frames"].append({"index": i, "image": name,
                                       "sha256": "sha256:" + hashlib.sha256(png).hexdigest(),
                                       "snapshotHash": "sha256:" + hashlib.sha256(pixels).hexdigest()})
        source = self.root / "render-manifest.json"
        source.write_text(json.dumps(manifest), encoding="utf-8")
        self.command[2] = source
        report = self.finish()
        self.assertEqual(report["frames"], 3)
        self.assertEqual(Fraction(report["fps"]), Fraction(30000, 1001))
        gray = ffmpeg("-i", self.film, "-pix_fmt", "gray", "-f", "rawvideo", "-")
        for value, expected in zip(gray[::96 * 64], (45, 125, 205), strict=True):
            self.assertAlmostEqual(value, expected, delta=4)

        (self.root / "first.png").write_bytes(b"altered")
        bad = self.root / "bad"
        run = subprocess.run([*self.command[:-1], bad], capture_output=True, timeout=30)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn(b"SHA256 mismatch", run.stderr)
        self.assertFalse((bad / "film.mp4").exists())

    def test_default_silence_and_no_overwrite(self):
        report = self.finish()
        self.assertFalse(report["audio"])
        streams = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "a",
                                           "-show_entries", "stream=index", "-of", "csv", self.film])
        self.assertEqual(streams, b"")
        retry = subprocess.run([*self.command, "--keep-audio"], capture_output=True, timeout=30)
        self.assertNotEqual(retry.returncode, 0)
        self.assertEqual(report["sha256"], hashlib.sha256(self.film.read_bytes()).hexdigest())


if __name__ == "__main__":
    unittest.main()
