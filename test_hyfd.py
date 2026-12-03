import random
import unittest

from hyfd import hybrid, exhaustive, pair_reference


class DependencyTests(unittest.TestCase):
    def test_constants_duplicates_and_composite_determinants(self):
        rows = [(a,b,str(int(a)^int(b)), 'fixed') for a in '01' for b in '01']
        rows += rows[:2]
        expected = {((),3), ((0,1),2), ((0,2),1), ((1,2),0)}
        for method in (hybrid, exhaustive, pair_reference):
            self.assertEqual(method(rows)[0], expected)

    def test_empty_strings_are_equal_literals(self):
        rows = [('', 'a'), ('', 'b'), ('x','b')]
        for method in (hybrid, exhaustive, pair_reference):
            self.assertEqual(method(rows)[0], set())

    def test_hybrid_matches_independent_pair_oracle_on_seeded_relations(self):
        rng = random.Random(592)
        for width in range(1, 8):
            for height in (1, 2, 5, 12, 31):
                for _ in range(5):
                    rows = [tuple(rng.choice('abc') for _ in range(width)) for _ in range(height)]
                    expected = pair_reference(rows)[0]
                    self.assertEqual(hybrid(rows)[0], expected)
                    self.assertEqual(exhaustive(rows)[0], expected)
                    self.assertEqual(hybrid(rows, sample=False)[0], expected)


if __name__ == '__main__':
    unittest.main()
