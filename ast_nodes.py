
"""
AST (Abstract Syntax Tree) node definitions for the regex engine.

Each class represents a meaningful structure in a regular expression.

The parser creates instances of these classes after recognizing
the grammar of the input pattern.
"""


# --------------------------------------------------
# Basic nodes
# --------------------------------------------------

class Literal:
    """Represents a literal character, such as 'a' or '5'."""

    def __init__(self, value):
        self.value = value

    def __repr__(self):
        return f"Literal({self.value!r})"


class Epsilon:
    """Represents the empty string."""

    def __repr__(self):
        return "Epsilon()"


class Dot:
    """Represents the wildcard '.' (any character)."""

    def __repr__(self):
        return "Dot()"


# --------------------------------------------------
# Binary operators
# --------------------------------------------------

class Concat:
    """Represents concatenation of two expressions, such as 'ab'."""

    def __init__(self, left, right):
        self.left = left
        self.right = right

    def __repr__(self):
        return f"Concat({self.left}, {self.right})"


class Alt:
    """Represents alternation, such as 'a|b'."""

    def __init__(self, left, right):
        self.left = left
        self.right = right

    def __repr__(self):
        return f"Alt({self.left}, {self.right})"


# --------------------------------------------------
# Unary operators (quantifiers)
# --------------------------------------------------

class Star:
    """Represents zero or more repetitions, such as 'a*'."""

    def __init__(self, expr):
        self.expr = expr

    def __repr__(self):
        return f"Star({self.expr})"


class Plus:
    """Represents one or more repetitions, such as 'a+'."""

    def __init__(self, expr):
        self.expr = expr

    def __repr__(self):
        return f"Plus({self.expr})"


class Question:
    """Represents zero or one occurrence, such as 'a?'."""

    def __init__(self, expr):
        self.expr = expr

    def __repr__(self):
        return f"Question({self.expr})"


# --------------------------------------------------
# Character classes
# --------------------------------------------------

class CharacterClass:
    """
    Represents a character class.

    Examples:
        CharacterClass("digit")              -> \\d
        CharacterClass("word")               -> \\w
        CharacterClass("whitespace")         -> \\s
        CharacterClass("set", ["a", "b"])    -> [ab]
        CharacterClass("set", [("a", "z")])  -> [a-z]

    negated=True represents a negated character class.
    """

    def __init__(self, kind, value=None, negated=False):
        self.kind = kind
        self.value = value
        self.negated = negated

    def __repr__(self):
        return (
            f"CharacterClass("
            f"{self.kind!r}, {self.value!r}, "
            f"negated={self.negated})"
        )


# --------------------------------------------------
# Anchors
# --------------------------------------------------

class Anchor:
    """Represents positional anchors: '^' or '$'."""

    def __init__(self, anchor_type):
        self.anchor_type = anchor_type

    def __repr__(self):
        return f"Anchor({self.anchor_type!r})"


# --------------------------------------------------
# Bounded repetition
# --------------------------------------------------

class Repeat:
    """
    Represents bounded repetition.

    Examples:
        a{3}   -> minimum=3, maximum=3
        a{2,5} -> minimum=2, maximum=5
        a{2,}  -> minimum=2, maximum=None
    """

    def __init__(self, expr, min_repeat, max_repeat):
        self.expr = expr
        self.min_repeat = min_repeat
        self.max_repeat = max_repeat

    def __repr__(self):
        return (
            f"Repeat({self.expr}, "
            f"{self.min_repeat}, {self.max_repeat})"
        )
