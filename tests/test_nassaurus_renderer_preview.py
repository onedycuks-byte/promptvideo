import json,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];R=ROOT/'nassaurus'/'renderer'
class RendererPreviewTests(unittest.TestCase):
 def test_three_is_pinned(self):self.assertEqual(json.loads((R/'package.json').read_text())['dependencies']['three'],'0.160.0')
 def test_fixture_has_three_scenes(self):self.assertEqual(len(json.loads((R/'fixtures/rian_three_shot.json').read_text())['adegan']),3)
 def test_preview_is_silent(self):
  s=(R/'render_preview.py').read_text();self.assertIn("'-an'",s);self.assertIn('--silent-preview',s)
 def test_workflow_is_manual_only(self):
  s=(ROOT/'.github/workflows/nassaurus-renderer-preview.yml').read_text()
  self.assertIn('workflow_dispatch:',s)
  self.assertNotIn('pull_request:',s)
  self.assertNotIn('push:',s)
  self.assertIn('Render silent three-shot MP4',s)
if __name__=='__main__':unittest.main()
