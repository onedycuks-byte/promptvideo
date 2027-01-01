import unittest
from nassaurus.core.character_awareness import (
    CharacterAwarenessError, build_character_awareness, to_character_awareness_manifest)

class CharacterAwarenessTests(unittest.TestCase):
    def setUp(self):
        self.actors = [
            {"actor_id":"hero","position":[0,0,0],"sense_radius":5},
            {"actor_id":"friend","position":[3,0,0]},
            {"actor_id":"distant","position":[20,0,0]}]
        self.objects = [
            {"id":"door","name":"Old Door","category":"prop","position":[2,0,0],
             "radius":0.5,"tags":["wood","interactive"],"metadata":{"locked":True}},
            {"id":"tree","category":"environment","position":[0,0,7]}]
    def test_detects_nearby_objects_and_actors(self):
        r=build_character_awareness(self.actors,self.objects)
        self.assertEqual(r["actors"]["hero"]["nearby_actor_count"],1)
        self.assertEqual(r["actors"]["hero"]["nearby_object_count"],1)
    def test_respects_per_actor_sense_radius(self):
        r=build_character_awareness(self.actors,self.objects,default_sense_radius=2)
        self.assertEqual(r["actors"]["friend"]["nearby_actor_count"],0)
    def test_nearest_entries_are_sorted_by_distance(self):
        actors=[self.actors[0],self.actors[1],{"actor_id":"closer","position":[1,0,0]}]
        r=build_character_awareness(actors,self.objects)
        self.assertEqual(r["actors"]["hero"]["nearest_actor"]["actor_id"],"closer")
        self.assertEqual(r["actors"]["hero"]["nearest_object"]["id"],"door")
    def test_object_surface_distance_uses_authored_radius(self):
        r=build_character_awareness(self.actors,self.objects)
        self.assertEqual(r["actors"]["hero"]["nearest_object"]["surface_distance"],1.5)
    def test_preserves_tags_metadata_and_scene_context(self):
        r=build_character_awareness(self.actors,self.objects,scene_context={"weather":"rain"})
        door=r["actors"]["hero"]["nearest_object"]
        self.assertEqual(door["tags"],["wood","interactive"])
        self.assertTrue(door["metadata"]["locked"])
        self.assertEqual(r["scene_context"]["weather"],"rain")
    def test_includes_objects_on_sense_boundary(self):
        actors=[{"actor_id":"a","position":[0,0,0],"sense_radius":2}]
        objects=[{"id":"edge","position":[2,0,0]}]
        self.assertEqual(build_character_awareness(actors,objects)["actors"]["a"]["nearby_object_count"],1)
    def test_empty_scene_is_valid(self):
        r=build_character_awareness([{"actor_id":"a","position":[0,0,0]}],[])
        self.assertIsNone(r["actors"]["a"]["nearest_actor"])
        self.assertIsNone(r["actors"]["a"]["nearest_object"])
    def test_rejects_duplicate_actor_ids(self):
        with self.assertRaises(CharacterAwarenessError):
            build_character_awareness([self.actors[0],self.actors[0]],[])
    def test_rejects_duplicate_object_ids(self):
        with self.assertRaises(CharacterAwarenessError):
            build_character_awareness(self.actors,[self.objects[0],self.objects[0]])
    def test_rejects_invalid_position(self):
        with self.assertRaises(CharacterAwarenessError):
            build_character_awareness([{"actor_id":"a","position":[0,1]}],[])
    def test_rejects_invalid_radius(self):
        with self.assertRaises(CharacterAwarenessError):
            build_character_awareness([{"actor_id":"a","position":[0,0,0],"sense_radius":-1}],[])
    def test_manifest_is_detached(self):
        r=build_character_awareness(self.actors,self.objects)
        m=to_character_awareness_manifest(r)
        m["actors"]["hero"]["nearby_objects"][0]["metadata"]["locked"]=False
        self.assertTrue(r["actors"]["hero"]["nearby_objects"][0]["metadata"]["locked"])

if __name__ == "__main__": unittest.main()
