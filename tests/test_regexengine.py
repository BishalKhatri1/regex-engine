"""Tests for the regex engine. Run from the project root with:

    python -m unittest discover tests
"""

import os
import random
import re
import sys
import unittest

# The engine files use simple imports (like "from nfa import NFA"),
# so add the project folder to the import path.
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from ast_nodes import Literal, Repeat, Anchor, Concat
from lexer import tokenize, LexError
from Parser import Parser, ParserError
from thompson import thompson
from main import compile_regex, full_match


class TestMatching(unittest.TestCase):

    def check(self, pattern, text, expected):
        # Both the NFA and the DFA must agree with the expected answer.
        self.assertEqual(full_match(pattern, text), expected, f"NFA {pattern!r} {text!r}")
        self.assertEqual(full_match(pattern, text, use_dfa=True), expected, f"DFA {pattern!r} {text!r}")

    def test_literals_and_concat(self):
        self.check("abc", "abc", True)
        self.check("abc", "ab", False)
        self.check("abc", "abcd", False)

    def test_alternation(self):
        self.check("a|b", "a", True)
        self.check("a|b", "b", True)
        self.check("a|b", "c", False)

    def test_quantifiers(self):
        self.check("a*", "", True)
        self.check("a*", "aaaa", True)
        self.check("a+", "", False)
        self.check("a+", "aaa", True)
        self.check("colou?r", "color", True)
        self.check("colou?r", "colour", True)
        self.check("colou?r", "colouur", False)

    def test_groups(self):
        self.check("a(b|c)*d", "abcbd", True)
        self.check("a(b|c)*d", "abxd", False)
        self.check("(ab)+", "ababab", True)
        self.check("(ab)+", "aba", False)

    def test_dot_and_classes(self):
        self.check("a.c", "abc", True)
        self.check("a.c", "ac", False)
        self.check(r"\d+", "2024", True)
        self.check(r"\d+", "20a4", False)
        self.check(r"\w+", "hello_1", True)
        self.check(r"\s", " ", True)
        self.check(r"\w+@\w+\.com", "me@site.com", True)

    def test_dot_does_not_match_newline(self):
        self.check("a.b", "a\nb", False)

    def test_escaped_special_characters(self):
        self.check(r"a\.b", "a.b", True)
        self.check(r"a\.b", "axb", False)
        self.check(r"\(\)", "()", True)

    def test_other_literal_characters(self):
        self.check("a b", "a b", True)
        self.check("a_b-c", "a_b-c", True)

    def test_empty_pattern_and_empty_branches(self):
        self.check("", "", True)
        self.check("", "a", False)
        self.check("a|", "", True)
        self.check("()", "", True)

    def test_literal_and_wildcard_overlap(self):
        # A character can match a literal and a wildcard at the same time.
        self.check("a.|.b", "ab", True)
        self.check("a.|.b", "xb", True)
        self.check("a.|.b", "ax", True)
        self.check("a.|.b", "xy", False)


class TestErrors(unittest.TestCase):

    def test_trailing_backslash(self):
        with self.assertRaises(LexError):
            tokenize("abc\\")

    def test_unbalanced_parentheses(self):
        with self.assertRaises(ParserError):
            compile_regex("(ab")
        with self.assertRaises(ParserError):
            compile_regex("ab)")

    def test_quantifier_with_nothing_before_it(self):
        with self.assertRaises(ParserError):
            compile_regex("*a")


class TestRepeatAndAnchors(unittest.TestCase):
    """The parser cannot build these yet, so we build the AST by hand."""

    def test_exact_repeat(self):
        nfa = thompson(Repeat(Literal("a"), 3, 3))
        self.assertTrue(nfa.accepts("aaa"))
        self.assertFalse(nfa.accepts("aa"))
        self.assertFalse(nfa.accepts("aaaa"))

    def test_range_repeat(self):
        nfa = thompson(Repeat(Literal("a"), 2, 4))
        self.assertEqual([nfa.accepts("a" * n) for n in range(6)],
                         [False, False, True, True, True, False])

    def test_open_ended_repeat(self):
        nfa = thompson(Repeat(Literal("a"), 2, None))
        self.assertEqual([nfa.accepts("a" * n) for n in range(5)],
                         [False, False, True, True, True])

    def test_anchors(self):
        nfa = thompson(Concat(Concat(Anchor("^"), Literal("a")), Anchor("$")))
        self.assertTrue(nfa.accepts("a"))
        self.assertFalse(nfa.accepts("aa"))


class TestAgainstPythonRe(unittest.TestCase):
    """Compare our engine with Python's re module on random patterns."""

    def random_pattern(self, rng, depth=0):
        pieces = []
        for _ in range(rng.randint(1, 3)):
            choice = rng.random()
            if choice < 0.45 or depth >= 2:
                piece = rng.choice(["a", "b", "c", ".", r"\d", r"\w"])
            elif choice < 0.75:
                piece = "(" + self.random_pattern(rng, depth + 1) + ")"
            else:
                piece = "(" + self.random_pattern(rng, depth + 1) + "|" + self.random_pattern(rng, depth + 1) + ")"
            piece += rng.choice(["", "", "*", "+", "?"])
            pieces.append(piece)
        return "".join(pieces)

    def test_random_patterns(self):
        rng = random.Random(1234)
        alphabet = "abc1_ "

        for _ in range(300):
            pattern = self.random_pattern(rng)
            nfa = compile_regex(pattern)
            dfa = compile_regex(pattern, use_dfa=True)

            for _ in range(25):
                text = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 6)))
                expected = re.fullmatch(pattern, text) is not None
                self.assertEqual(nfa.accepts(text), expected, f"NFA {pattern!r} {text!r}")
                self.assertEqual(dfa.accepts(text), expected, f"DFA {pattern!r} {text!r}")


if __name__ == "__main__":
    unittest.main()
