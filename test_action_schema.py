"""Qt-free checks for action_schema.json and prototype_actions.py.

Run: python -m unittest -v test_action_schema
"""
import json
import re
import unittest

import prototype_actions as proto

SCHEMA = proto.SCHEMA
FIELDS = SCHEMA['fields']


def referenced_field_keys():
    keys = set()
    for t in SCHEMA['triggers']:
        keys.update(t.get('fields', []))
    for a in SCHEMA['actions']:
        keys.update(a.get('fields', []))
    keys.update(SCHEMA['condition']['fields'])
    keys.update(SCHEMA['animation']['fields'])
    keys.update(('targetPageId', 'targetId'))
    return keys


class SchemaIntegrity(unittest.TestCase):
    def test_every_referenced_field_is_defined_and_every_field_is_used(self):
        self.assertEqual(referenced_field_keys(), set(FIELDS))

    def test_ids_are_unique(self):
        for kind in ('triggers', 'actions'):
            ids = [x['id'] for x in SCHEMA[kind]]
            self.assertEqual(len(ids), len(set(ids)), kind)

    def test_fields_are_complete_for_their_type(self):
        for key, f in FIELDS.items():
            self.assertIn(f['type'], 'bool number decimal text choice page item'.split(), key)
            self.assertTrue(f.get('label'), key)
            if f['type'] in ('number', 'decimal'):
                self.assertTrue({'base', 'min', 'max'} <= set(f), key)
                self.assertLessEqual(f['min'], f['base'], key)
                self.assertLessEqual(f['base'], f['max'], key)
            if f['type'] == 'choice':
                self.assertIn(f['base'], [o['id'] for o in f['options']], key)

    def test_targets_and_animation_fields_exist(self):
        for a in SCHEMA['actions']:
            self.assertIn(a.get('target', 'none'), ('none', 'page', 'pageItem', 'item'), a['id'])
        for d in SCHEMA['animation']['directional']:
            self.assertIn(d, proto.TRANSITIONS)

    def test_every_action_has_a_runtime_handler(self):
        block = proto.RUNTIME[proto.RUNTIME.index('const handlers={'):proto.RUNTIME.index('function activate(')]
        for a in SCHEMA['actions']:
            self.assertRegex(block, r'''[\s,{]['"]?''' + re.escape(a['id']) + r'''['"]?\s*:''', a['id'])

    def test_runtime_receives_the_momentary_list(self):
        self.assertNotIn('ACTION_META', proto.RUNTIME)
        self.assertEqual(proto.MOMENTARY, ['overlay-open', 'change'])
        self.assertIn(json.dumps({'momentary': proto.MOMENTARY}), proto.RUNTIME)


class EventData(unittest.TestCase):
    def clean(self, **event):
        return proto.event_data({'event': event})

    def test_missing_or_unknown_action_means_no_interaction(self):
        self.assertEqual(proto.event_data({}), {})
        self.assertEqual(self.clean(targetType='nope'), {})
        self.assertEqual(self.clean(trigger='click'), {})

    def test_unknown_values_fall_back_to_defaults(self):
        d = self.clean(targetType='page', trigger='bogus', transition='x', direction='diag', nextState='?')
        self.assertEqual((d['trigger'], d['transition'], d['direction'], d['nextState']), ('click', 'instant', 'left', 'default'))

    def test_numbers_are_clamped_and_text_is_bounded(self):
        d = self.clean(targetType='back', delay=-5, duration=99999, videoTime='12.5', value='x' * 900)
        self.assertEqual((d['delay'], d['duration'], d['videoTime']), (0, 10000, 12.5))
        self.assertEqual(len(d['value']), 500)

    def test_only_plain_web_urls_survive(self):
        ok = 'https://example.com/a'
        for bad in ('javascript:alert(1)', 'ftp://x.org', 'https://u:p@h.com', 'https://x.com/\n'):
            self.assertEqual(self.clean(targetType='link', url=bad)['url'], '', bad)
        self.assertEqual(self.clean(targetType='link', url=ok)['url'], ok)

    def test_output_shape_is_stable(self):
        keys = set(self.clean(targetType='back'))
        self.assertEqual(keys, set(FIELDS) | {'targetType', 'trigger'})


if __name__ == '__main__':
    unittest.main()
