"""
Ties the whole regex engine together:

    pattern -> tokens -> AST -> NFA -> (optional) DFA

Usage:
    python main.py "a(b|c)*" abcb          # match using the NFA
    python main.py "a(b|c)*" abcb --dfa    # match using the DFA
    python main.py                         # run a few demo examples
"""

import sys

from lexer import tokenize
from Parser import Parser
from thompson import thompson
from subset_construction import eliminate_epsilon_transitions, convert_to_dfa


def compile_regex(pattern, use_dfa=False):
    """
    Compile a pattern into an automaton.

    The returned object has an accepts(text) method.
    """

    tokens = tokenize(pattern)
    ast = Parser(tokens).parse()
    nfa = thompson(ast)

    if use_dfa:
        return convert_to_dfa(eliminate_epsilon_transitions(nfa))

    return nfa


def full_match(pattern, text, use_dfa=False):
    """Return True if the whole text matches the pattern."""

    return compile_regex(pattern, use_dfa).accepts(text)


def run_demo():
    examples = [
        ("abc", "abc"),
        ("a(b|c)*", "abcbc"),
        ("a(b|c)*", "abd"),
        (r"\d+", "12345"),
        (r"\w+@\w+\.com", "me@site.com"),
        ("colou?r", "color"),
        ("h.llo", "hello"),
    ]

    for pattern, text in examples:
        nfa_result = full_match(pattern, text)
        dfa_result = full_match(pattern, text, use_dfa=True)
        print(f"{pattern:20} {text:15} NFA: {nfa_result!s:5} DFA: {dfa_result}")


def main():
    args = sys.argv[1:]

    if not args:
        run_demo()
        return

    use_dfa = "--dfa" in args
    args = [arg for arg in args if arg != "--dfa"]

    if len(args) != 2:
        print("Usage: python main.py PATTERN TEXT [--dfa]")
        sys.exit(1)

    pattern, text = args
    print(full_match(pattern, text, use_dfa))


if __name__ == "__main__":
    main()
