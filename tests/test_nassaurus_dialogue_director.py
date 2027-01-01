import unittest
from nassaurus.core.dialogue_director import (
    DialoguePlanError, compile_dialogue_plan, sample_dialogue, to_lipsync_cues, to_voice_cues,
)

class DialogueDirectorTests(unittest.TestCase):
    def setUp(self):
        self.plan = {"actors":["rian","ibu"],"utterances":[
            {"id":"u1","speaker_id":"rian","text":"Selamat pagi.","start":0,"end":2,
             "visemes":[{"shape":"mbp","start":0,"end":.3},{"shape":"aa","start":.3,"end":1.2}]},
            {"id":"u2","speaker_id":"ibu","text":"Pagi juga.","start":2.5,"end":4,
             "delivery":"normal","gap_after":.5}]}
    def test_compile_duration_and_normalization(self):
        r=compile_dialogue_plan(self.plan)
        self.assertEqual(r["duration"],4.5)
        self.assertEqual(r["utterances"][0]["language"],"id-ID")
    def test_sample_active_speaker(self):
        s=sample_dialogue(compile_dialogue_plan(self.plan),.5)
        self.assertTrue(s["speaking"]); self.assertEqual(s["speaker_id"],"rian")
        self.assertAlmostEqual(s["progress"],.25)
    def test_sample_silence_gap(self):
        s=sample_dialogue(compile_dialogue_plan(self.plan),2.2)
        self.assertFalse(s["speaking"]); self.assertIsNone(s["speaker_id"])
    def test_half_open_utterance_interval(self):
        self.assertFalse(sample_dialogue(compile_dialogue_plan(self.plan),2)["speaking"])
    def test_authored_visemes_export(self):
        cues=to_lipsync_cues(compile_dialogue_plan(self.plan))
        self.assertEqual([c["shape"] for c in cues],["mbp","aa","etc"])
        self.assertEqual(cues[0]["source"],"authored")
        self.assertEqual(cues[-1]["source"],"coarse_fallback")
    def test_voice_cues_export(self):
        cues=to_voice_cues(compile_dialogue_plan(self.plan))
        self.assertEqual(cues[0]["text"],"Selamat pagi.")
        self.assertEqual(cues[0]["actor_id"],"rian")
    def test_reject_unknown_speaker(self):
        self.plan["utterances"][0]["speaker_id"]="ghost"
        with self.assertRaises(DialoguePlanError): compile_dialogue_plan(self.plan)
    def test_reject_same_speaker_overlap(self):
        self.plan["utterances"][1]["speaker_id"]="rian"
        self.plan["utterances"][1]["start"]=1.5
        with self.assertRaises(DialoguePlanError): compile_dialogue_plan(self.plan)
    def test_different_speakers_may_overlap(self):
        self.plan["utterances"][1]["start"]=1.5
        self.assertEqual(len(compile_dialogue_plan(self.plan)["utterances"]),2)
    def test_reject_bad_viseme_bounds_or_order(self):
        self.plan["utterances"][0]["visemes"]=[{"shape":"aa","start":1,"end":1.5},
            {"shape":"ee","start":.5,"end":.8}]
        with self.assertRaises(DialoguePlanError): compile_dialogue_plan(self.plan)
    def test_reject_bad_delivery_and_empty_text(self):
        self.plan["utterances"][0]["delivery"]="telepathy"
        with self.assertRaises(DialoguePlanError): compile_dialogue_plan(self.plan)
        self.plan["utterances"][0]["delivery"]="normal"; self.plan["utterances"][0]["text"]=" "
        with self.assertRaises(DialoguePlanError): compile_dialogue_plan(self.plan)
    def test_reject_invalid_timing_and_fallback(self):
        self.plan["utterances"][0]["end"]=0
        with self.assertRaises(DialoguePlanError): compile_dialogue_plan(self.plan)
        with self.assertRaises(DialoguePlanError): to_lipsync_cues(compile_dialogue_plan({"actors":["a"],"utterances":[]}),fallback_viseme="bad")

if __name__=="__main__": unittest.main()
