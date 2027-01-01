import unittest
from nassaurus.core.character_decision_engine import (
    CharacterDecisionError, evaluate_character_decisions, to_character_decision_manifest)

class CharacterDecisionEngineTests(unittest.TestCase):
    def setUp(self):
        self.actors = [{"actor_id":"hero","emotion":"concerned","distance":1.2,"health":{"alert":True}},
                       {"actor_id":"friend","emotion":"calm","distance":5.0}]
        self.rules = [
            {"id":"nearby-help","actor_id":"hero","priority":5,
             "conditions":[{"path":"actor.distance","operator":"lt","value":2}],
             "actions":[{"type":"approach","target":"friend"}]},
            {"id":"scene-alert","actor_id":"hero","priority":10,
             "conditions":[{"path":"context.scene.alert","operator":"eq","value":True}],
             "actions":[{"type":"look_at","target":"source"}]},
            {"id":"friend-calm","actor_id":"friend","priority":1,
             "conditions":[{"path":"actor.emotion","operator":"eq","value":"calm"}],
             "actions":[{"type":"idle"}]}]
    def test_actor_and_context_conditions(self):
        r=evaluate_character_decisions(self.actors,self.rules,{"scene":{"alert":True}})
        self.assertEqual(r["matched_rule_ids"],["scene-alert","nearby-help","friend-calm"])
    def test_priority_order(self):
        r=evaluate_character_decisions(self.actors,self.rules,{"scene":{"alert":True}})
        self.assertEqual([x["rule_id"] for x in r["decisions"]["hero"]],["scene-alert","nearby-help"])
    def test_missing_path_does_not_match(self):
        rule={"id":"x","actor_id":"hero","conditions":[{"path":"actor.missing","operator":"eq","value":1}],"actions":[{"type":"wait"}]}
        self.assertEqual(evaluate_character_decisions(self.actors,[rule])["decision_count"],0)
    def test_exists_operator(self):
        rule={"id":"x","actor_id":"hero","conditions":[{"path":"actor.health.alert","operator":"exists","value":True}],"actions":[{"type":"react"}]}
        self.assertEqual(evaluate_character_decisions(self.actors,[rule])["decision_count"],1)
    def test_all_conditions_required(self):
        rule={"id":"x","actor_id":"hero","conditions":[{"path":"actor.emotion","operator":"eq","value":"calm"},{"path":"context.flag","operator":"eq","value":True}],"actions":[{"type":"wait"}]}
        self.assertEqual(evaluate_character_decisions(self.actors,[rule],{"flag":True})["decision_count"],0)
    def test_limit_applied_after_priority(self):
        r=evaluate_character_decisions(self.actors,self.rules,{"scene":{"alert":True}},1)
        self.assertEqual(r["decisions"]["hero"][0]["rule_id"],"scene-alert")
    def test_duplicate_actors_rejected(self):
        with self.assertRaises(CharacterDecisionError): evaluate_character_decisions([self.actors[0]]*2,[])
    def test_unknown_actor_rejected(self):
        with self.assertRaises(CharacterDecisionError):
            evaluate_character_decisions(self.actors,[{"id":"x","actor_id":"ghost","conditions":[],"actions":[{"type":"wait"}]}])
    def test_bad_operator_rejected(self):
        with self.assertRaises(CharacterDecisionError):
            evaluate_character_decisions(self.actors,[{"id":"x","actor_id":"hero","conditions":[{"path":"actor.distance","operator":"approx","value":2}],"actions":[{"type":"wait"}]}])
    def test_empty_actions_rejected(self):
        with self.assertRaises(CharacterDecisionError):
            evaluate_character_decisions(self.actors,[{"id":"x","actor_id":"hero","conditions":[],"actions":[]}])
    def test_manifest_is_detached(self):
        r=evaluate_character_decisions(self.actors,self.rules)
        m=to_character_decision_manifest(r); m["decisions"]["hero"][0]["actions"][0]["type"]="changed"
        self.assertNotEqual(r["decisions"]["hero"][0]["actions"][0]["type"],"changed")

if __name__ == "__main__": unittest.main()
