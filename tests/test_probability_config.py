"""Executed first-stage tests for the approved baseline and generic algorithms."""
import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
import numpy as np
from game_behavior_simulator.config import load_config, ROOT, verify_sources
from game_behavior_simulator.probability import allocate, logistic, make_rng, softmax, utility
from game_behavior_simulator.profiles import initialize, calendar


class ConfigurationProbabilityTests(unittest.TestCase):
    """Configuration rejection, distribution and isolated random stream checks."""

    @classmethod
    def setUpClass(cls):
        cls.configs = load_config()

    def test_source_hashes_and_modules(self):
        self.assertEqual(len(verify_sources()), 16)
        self.assertEqual(len(self.configs), 10)

    def test_missing_wrong_type_unknown_nonfinite_and_unauthorized(self):
        variants = []
        for change in ('missing', 'type', 'unknown', 'value', 'nan', 'null'):
            config = copy.deepcopy(self.configs)
            module = config['07-03/section-12.3.json']['return_login']
            if change == 'missing':
                del module['intercept']
            elif change == 'type':
                module['intercept'] = '-1.35'
            elif change == 'unknown':
                module['extra'] = 1
            elif change == 'value':
                module['intercept'] = -1.34
            elif change == 'nan':
                module['intercept'] = float('nan')
            else:
                module['intercept'] = None
            variants.append(config)
        for config in variants:
            with self.subTest(config=config), tempfile.TemporaryDirectory() as temp:
                for name, module in config.items():
                    path = Path(temp) / name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_text(json.dumps(module), encoding='utf-8')
                with self.assertRaises(ValueError):
                    load_config(temp)

    def test_negative_coefficients_and_explicit_null_are_valid(self):
        self.assertLess(self.configs['07-03/section-12.3.json']['return_login']['intercept'], 0)
        self.assertIsNone(self.configs['07-04-03/task.json']['retry']['max_attempts'])

    def test_largest_remainder(self):
        weights = self.configs['07-03/section-12.1.json']['persona_mix']
        self.assertEqual(list(allocate(10000, weights).values()), [3000, 2500, 3000, 1500])
        self.assertEqual(sum(allocate(7, weights).values()), 7)
        with self.assertRaises(ValueError):
            allocate(0, weights)

    def test_sigmoid_and_softmax_extremes(self):
        self.assertEqual(logistic(0), .5)
        self.assertEqual(logistic(-1000), 0)
        self.assertEqual(logistic(1000), 1)
        probabilities = softmax({'a': 10000, 'b': 9999}, 1)
        self.assertAlmostEqual(sum(probabilities.values()), 1)
        self.assertGreater(probabilities['a'], probabilities['b'])
        with self.assertRaises(ValueError):
            softmax({}, 1)

    def test_sha256_reference_and_stream_isolation(self):
        key = [101, 1000000001, 'traits', 'engagement']
        seed = int.from_bytes(hashlib.sha256(json.dumps(key, separators=(',', ':')).encode()).digest()[:16], 'big')
        expected = np.random.Generator(np.random.PCG64(seed)).random()
        self.assertEqual(make_rng(*key).random(), expected)
        make_rng(101, 1000000001, 'farm_boost', 'extra').random(200)
        self.assertEqual(make_rng(*key).random(), expected)
        self.assertNotEqual(make_rng(101, 1000000002, 'traits', 'engagement').random(), expected)

    def test_beta_profiles_and_cohorts(self):
        profiles, cohorts = initialize(10000, 101, 'test', self.configs)
        self.assertTrue(all(len(profile) == 14 for profile in profiles))
        for persona, centers in self.configs['07-03/section-12.1.json']['trait_sampling']['means'].items():
            selected = [profile for profile in profiles if profile['persona_id'] == persona]
            for trait, center in centers.items():
                values = [profile[trait] for profile in selected]
                self.assertLess(abs(np.mean(values) - center), .03)
                self.assertGreater(np.std(values), 0)
                self.assertTrue(all(0 < value < 1 for value in values))
        self.assertLessEqual(max(cohorts.count(day) for day in range(7))-min(cohorts.count(day) for day in range(7)), 1)
        self.assertTrue(all(.7 <= profile['availability_scale'] <= 1.3 for profile in profiles))

    def test_initialization_reproducible_across_batches(self):
        first, days = initialize(20, 101, 'a', self.configs)
        second, other_days = initialize(20, 101, 'b', self.configs)
        for profile in first + second:
            profile.pop('batch_id')
        self.assertEqual((first, days), (second, other_days))
        different, _ = initialize(20, 202, 'a', self.configs)
        self.assertNotEqual(first[0]['engagement'], different[0]['engagement'])

    def test_probability_sensitivities(self):
        traits = {key: .5 for key in self.configs['07-03/section-12.1.json']['trait_sampling']['means']['explorer']}
        context = dict(fatigue=.2, recent_frustration=.2, remaining_time_ratio=.5,
                       wait_pressure=.4, progress_near_completion=.5)
        models = self.configs['07-03/section-12.5.json']
        base = utility(models['farm_boost'], traits, context)
        traits['acceleration_preference'] = .9
        self.assertGreater(utility(models['farm_boost'], traits, context), base)
        end = self.configs['07-03/section-12.4.json']['actions']['end_session']
        base = utility(end, traits, context)
        context['fatigue'] = .9
        self.assertGreater(utility(end, traits, context), base)


if __name__ == '__main__':
    unittest.main()
