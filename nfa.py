
from ast_nodes import CharacterClass, Anchor

# Label used on transitions that match any character (the "." wildcard).
ANY = "Any"


class NFA:
    """
    Non-deterministic finite automaton.

    Transitions are labeled with a literal character, ANY (for "."),
    a CharacterClass, an Anchor, or None (for epsilon).
    """

    def __init__(self, states, start_state, accept_states):
        # Store the states, starting state, and accepting states.
        self.states = states
        self.start_state = start_state
        self.accept_states = accept_states

        # Store transitions in a nested dictionary:
        # {source_state: {symbol: {destination_states}}}
        # None represents an epsilon transition.
        self.transitions = {}

    def add_transition(self, symbol, destination, source_state):
        # Create an entry for the source state if it doesn't exist.
        if source_state not in self.transitions:
            self.transitions[source_state] = {}

        # Create a set for this symbol if it doesn't exist.
        if symbol not in self.transitions[source_state]:
            self.transitions[source_state][symbol] = set()

        # Add the destination state to the transition.
        self.transitions[source_state][symbol].add(destination)

    def add_epsilon_transition(self, destination, source_state):
        # Create an entry for the source state if it doesn't exist.
        if source_state not in self.transitions:
            self.transitions[source_state] = {}

        # Use None to represent an epsilon transition.
        if None not in self.transitions[source_state]:
            self.transitions[source_state][None] = set()

        # Add the destination state to the epsilon transition.
        self.transitions[source_state][None].add(destination)

    def epsilon_closure(self, states):
        # Start with the given states.
        closure = set(states)
        stack = list(states)

        # Explore all states reachable through epsilon transitions.
        while stack:
            current_state = stack.pop()

            # Get all states reachable from the current state using epsilon.
            epsilon_destinations = self.transitions.get(
                current_state, {}
            ).get(None, set())

            for destination in epsilon_destinations:
                # Only process states that haven't been visited.
                if destination not in closure:
                    closure.add(destination)
                    stack.append(destination)

        return closure

    def matches(self, symbol, character):
        """Check if a transition label accepts one input character."""

        if isinstance(symbol, str):
            # The wildcard matches anything except a newline.
            if symbol == ANY:
                return character != "\n"

            # Otherwise it is a literal character.
            return symbol == character

        if isinstance(symbol, CharacterClass):

            if symbol.kind == "digit":
                return character.isdigit()

            elif symbol.kind == "word":
                return character.isalnum() or character == "_"

            elif symbol.kind == "whitespace":
                return character.isspace()

        return False

    def accepts(self, input_string):
        """Return True if the whole input string matches the pattern."""

        # Start from the initial state
        current_states = self.position_closure(
            {self.start_state}, 0, len(input_string)
        )

        # Process each character
        for position, character in enumerate(input_string):

            next_states = set()

            # Check transitions from current states
            for state in current_states:

                transitions = self.transitions.get(state, {})

                for symbol, destinations in transitions.items():

                    # Skip epsilon and anchor transitions
                    if symbol is None or isinstance(symbol, Anchor):
                        continue

                    # Match normal characters
                    if self.matches(symbol, character):
                        next_states.update(destinations)

            # Follow epsilon and valid anchor transitions
            current_states = self.position_closure(
                next_states, position + 1, len(input_string)
            )

        # Check whether an accepting state was reached
        return bool(current_states & self.accept_states)

    def position_closure(self, states, position, length):
        """
        Like epsilon_closure, but also follows anchor transitions
        ("^" and "$") when the current position allows it.
        """

        closure = set(states)
        stack = list(states)

        while stack:
            current_state = stack.pop()

            transitions = self.transitions.get(current_state, {})

            for symbol, destinations in transitions.items():

                # Handle epsilon transitions
                if symbol is None:
                    for destination in destinations:
                        if destination not in closure:
                            closure.add(destination)
                            stack.append(destination)

                # Handle anchor transitions
                elif isinstance(symbol, Anchor):
                    if (symbol.anchor_type == "^" and position == 0) or (
                        symbol.anchor_type == "$" and position == length
                    ):
                        for destination in destinations:
                            if destination not in closure:
                                closure.add(destination)
                                stack.append(destination)

        return closure
