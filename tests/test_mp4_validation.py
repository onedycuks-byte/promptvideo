import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from mp4_validation import inspect_mp4, validate_mp4


GOOD_METADATA = {
    "streams": [
        {"codec_type": "video", "codec_name": "h264", "width": 1080, "height": 1920},
        {"codec_type": "audio", "codec_name": "aac"},
    ],
    "format": {"duration": "30.25"},
}


class Mp4ValidationTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.path = Path(self.temp_dir.name) / "sample.mp4"
        self.path.write_bytes(b"fake mp4 data")

    def tearDown(self):
        self.temp_dir.cleanup()

    @patch("mp4_validation.subprocess.run")
    def test_accepts_valid_h264_aac_portrait_mp4(self, run):
        run.return_value.stdout = json.dumps(GOOD_METADATA)
        result = validate_mp4(self.path, expected_width=1080, expected_height=1920)
        self.assertEqual(result["video_codec"], "h264")
        self.assertEqual(result["audio_codec"], "aac")
        self.assertEqual(result["duration"], 30.25)

    @patch("mp4_validation.subprocess.run")
    def test_rejects_missing_audio_stream(self, run):
        metadata = dict(GOOD_METADATA, streams=GOOD_METADATA["streams"][:1])
        run.return_value.stdout = json.dumps(metadata)
        with self.assertRaisesRegex(ValueError, "no audio stream"):
            inspect_mp4(self.path)

    @patch("mp4_validation.subprocess.run")
    def test_rejects_wrong_dimensions(self, run):
        run.return_value.stdout = json.dumps(GOOD_METADATA)
        with self.assertRaisesRegex(ValueError, "expected width 720"):
            validate_mp4(self.path, expected_width=720)

    @patch("mp4_validation.subprocess.run")
    def test_rejects_wrong_video_codec(self, run):
        metadata = json.loads(json.dumps(GOOD_METADATA))
        metadata["streams"][0]["codec_name"] = "mpeg4"
        run.return_value.stdout = json.dumps(metadata)
        with self.assertRaisesRegex(ValueError, "expected H.264"):
            inspect_mp4(self.path)

    def test_rejects_empty_file_before_calling_ffprobe(self):
        self.path.write_bytes(b"")
        with patch("mp4_validation.subprocess.run") as run:
            with self.assertRaisesRegex(ValueError, "missing or empty"):
                inspect_mp4(self.path)
            run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
