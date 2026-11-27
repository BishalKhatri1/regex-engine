
from ast_nodes import (
    Literal,
    Star,
    Plus,
    Question,
    Concat,
    Alt,
    Dot,
    Epsilon,
    CharacterClass,
)


class ParserError(Exception):
    """Error raised when the regex has invalid syntax."""
    pass


class Parser:
    """
    Recursive descent parser that turns tokens into an AST.

    Grammar (lowest to highest priority):
        expression -> term ( "|" term )*
        term       -> factor factor*
        factor     -> atom ( "*" | "+" | "?" )?
        atom       -> literal | "." | \\d | \\w | \\s | "(" expression ")"
    """

    # Tokens that can start a new factor (used to detect concatenation).
    FACTOR_START = {
        "LITERAL",
        "LPAREN",
        "DOT",
        "DIGIT",
        "WORD",
        "WHITESPACE",
    }

    def __init__(self, tokens):
        # Save the tokens from the lexer.
        self.tokens = tokens

        # Keep track of our current position in the token list.
        # We start at index 0.
        self.position = 0

    # --------------------------------------------------
    # HELPER METHODS
    # --------------------------------------------------

    def peek(self):
        """
        Return the current token without moving forward.

        Return None if there are no tokens left.
        """

        if self.position < len(self.tokens):
            token = self.tokens[self.position]

            # The lexer adds an EOF token at the end.
            # We treat it the same as "no tokens left".
            if token.type == "EOF":
                return None

            return token

        return None

    def advance(self):
        """
        Move to the next token.

        Return the token we just consumed.
        """

        token = self.peek()

        if token is None:
            return None

        self.position += 1
        return token

    def match(self, expected_type):
        """
        Check if the current token has the expected type.

        If it matches, consume it and return it.
        Otherwise, raise an error.
        """

        token = self.peek()

        if token and token.type == expected_type:
            self.advance()
            return token

        # If there is no token, set actual to EOF.
        # Otherwise, get the current token's type.
        if token:
            actual = token.type
        else:
            actual = "EOF"

        raise ParserError(
            f"Expected {expected_type}, but got {actual}"
        )

    # --------------------------------------------------
    # PARSING METHODS
    # --------------------------------------------------

    def parse_atom(self):
        """
        Parse one basic regex element.

        Examples:
            a       -> Literal("a")
            .       -> Dot()
            \\d      -> CharacterClass("digit")
            (ab)    -> Parse the expression inside parentheses.
        """

        # Get the current token.
        token = self.peek()

        # We need a token to create an atom.
        # If there are no tokens left, raise an error.
        if token is None:
            raise ParserError("Unexpected end of input")

        # Handle a normal character.
        if token.type == "LITERAL":
            self.advance()
            return Literal(token.value)

        # Handle the dot wildcard.
        elif token.type == "DOT":
            self.advance()
            return Dot()

        # Handle parentheses.
        elif token.type == "LPAREN":
            self.advance()

            # Parse everything inside the parentheses.
            expr = self.parse_expression()

            # Make sure there is a closing parenthesis.
            self.match("RPAREN")

            return expr

        # Handle \d (digit).
        elif token.type == "DIGIT":
            self.advance()
            return CharacterClass("digit")

        # Handle \w (word character).
        elif token.type == "WORD":
            self.advance()
            return CharacterClass("word")

        # Handle \s (whitespace).
        elif token.type == "WHITESPACE":
            self.advance()
            return CharacterClass("whitespace")

        # This token cannot be used as an atom.
        else:
            raise ParserError(
                f"Unexpected token '{token.type}' at position {token.position}"
            )

    def parse_factor(self):
        """
        Parse an atom and check if it has a quantifier.

        Examples:
            a   -> Literal("a")
            a*  -> Star(Literal("a"))
            a+  -> Plus(Literal("a"))
            a?  -> Question(Literal("a"))
        """

        # First, parse the basic element.
        atom = self.parse_atom()

        # Check if the next token is a quantifier.
        token = self.peek()

        if token and token.type == "STAR":
            self.advance()
            return Star(atom)

        elif token and token.type == "PLUS":
            self.advance()
            return Plus(atom)

        elif token and token.type == "QUESTION":
            self.advance()
            return Question(atom)

        # If there is no quantifier, return the atom.
        else:
            return atom

    def parse_term(self):
        """
        Parse elements that appear next to each other.

        Examples:
            ab  -> Concat(a, b)
            abc -> Concat(Concat(a, b), c)

        An empty term (like the right side of "a|") becomes Epsilon.
        """

        token = self.peek()

        # Nothing here can start a factor, so this term is empty.
        if token is None or token.type not in self.FACTOR_START:
            return Epsilon()

        # Parse the first factor.
        left = self.parse_factor()

        while True:
            token = self.peek()

            # If the next token can start another factor,
            # it means we have concatenation.
            if token and token.type in self.FACTOR_START:
                right = self.parse_factor()

                # Connect the two factors using Concat.
                left = Concat(left, right)

            else:
                # No more factors to connect.
                break

        return left

    def parse_expression(self):
        """
        Parse expressions separated by |.

        Examples:
            a|b   -> Alt(a, b)
            a|b|c -> Alt(Alt(a, b), c)

        The | operator has lower priority than concatenation.
        """

        # First, parse the left side.
        left = self.parse_term()

        while True:
            token = self.peek()

            if token and token.type == "PIPE":
                # Consume the | token.
                self.advance()

                # Parse the right side.
                right = self.parse_term()

                # Connect both sides using Alt.
                left = Alt(left, right)

            else:
                # No more | operators.
                break

        return left

    # --------------------------------------------------
    # PUBLIC ENTRY POINT
    # --------------------------------------------------

    def parse(self):
        """
        Start parsing and return the final AST.
        """

        # If the regex is empty, return Epsilon.
        if self.peek() is None:
            return Epsilon()

        # Start parsing and build the AST.
        ast = self.parse_expression()

        # Check if there are any tokens left.
        # If there are, something is wrong with the input.
        token = self.peek()

        if token is not None:
            raise ParserError(
                f"Unexpected token '{token.type}' at position {token.position}"
            )

        # Return the completed AST.
        return ast
