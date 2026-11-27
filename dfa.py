# Input characters are grouped so the DFA can handle ".", \d, \w and \s
# without listing every possible character. Each group has one sample
# character that is used when building the DFA.
GROUP_SAMPLES = {
    "newline": "\n",
    "digit": "0",
    "word": "a",
    "space": " ",
    "other": "!",
}


def character_group(character):
    """Return the name of the group an input character belongs to."""

    if character == "\n":
        return "newline"

    if character.isdigit():
        return "digit"

    if character.isalnum() or character == "_":
        return "word"

    if character.isspace():
        return "space"

    return "other"


class DFA:
    """
    Deterministic finite automaton.

    Transitions use two kinds of keys:
      - a single literal character that appears in the pattern
      - a group name (see GROUP_SAMPLES) for every other character
    """

    def __init__(self, states, start_state, accept_states, literals=None):
        self.states = states
        self.start_state = start_state
        self.accept_states = accept_states

        # Characters that have their own transitions.
        self.literals = literals if literals is not None else set()

        # Stores transitions:
        # {current_state: {key: destination_state}}
        self.transitions = {}

    def add_transition(self, symbol, destination, source_state):
        # Create a dictionary for this state if needed.
        if source_state not in self.transitions:
            self.transitions[source_state] = {}

        self.transitions[source_state][symbol] = destination

    def accepts(self, input_string):
        """Return True if the whole input string matches the pattern."""

        # Start at the DFA's start state.
        current_state = self.start_state

        # Process one character at a time.
        for character in input_string:

            # Pick the key for this character:
            # itself if it is a pattern literal, otherwise its group.
            if character in self.literals:
                key = character
            else:
                key = character_group(character)

            # Find where this key takes us.
            transitions = self.transitions.get(current_state, {})
            destination = transitions.get(key)

            # No transition means the string is rejected.
            if destination is None:
                return False

            current_state = destination

        # Accept if we finish in an accepting state.
        return current_state in self.accept_states
