import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from nassaurus.qa.visual_quality_gate import validate


class VisualQualityGateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.video = Path(self.temp.name) / "sample.mp4"
        self.video.write_bytes(b"fixture")

    def tearDown(self):
        self.temp.cleanup()

    def metadata(self, *, audio=False, width=1080, height=1920, fps="30/1", duration="4.5"):
        streams = [{
            "codec_type": "video", "codec_name": "h264", "width": width,
            "height": height, "avg_frame_rate": fps,
        }]
        if audio:
            streams.append({"codec_type": "audio", "codec_name": "aac"})
        return {"streams": streams, "format": {"duration": duration}}

    def run_with(self, metadata):
        def fake_run(command):
            if command[0] == "ffprobe":
                return subprocess.CompletedProcess(command, 0, json.dumps(metadata), "")
            return subprocess.CompletedProcess(command, 0, "", "")
        return patch("nassaurus.qa.visual_quality_gate.run", side_effect=fake_run)

    def test_accepts_valid_silent_portrait_video(self):
        with self.run_with(self.metadata()):
            self.assertEqual(validate(self.video), [])

    def test_rejects_audio_in_silent_preview(self):
        with self.run_with(self.metadata(audio=True)):
            self.assertTrue(any("audio stream present" in e for e in validate(self.video)))

    def test_rejects_wrong_resolution_and_frame_rate(self):
        with self.run_with(self.metadata(width=720, height=1280, fps="24/1")):
            errors = validate(self.video)
        self.assertTrue(any("resolution" in e for e in errors))
        self.assertTrue(any("fps" in e for e in errors))

    def test_rejects_short_video(self):
        with self.run_with(self.metadata(duration="0.2")):
            self.assertTrue(any("below minimum" in e for e in validate(self.video)))

    def test_rejects_empty_file(self):
        self.video.write_bytes(b"")
        self.assertTrue(any("empty video" in e for e in validate(self.video)))


if __name__ == "__main__":
    unittest.main()
