import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import zlib

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/verify_render_manifest.py"
spec = importlib.util.spec_from_file_location("verify_render_manifest", SCRIPT)
validator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validator)


def png(width=2, height=2):
    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))
    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    pixels = (b"\x00" + b"\x88\x44\x22" * width) * height
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(pixels)) + chunk(b"IEND", b"")


class ManifestTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.bytes = png()
        (self.root / "frame_000000.png").write_bytes(self.bytes)
        self.manifest = {"schema": "bimja-render-manifest@1", "sourceRevision": 0,
                         "sourceGitSha": "a" * 40, "contentKind": "bimja-model",
                         "renderer": "webgl-reference", "rendererVersion": "0.187.0",
                         "width": 2, "height": 2, "seed": 1743, "fps": 30,
                         "frameCount": 1, "frames": [{"index": 0, "image": "frame_000000.png",
                         "sha256": "sha256:" + hashlib.sha256(self.bytes).hexdigest(),
                         "snapshotHash": "sha256:" + "b" * 64}]}

    def check_invalid(self, manifest=None):
        result = validator.verify(manifest or self.manifest, self.root)
        self.assertFalse(result["valid"], result)
        self.assertTrue(result["errors"])
        return result

    def test_valid_and_cli(self):
        result = validator.verify(self.manifest, self.root)
        self.assertTrue(result["valid"], result)
        self.assertEqual(result["checkedFrames"], 1)
        self.assertIn("does not verify", result["verificationScope"])
        p = self.root / "render-manifest.json"
        p.write_text(json.dumps(self.manifest))
        run = subprocess.run([sys.executable, str(SCRIPT), str(p)], capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertTrue(json.loads(run.stdout)["valid"])

    def test_missing_and_hash_mismatch(self):
        (self.root / "frame_000000.png").unlink()
        self.check_invalid()
        (self.root / "frame_000000.png").write_bytes(png(1, 1))
        self.check_invalid()

    def test_crc_and_truncation_with_correct_sha(self):
        for data in (self.bytes[:-3], self.bytes[:29] + bytes([self.bytes[29] ^ 1]) + self.bytes[30:], self.bytes + b"extra"):
            with self.subTest(length=len(data)):
                (self.root / "frame_000000.png").write_bytes(data)
                self.manifest["frames"][0]["sha256"] = "sha256:" + hashlib.sha256(data).hexdigest()
                self.check_invalid()

    def test_discontinuity_and_count(self):
        self.manifest["frames"][0]["index"] = 1
        self.check_invalid()
        self.manifest["frames"][0]["index"] = 0
        self.manifest["frameCount"] = 2
        self.check_invalid()

    def test_duplicate_paths_and_identical_held_frames(self):
        second = copy.deepcopy(self.manifest["frames"][0])
        second["index"] = 1
        self.manifest["frameCount"] = 2
        self.manifest["frames"].append(second)
        self.assertIn("duplicates", " ".join(self.check_invalid()["errors"]))
        (self.root / "alias.png").symlink_to(self.root / "frame_000000.png")
        second["image"] = "alias.png"
        self.assertIn("duplicates", " ".join(self.check_invalid()["errors"]))
        (self.root / "frame_000001.png").write_bytes(self.bytes)
        second["image"] = "frame_000001.png"
        result = validator.verify(self.manifest, self.root)
        self.assertTrue(result["valid"], result)
        self.assertEqual(result["checkedFrames"], 2)

    def test_fractional_fps_contract(self):
        self.manifest.update(fps=30000 / 1001, fpsNumerator=30000, fpsDenominator=1001)
        self.assertTrue(validator.verify(self.manifest, self.root)["valid"])
        for field, value in (("fps", 30), ("fpsNumerator", None),
                             ("fpsDenominator", 0), ("fpsNumerator", True)):
            m = copy.deepcopy(self.manifest)
            m[field] = value
            self.check_invalid(m)
        for field in ("fpsNumerator", "fpsDenominator"):
            m = copy.deepcopy(self.manifest)
            del m[field]
            self.check_invalid(m)

    def test_pixel_limit_before_decode_and_cli_override(self):
        self.assertFalse(validator.verify(self.manifest, self.root, max_pixels=3)["valid"])
        self.assertTrue(validator.verify(self.manifest, self.root, max_pixels=4)["valid"])
        self.assertFalse(validator.verify(self.manifest, self.root, max_pixels=0)["valid"])
        p = self.root / "render-manifest.json"
        p.write_text(json.dumps(self.manifest))
        run = subprocess.run([sys.executable, str(SCRIPT), str(p), "--max-pixels", "4"], capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        header = b"IHDR" + struct.pack(">IIBBBBB", 10001, 10000, 8, 2, 0, 0, 0)
        data = self.bytes[:8] + struct.pack(">I", 13) + header + struct.pack(">I", zlib.crc32(header)) + self.bytes[33:]
        (self.root / "frame_000000.png").write_bytes(data)
        self.manifest.update(width=10001, height=10000)
        self.manifest["frames"][0]["sha256"] = "sha256:" + hashlib.sha256(data).hexdigest()
        result = self.check_invalid()
        self.assertIn("decoded-pixel limit", " ".join(result["errors"]))
        self.assertEqual(result["checkedFrames"], 0)

    def test_pillow_size_warning_is_clean_error(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Pillow optional and unavailable")
        with mock.patch.object(Image, "MAX_IMAGE_PIXELS", 3):
            result = self.check_invalid()
        self.assertIn("Pillow refused", " ".join(result["errors"]))

    def test_paths_and_symlink(self):
        for image in ("../frame.png", "/frame.png", "a/../../frame.png", "..%2fframe.png", "C:/frame.png", "a\\frame.png", "https://example.org/a.png"):
            with self.subTest(image=image):
                self.manifest["frames"][0]["image"] = image
                self.check_invalid()
        with tempfile.TemporaryDirectory() as other:
            target = Path(other) / "outside.png"
            target.write_bytes(self.bytes)
            (self.root / "escape.png").symlink_to(target)
            self.manifest["frames"][0]["image"] = "escape.png"
            self.check_invalid()

    def test_bad_size_missing_fields_and_fps(self):
        for field, value in (("width", 3), ("height", 0), ("seed", None),
                             ("rendererVersion", ""), ("fps", float("nan")),
                             ("fps", float("inf")), ("fps", True)):
            with self.subTest(field=field, value=value):
                m = copy.deepcopy(self.manifest)
                m[field] = value
                self.check_invalid(m)
        for field in ("seed", "rendererVersion", "sourceGitSha"):
            m = copy.deepcopy(self.manifest)
            del m[field]
            self.check_invalid(m)

    def test_unavailable_provenance_is_explicit(self):
        self.manifest["sourceGitSha"] = None
        self.check_invalid()
        self.manifest["provenanceLimitations"] = ["Source checkout unavailable."]
        result = validator.verify(self.manifest, self.root)
        self.assertTrue(result["valid"], result)
        self.assertTrue(any("unverified" in w for w in result["warnings"]))

    def test_samples_and_url_credentials(self):
        self.manifest["renderer"] = "webgpu-path"
        self.check_invalid()
        self.manifest["samples"] = 256
        self.assertTrue(validator.verify(self.manifest, self.root)["valid"])
        for url in ("https://user:secret@example.org/texture.png", "https://example.org/a.png?access_token=secret",
                    "https://example.org/a.png?X-Amz-Signature=secret"):
            self.manifest["assets"] = [{"source": {"url": url}}]
            result = self.check_invalid()
            self.assertNotIn("secret", json.dumps(result))

    def test_bad_json_cli(self):
        p = self.root / "render-manifest.json"
        p.write_text("{not-json}")
        run = subprocess.run([sys.executable, str(SCRIPT), str(p)], capture_output=True, text=True)
        self.assertEqual(run.returncode, 1)
        self.assertFalse(json.loads(run.stdout)["valid"])

    def test_malformed_field_types_fail_as_json(self):
        for field, value in (("renderer", []), ("contentKind", {}),
                             ("rendererVersion", "latest"), ("rendererVersion", "^0.187.0"),
                             ("frames", [None]), ("frames", []), ("assets", {})):
            with self.subTest(field=field, value=value):
                m = copy.deepcopy(self.manifest)
                m[field] = value
                self.check_invalid(m)


if __name__ == "__main__":
    unittest.main()
