import unittest

from run import run, summarize


class ScoreTests(unittest.TestCase):
    def test_each_mutation_counts_once(self):
        rows = {
            1: dict(blind=[1, 2], transfer=[1], upstream=[]),
            2: dict(blind=[2], transfer=[], upstream=['x']),
            3: dict(blind=[], transfer=[4, 6], upstream=[]),
            4: dict(blind=[], transfer=[], upstream=['y']),
            5: dict(blind=[], transfer=[6], upstream=[]),
        }
        self.assertEqual(summarize(rows), dict(
            blind=2, transfer=3, upstream=2, blind_union=3, transfer_union=5,
            blind_only=[2], transfer_only=[3, 5], both=[1], neither=[4],
            delta_pp=20, mcnemar_exact=1))

    def test_no_discordant_pairs(self):
        self.assertEqual(summarize({1: dict(blind=[], transfer=[], upstream=[])})
                         ['mcnemar_exact'], 1)

    def test_one_direction(self):
        rows = {i: dict(blind=[], transfer=[1], upstream=[]) for i in range(6)}
        self.assertEqual(summarize(rows)['mcnemar_exact'], 0.03125)

    def test_invalid_exit_is_not_a_detection(self):
        with self.assertRaises(ValueError):
            run('python3', '-c', 'raise SystemExit(2)', allowed=(0, 1))


if __name__ == '__main__':
    unittest.main()
