from ast_nodes import Anchor
from nfa import NFA, ANY
from dfa import DFA, GROUP_SAMPLES


def eliminate_epsilon_transitions(nfa):
    """
    Build an equivalent NFA that has no epsilon transitions.

    This must be done before convert_to_dfa.
    """

    # Create a new NFA without epsilon transitions.
    new_nfa = NFA(
        states=nfa.states.copy(),
        start_state=nfa.start_state,
        accept_states=set()
    )

    # Process every state in the original NFA.
    for state in nfa.states:

        # Find every state reachable from this state using epsilon.
        closure = nfa.epsilon_closure({state})

        # If the closure contains an accepting state,
        # the current state must also be accepting.
        if closure & nfa.accept_states:
            new_nfa.accept_states.add(state)

        # Examine transitions from every state in the closure.
        for closure_state in closure:

            transitions = nfa.transitions.get(closure_state, {})

            for symbol, destinations in transitions.items():

                # Ignore epsilon transitions.
                if symbol is None:
                    continue

                # Follow the normal transition.
                # Then include all epsilon-reachable destinations.
                for destination in destinations:

                    destination_closure = nfa.epsilon_closure(
                        {destination}
                    )

                    for final_destination in destination_closure:
                        new_nfa.add_transition(
                            symbol,
                            final_destination,
                            state
                        )

    return new_nfa


def convert_to_dfa(nfa):
    """
    Convert an epsilon-free NFA into a DFA (subset construction).

    Anchors ("^" and "$") are not supported in the DFA.
    """

    # Each DFA state represents a set of NFA states.
    # frozenset allows us to use these sets as dictionary keys.

    # The initial DFA state contains the NFA start state.
    start_state = frozenset({nfa.start_state})

    # All DFA states discovered so far.
    dfa_states = {start_state}

    # DFA states that still need to be processed.
    unprocessed_states = [start_state]

    # Store the DFA transitions.
    dfa_transitions = {}

    # Split the NFA symbols into two kinds:
    #   literals     -> single characters like "a"
    #   non_literals -> the wildcard "." and classes like \d
    literals = set()
    non_literals = set()

    for state_transitions in nfa.transitions.values():
        for symbol in state_transitions:

            # Ignore epsilon transitions.
            if symbol is None:
                continue

            if isinstance(symbol, Anchor):
                raise ValueError("Anchors are not supported in the DFA")

            if isinstance(symbol, str) and symbol != ANY:
                literals.add(symbol)
            else:
                non_literals.add(symbol)

    # The DFA alphabet maps each key to a sample character:
    #   every literal is its own key
    #   every character group is a key (only if wildcards/classes exist)
    alphabet = {literal: literal for literal in literals}

    if non_literals:
        alphabet.update(GROUP_SAMPLES)

    # Process states until there are no unprocessed states.
    while unprocessed_states:

        # Take one DFA state from the list.
        current_state = unprocessed_states.pop()

        # Create a transition dictionary for this DFA state.
        dfa_transitions[current_state] = {}

        # Try every key in the alphabet.
        for key, sample in alphabet.items():

            # Group keys only follow wildcard/class symbols.
            # Literal keys follow every symbol that matches them.
            is_group = key not in literals

            # Collect all reachable NFA states.
            destination_states = set()

            # Check every NFA state inside this DFA state.
            for nfa_state in current_state:

                transitions = nfa.transitions.get(nfa_state, {})

                for symbol, destinations in transitions.items():

                    if symbol is None:
                        continue

                    if is_group and symbol not in non_literals:
                        continue

                    # Keep the destinations if the symbol accepts the sample.
                    if nfa.matches(symbol, sample):
                        destination_states.update(destinations)

            # Convert the destination set into a frozenset.
            new_dfa_state = frozenset(destination_states)

            # Save the transition.
            dfa_transitions[current_state][key] = new_dfa_state

            # If this is a new DFA state, discover it.
            if new_dfa_state not in dfa_states:

                dfa_states.add(new_dfa_state)
                unprocessed_states.append(new_dfa_state)

    # A DFA state is accepting if it contains
    # at least one accepting NFA state.
    dfa_accept_states = set()

    for state in dfa_states:
        if state & nfa.accept_states:
            dfa_accept_states.add(state)

    # Create the DFA object.
    dfa = DFA(
        states=dfa_states,
        start_state=start_state,
        accept_states=dfa_accept_states,
        literals=literals
    )

    # Add all calculated transitions to the DFA.
    for source_state, transitions in dfa_transitions.items():

        for key, destination in transitions.items():

            dfa.add_transition(
                key,
                destination,
                source_state
            )

    return dfa
