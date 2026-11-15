"""Scenario replay, cross-session state and timing regression tests."""
import copy
import unittest
from collections import Counter
from datetime import datetime, timedelta
from game_behavior_simulator.config import load_config
from game_behavior_simulator.profiles import initialize
from game_behavior_simulator.rules import RoleState, FORMAT, fishing_parameters
from game_behavior_simulator.probability import make_rng
from game_behavior_simulator.simulation import Simulator, build_slots


class ScenarioTests(unittest.TestCase):
    """Exercise actual generated paths and reject corrupted scenario evidence."""

    @classmethod
    def setUpClass(cls):
        cls.configs = load_config()
        cls.start = datetime(2026, 11, 2)
        cls.cutoff = cls.start + timedelta(days=14)
        cls.slots = build_slots(cls.start, cls.cutoff, cls.configs)
        cls.profiles, cohorts = initialize(200, 101, 'scenario_test', cls.configs)
        cls.events = {}
        for profile, cohort in zip(cls.profiles, cohorts):
            rows = []
            Simulator(profile, 101, cls.configs, cls.slots, rows.append).run(cls.start + timedelta(days=cohort), cls.cutoff)
            cls.events[profile['role_id']] = rows

    def reject_mutation(self, predicate, mutate):
        """Replay valid predecessors then assert the altered event is rejected."""
        for profile in self.profiles:
            rows = self.events[profile['role_id']]
            state = RoleState(profile, 101, self.configs, self.slots)
            for event in rows:
                if predicate(event):
                    changed = copy.deepcopy(event)
                    mutate(changed)
                    with self.assertRaises(ValueError):
                        state.apply(changed)
                    return
                state.apply(event)
        self.fail('Required real scenario path was absent')

    def test_all_event_types_and_replay(self):
        counts = Counter()
        for profile in self.profiles:
            state = RoleState(profile, 101, self.configs, self.slots)
            for event in self.events[profile['role_id']]:
                state.apply(event)
                counts[event['event_name']] += 1
        self.assertEqual(len(counts), 10)

    def test_illegal_task_start_and_progress(self):
        self.reject_mutation(lambda e: e['event_name'] == 'TaskStart', lambda e: e['details'].update(task_id='T05'))
        self.reject_mutation(lambda e: e['event_name'] == 'TaskProgress', lambda e: e['details'].update(value_after=6))

    def test_workload_evidence(self):
        self.reject_mutation(lambda e: e['event_name'] == 'TaskProgress' and e['details']['task_id'] == 'T01',
                             lambda e: e['details'].update(active_seconds=e['details']['active_seconds']-1))

    def test_fishing_failures_success_return_delivery(self):
        attempts = [event for rows in self.events.values() for event in rows if event['details'].get('action_id') == 'fishing_attempt']
        self.assertTrue(any(event['details']['outcome'] == 'failed' for event in attempts))
        steps = {event['details']['value_after'] for rows in self.events.values() for event in rows
                 if event['event_name'] == 'TaskProgress' and event['details']['task_id'] == 'T03'}
        self.assertEqual(steps, {1,2,3})
        self.reject_mutation(lambda e: e['details'].get('action_id') == 'fishing_attempt',
                             lambda e: e['details'].update(active_seconds=1))

    def test_fishing_probability_boundaries(self):
        config = self.configs['07-04-03/task.json']
        first, duration = fishing_parameters(config, 0, 0, make_rng(1, 1, 't', '1'))
        self.assertEqual(first, .99)
        self.assertTrue(27 <= duration <= 33)
        low, _ = fishing_parameters(config, 100, 100, make_rng(1, 1, 't', '1'))
        self.assertEqual(low, .55)

    def test_party_schedule_and_endings(self):
        self.assertEqual(len(self.slots), 14*15)
        self.assertTrue(all((slot['end']-slot['start']).total_seconds() == 900 for slot in self.slots))
        reasons = {e['details']['end_reason'] for rows in self.events.values() for e in rows if e['event_name']=='PartyMatchEnd'}
        self.assertEqual(reasons, {'left','completed'})
        self.reject_mutation(lambda e: e['event_name']=='PartyMatchStart',
                             lambda e: e['details'].update(party_instance_id='unknown'))
        self.reject_mutation(lambda e: e['event_name']=='PartyMatchEnd' and e['details']['end_reason']=='left',
                             lambda e: e['details'].update(end_reason='completed'))

    def test_crop_natural_and_boosted_harvest(self):
        modes = {e['details']['boost_used'] for rows in self.events.values() for e in rows if e['event_name']=='HarvestResult'}
        self.assertEqual(modes, {False, True})
        self.reject_mutation(lambda e: e['event_name']=='HarvestResult',
                             lambda e: e['details'].update(boost_used=not e['details']['boost_used']))
        self.reject_mutation(lambda e: e['details'].get('action_id')=='use_acceleration',
                             lambda e: e['details'].update(target_id='missing-cycle'))

    def test_cross_day_and_partial_work_persistence(self):
        found = False
        for rows in self.events.values():
            starts = {}
            for event in rows:
                if event['event_name']=='TaskStart':
                    starts[event['details']['task_id']] = event['ts'][:10]
                if event['event_name']=='TaskComplete' and starts[event['details']['task_id']] < event['ts'][:10]:
                    found = True
        self.assertTrue(found)
        self.assertTrue(any(e['details'].get('action_id')=='task_work_segment' for rows in self.events.values() for e in rows))

    def test_identity_schema_sequence_and_timing(self):
        self.reject_mutation(lambda e: True, lambda e: e.update(account='wrong'))
        self.reject_mutation(lambda e: True, lambda e: e.update(event_seq=2))
        self.reject_mutation(lambda e: True, lambda e: e.update(batch_id='extra'))
        self.reject_mutation(lambda e: e['event_name']=='SessionEnd', lambda e: e.update(ts='2026-11-16 23:59:59'))

    def test_fatigue_and_continuous_wait_updates(self):
        simulator = Simulator(self.profiles[0], 101, self.configs, self.slots, lambda event: None)
        simulator.now = datetime(2026, 11, 2, 20)
        simulator.initial_seconds = 1800
        simulator.session_end = simulator.now + timedelta(seconds=1800)
        simulator.spend(300, active=False)
        self.assertEqual(simulator.frustration, 0)
        simulator.spend(300, active=False)
        self.assertAlmostEqual(simulator.frustration, .08)
        self.assertEqual(simulator.context()['fatigue'], 0)
        simulator.spend(180)
        self.assertAlmostEqual(simulator.context()['fatigue'], .1)
        simulator.spend(300, active=False)
        self.assertAlmostEqual(simulator.frustration, .08)
        self.assertAlmostEqual(simulator.context()['remaining_time_ratio'], .4)

    def test_maturity_is_derived_without_operation(self):
        state = RoleState(self.profiles[0], 101, self.configs, self.slots)
        state.planted = datetime(2026, 11, 2, 20)
        self.assertEqual(state.mature_at(), datetime(2026, 11, 3, 20))
        state.boosted_at = datetime(2026, 11, 2, 20, 6)
        self.assertEqual(state.mature_at(), state.boosted_at)
        self.assertEqual(state.seq, 0)

    def test_boost_cannot_cross_natural_maturity(self):
        state = RoleState(self.profiles[0], 101, self.configs, self.slots)
        state.task_index = 5
        state.started = True
        state.planted = datetime(2026, 11, 2, 20)
        maturity = state.mature_at()
        self.assertTrue(state.can_boost(maturity-timedelta(seconds=6), 60))
        self.assertFalse(state.can_boost(maturity-timedelta(seconds=5), 60))
        self.assertFalse(state.can_boost(maturity-timedelta(seconds=3), 60))

    def test_acceptance_role_4446_maturity_regression(self):
        profiles, cohorts = initialize(10000, 101, 'regression', self.configs)
        index = 4445
        rows = []
        Simulator(profiles[index], 101, self.configs, self.slots, rows.append).run(
            self.start+timedelta(days=cohorts[index]), self.cutoff)
        state = RoleState(profiles[index], 101, self.configs, self.slots)
        for event in rows:
            state.apply(event)
        self.assertTrue(state.harvested)


if __name__ == '__main__':
    unittest.main()
