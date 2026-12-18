import random
import unittest

import puzzles
import rules


class PuzzleTests(unittest.TestCase):
    def test_generated_mosaics_are_solvable(self):
        for seed in range(100):
            with self.subTest(seed=seed):
                puzzle = puzzles.make('tiles', random.Random(seed))
                board = puzzle['initial'][:]
                self.assertCountEqual(board, puzzles.GOAL)
                self.assertFalse(puzzles.solved(puzzle, board))
                for position in puzzle['solution']:
                    self.assertIn(position, puzzles.near(board.index(0)))
                    puzzles.apply(puzzle, board, position)
                self.assertTrue(puzzles.solved(puzzle, board))

    def test_invalid_tile_move_does_not_change_board(self):
        board = puzzles.GOAL[:]
        puzzles.apply({'kind': 'tiles'}, board, 0)
        self.assertEqual(board, puzzles.GOAL)

    def test_symbol_cycle(self):
        puzzle = puzzles.make('symbols', random.Random(8))
        board = puzzle['initial'][:]
        for position, target in enumerate(puzzle['solution']):
            for _ in range(target):
                puzzles.apply(puzzle, board, position)
        self.assertTrue(puzzles.solved(puzzle, board))


class RuleTests(unittest.TestCase):
    def test_detection_cone(self):
        self.assertTrue(rules.in_cone((0, 0), (100, 0), 0))
        self.assertFalse(rules.in_cone((0, 0), (-100, 0), 0))
        self.assertFalse(rules.in_cone((0, 0), (301, 0), 0))

    def test_collision_blocks_approach_not_retreat(self):
        enemy = [(0, 0, 10)]
        self.assertFalse(rules.can_move((30, 0), (20, 0), enemy))
        self.assertTrue(rules.can_move((20, 0), (25, 0), enemy))

    def test_whisper_energy_recovers(self):
        whisper = rules.Whisper()
        self.assertTrue(whisper.toggle())
        whisper.step(20, 'elara')
        self.assertFalse(whisper.active)
        self.assertTrue(whisper.exhausted)
        whisper.step(6, 'elara')
        self.assertFalse(whisper.exhausted)
        self.assertEqual(whisper.energy, 100)

    def test_difficulty_increases_enemy_health(self):
        hp = [rules.enemy_stats('guard', 0, mode)[0]
              for mode in ('explorer', 'adventurer', 'nightmare')]
        self.assertLess(hp[0], hp[1])
        self.assertLess(hp[1], hp[2])


if __name__ == '__main__':
    unittest.main()
