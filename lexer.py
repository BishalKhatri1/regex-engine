"""
Lexer for the regex engine.

Turns a pattern string (like "a(b|c)*") into a list of tokens
that the parser can work with.
"""

from collections import namedtuple


class LexError(Exception):
    """Error raised when the pattern cannot be tokenized."""
    pass


# A token has a type (like "LITERAL"), an optional value, and the
# position where it was found in the pattern.
Token = namedtuple("Token", ["type", "value", "position"])


def tokenize(pattern):
    """Convert a regex pattern string into a list of tokens."""

    tokens = []
    position = 0

    while position < len(pattern):
        char = pattern[position]

        # Handle escaped characters
        if char == '\\':

            # Check whether a character exists after '\'
            if position + 1 >= len(pattern):
                raise LexError(
                    f"Trailing escape character at position {position}"
                )

            position += 1
            char = pattern[position]

            # Handle special character classes
            if char == 'd':
                tokens.append(Token("DIGIT", None, position - 1))

            elif char == 'w':
                tokens.append(Token("WORD", None, position - 1))

            elif char == 's':
                tokens.append(Token("WHITESPACE", None, position - 1))

            # Any other escaped character is treated as a plain literal
            # (for example "\." matches a real dot)
            else:
                tokens.append(Token("LITERAL", char, position - 1))

        else:

            if char == '(':
                tokens.append(Token("LPAREN", char, position))

            elif char == ')':
                tokens.append(Token("RPAREN", char, position))

            elif char == '|':
                tokens.append(Token("PIPE", char, position))

            elif char == '*':
                tokens.append(Token("STAR", char, position))

            elif char == '+':
                tokens.append(Token("PLUS", char, position))

            elif char == '.':
                tokens.append(Token("DOT", char, position))

            elif char == '[':
                tokens.append(Token("LBRACKET", char, position))

            elif char == ']':
                tokens.append(Token("RBRACKET", char, position))

            elif char == '^':
                tokens.append(Token("CARET", char, position))

            elif char == '$':
                tokens.append(Token("DOLLAR", char, position))

            elif char == '{':
                tokens.append(Token("LBRACE", char, position))

            elif char == '}':
                tokens.append(Token("RBRACE", char, position))

            elif char == '?':
                tokens.append(Token("QUESTION", char, position))

            # Everything else (letters, digits, spaces, '_', '-', ...)
            # is a normal literal character
            else:
                tokens.append(Token("LITERAL", char, position))

        position += 1

    # Mark the end of the input so the parser knows where to stop
    tokens.append(Token("EOF", None, len(pattern)))

    return tokens
