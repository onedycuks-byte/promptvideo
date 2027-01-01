import unittest
from nassaurus.core.emotion_director import EmotionPlanError, compile_emotion_plan, sample_emotions, compile_reaction_cues, to_acting_cues

class EmotionDirectorTests(unittest.TestCase):
    def setUp(self):
        self.plan = {"actors": ["rian", "ibu"], "cues": [
            {"id": "joy", "actor_id": "rian", "emotion": "happy", "start": 0, "duration": 4, "intensity": 0.8, "fade_in": 1, "fade_out": 1},
            {"id": "surprise", "actor_id": "ibu", "emotion": "surprised", "start": 1, "duration": 2, "source": "interaction", "trigger": "door_open", "target_actor_id": "rian", "priority": 4}]}
    def test_compile_and_duration(self):
        r = compile_emotion_plan(self.plan)
        self.assertEqual(r["duration"], 4)
        self.assertEqual(len(r["cues"]), 2)
    def test_fade_in_midpoint(self):
        self.assertAlmostEqual(sample_emotions(compile_emotion_plan(self.plan), .5, "rian")[0]["weight"], .4)
    def test_fade_out_midpoint(self):
        self.assertAlmostEqual(sample_emotions(compile_emotion_plan(self.plan), 3.5, "rian")[0]["weight"], .4)
    def test_priority_order(self):
        self.plan["cues"].append({"id":"urgent","actor_id":"rian","emotion":"afraid","start":0,"duration":1,"priority":9})
        self.assertEqual(sample_emotions(compile_emotion_plan(self.plan), .2)[0]["id"], "urgent")
    def test_actor_filter(self):
        self.assertEqual([x["actor_id"] for x in sample_emotions(compile_emotion_plan(self.plan), 1.5, "ibu")], ["ibu"])
    def test_half_open_interval(self):
        self.assertEqual(sample_emotions(compile_emotion_plan(self.plan), 4), [])
    def test_invalid_actor_and_emotion(self):
        self.plan["cues"][0]["actor_id"]="ghost"
        with self.assertRaises(EmotionPlanError): compile_emotion_plan(self.plan)
        self.plan["cues"][0]["actor_id"]="rian"; self.plan["cues"][0]["emotion"]="ecstatic"
        with self.assertRaises(EmotionPlanError): compile_emotion_plan(self.plan)
    def test_invalid_fade_and_intensity(self):
        self.plan["cues"][0]["fade_in"]=3; self.plan["cues"][0]["fade_out"]=2
        with self.assertRaises(EmotionPlanError): compile_emotion_plan(self.plan)
        self.plan["cues"][0]["fade_in"]=0; self.plan["cues"][0]["fade_out"]=0; self.plan["cues"][0]["intensity"]=1.2
        with self.assertRaises(EmotionPlanError): compile_emotion_plan(self.plan)
    def test_reaction_trigger_and_target_filter(self):
        r=compile_emotion_plan(self.plan)
        matched=compile_reaction_cues(r, {"name":"door_open","actor_id":"rian"}, 7)
        self.assertEqual(len(matched),1); self.assertEqual(matched[0]["start"],7); self.assertEqual(matched[0]["actor_id"],"ibu")
        self.assertEqual(compile_reaction_cues(r, {"name":"door_open","actor_id":"ibu"}, 7), [])
    def test_acting_adapter(self):
        cue=to_acting_cues(compile_emotion_plan(self.plan))[0]
        self.assertEqual(cue["mask"],["face","head"]); self.assertEqual(cue["expression"],"happy")
        self.assertEqual(cue["action"],"react")

if __name__ == "__main__": unittest.main()
