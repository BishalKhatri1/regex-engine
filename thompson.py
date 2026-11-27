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
    Anchor,
    Repeat,
)
from nfa import NFA, ANY


def thompson(node):
    """
    Build a Thompson NFA from a regex AST node.

    Note: epsilon transitions are stored in NFA.transitions under the
    symbol None, so copying "all transitions" also copies epsilon ones.
    """

    if isinstance(node, Literal):
        # Create start and accepting states
        start_state = 0
        accept_state = 1

        # Store all states and accepting states
        states = {start_state, accept_state}
        accept_states = {accept_state}

        # Build the NFA and add a transition consuming the literal character
        nfa = NFA(states, start_state, accept_states)
        nfa.add_transition(node.value, accept_state, start_state)

        return nfa

    if isinstance(node, Epsilon):
        # Create start and accepting states
        start_state = 0
        accept_state = 1

        # Store all states and accepting states
        states = {start_state, accept_state}
        accept_states = {accept_state}

        # Build the NFA and add an epsilon transition consuming no input
        nfa = NFA(states, start_state, accept_states)
        nfa.add_epsilon_transition(accept_state, start_state)

        return nfa

    if isinstance(node, Dot):
        # Create start and accepting states
        start_state = 0
        accept_state = 1

        # Store all states and accepting states
        states = {start_state, accept_state}
        accept_states = {accept_state}

        # Build the NFA with a wildcard transition
        nfa = NFA(states, start_state, accept_states)
        nfa.add_transition(ANY, accept_state, start_state)

        return nfa

    if isinstance(node, Concat):
        # 1. Construct an NFA for each child expression.
        left_nfa = thompson(node.left)
        right_nfa = thompson(node.right)

        # 2. Compute an offset so right NFA state IDs do not collide with left IDs.
        offset = max(left_nfa.states) + 1

        # 3. Shift all right NFA states, start state, and accept states by offset.
        right_states = {state + offset for state in right_nfa.states}
        right_start_state = right_nfa.start_state + offset
        right_accept_states = {state + offset for state in right_nfa.accept_states}

        # 4. Combine states; start at left start, accept at right accept states.
        states = left_nfa.states | right_states
        start_state = left_nfa.start_state
        accept_states = right_accept_states

        # 5. Create the combined NFA.
        combined_nfa = NFA(states, start_state, accept_states)

        # 6. Copy transitions from the left NFA.
        for source, transitions in left_nfa.transitions.items():
            for symbol, destinations in transitions.items():
                for destination in destinations:
                    combined_nfa.add_transition(symbol, destination, source)

        # 7. Copy transitions from the right NFA with offset applied.
        for source, transitions in right_nfa.transitions.items():
            for symbol, destinations in transitions.items():
                for destination in destinations:
                    combined_nfa.add_transition(
                        symbol,
                        destination + offset,
                        source + offset,
                    )

        # 8. Link left accept states to the right start state via epsilon.
        for state in left_nfa.accept_states:
            combined_nfa.add_epsilon_transition(right_start_state, state)

        return combined_nfa

    if isinstance(node, Alt):
        # 1. Construct an NFA for each branch.
        left_nfa = thompson(node.left)
        right_nfa = thompson(node.right)

        # 2. Shift right NFA states so IDs remain unique.
        offset = max(left_nfa.states) + 1
        right_states = {state + offset for state in right_nfa.states}
        right_start_state = right_nfa.start_state + offset
        right_accept_states = {state + offset for state in right_nfa.accept_states}

        # 3. Allocate a new outer start state and a new outer accept state.
        start_state = max(left_nfa.states | right_states) + 1
        accept_state = start_state + 1

        # 4. Combine all states and construct the NFA.
        states = left_nfa.states | right_states | {start_state, accept_state}
        combined_nfa = NFA(states, start_state, {accept_state})

        # 5. Copy transitions from the left NFA.
        for source, transitions in left_nfa.transitions.items():
            for symbol, destinations in transitions.items():
                for destination in destinations:
                    combined_nfa.add_transition(symbol, destination, source)

        # 6. Copy transitions from the right NFA with offset applied.
        for source, transitions in right_nfa.transitions.items():
            for symbol, destinations in transitions.items():
                for destination in destinations:
                    combined_nfa.add_transition(
                        symbol,
                        destination + offset,
                        source + offset,
                    )

        # 7. Branch from the new start state into both child NFAs.
        combined_nfa.add_epsilon_transition(left_nfa.start_state, start_state)
        combined_nfa.add_epsilon_transition(right_start_state, start_state)

        # 8. Merge all left and right accept states into the new accept state.
        for state in left_nfa.accept_states:
            combined_nfa.add_epsilon_transition(accept_state, state)

        for state in right_accept_states:
            combined_nfa.add_epsilon_transition(accept_state, state)

        return combined_nfa

    if isinstance(node, Star):
        # 1. Construct an NFA for the child expression.
        child_nfa = thompson(node.expr)

        # 2. Create new outer start and accept states.
        start_state = max(child_nfa.states) + 1
        accept_state = start_state + 1

        # 3. Combine states and create the NFA.
        states = child_nfa.states | {start_state, accept_state}
        combined_nfa = NFA(states, start_state, {accept_state})

        # 4. Copy child transitions.
        for source, transitions in child_nfa.transitions.items():
            for symbol, destinations in transitions.items():
                for destination in destinations:
                    combined_nfa.add_transition(symbol, destination, source)

        # 5. Enter the child expression from the new start state.
        combined_nfa.add_epsilon_transition(child_nfa.start_state, start_state)

        # 6. Skip the child expression directly to accept (zero repetitions).
        combined_nfa.add_epsilon_transition(accept_state, start_state)

        # 7. Loop back from child accept states to child start state (one or more repetitions).
        for state in child_nfa.accept_states:
            combined_nfa.add_epsilon_transition(child_nfa.start_state, state)

        # 8. Exit from child accept states to the new accept state.
        for state in child_nfa.accept_states:
            combined_nfa.add_epsilon_transition(accept_state, state)

        return combined_nfa

    if isinstance(node, Plus):
        # 1. Construct an NFA for the child expression.
        child_nfa = thompson(node.expr)

        # 2. Create new outer start and accept states.
        start_state = max(child_nfa.states) + 1
        accept_state = start_state + 1

        # 3. Combine states and create the NFA.
        states = child_nfa.states | {start_state, accept_state}
        combined_nfa = NFA(states, start_state, {accept_state})

        # 4. Copy child transitions.
        for source, transitions in child_nfa.transitions.items():
            for symbol, destinations in transitions.items():
                for destination in destinations:
                    combined_nfa.add_transition(symbol, destination, source)

        # 5. Enter the child expression (no direct skip; requires at least one match).
        combined_nfa.add_epsilon_transition(child_nfa.start_state, start_state)

        # 6. Allow repetition back to the child start state.
        for state in child_nfa.accept_states:
            combined_nfa.add_epsilon_transition(child_nfa.start_state, state)

        # 7. Allow finishing from child accept states to the new accept state.
        for state in child_nfa.accept_states:
            combined_nfa.add_epsilon_transition(accept_state, state)

        return combined_nfa

    if isinstance(node, Question):
        # 1. Construct an NFA for the child expression.
        child_nfa = thompson(node.expr)

        # 2. Create new outer start and accept states.
        start_state = max(child_nfa.states) + 1
        accept_state = start_state + 1

        # 3. Combine states and create the NFA.
        states = child_nfa.states | {start_state, accept_state}
        combined_nfa = NFA(states, start_state, {accept_state})

        # 4. Copy child transitions.
        for source, transitions in child_nfa.transitions.items():
            for symbol, destinations in transitions.items():
                for destination in destinations:
                    combined_nfa.add_transition(symbol, destination, source)

        # 5. Enter the child expression.
        combined_nfa.add_epsilon_transition(child_nfa.start_state, start_state)

        # 6. Skip the child expression directly to accept (zero occurrences).
        combined_nfa.add_epsilon_transition(accept_state, start_state)

        # 7. Finish after one execution of the child expression.
        for state in child_nfa.accept_states:
            combined_nfa.add_epsilon_transition(accept_state, state)

        return combined_nfa

    if isinstance(node, CharacterClass):
        # Create start and accepting states
        start_state = 0
        accept_state = 1

        # Store all states and accepting states
        states = {start_state, accept_state}
        accept_states = {accept_state}

        # Build the NFA and store the CharacterClass node as the transition label
        nfa = NFA(states, start_state, accept_states)
        nfa.add_transition(node, accept_state, start_state)

        return nfa

    if isinstance(node, Anchor):
        # Create start and accepting states
        start_state = 0
        accept_state = 1

        # Store all states and accepting states
        states = {start_state, accept_state}
        accept_states = {accept_state}

        # Build the NFA and store the Anchor node as the transition label
        nfa = NFA(states, start_state, accept_states)
        nfa.add_transition(node, accept_state, start_state)

        return nfa

    if isinstance(node, Repeat):
        # Construct an NFA for the expression being repeated.
        child_nfa = thompson(node.expr)

        # Read the repetition limits.
        minimum = node.min_repeat
        maximum = node.max_repeat

        # Check that the repetition limits are valid.
        if minimum < 0 or (maximum is not None and maximum < minimum):
            raise ValueError("Invalid repetition limits")

        # Create the outer start and accept states.
        next_state = max(child_nfa.states) + 1
        start_state = next_state
        accept_state = next_state + 1

        # The copies of the child NFA get IDs after these two states.
        next_state = accept_state + 1

        # Store the states and transitions of the final NFA.
        states = {start_state, accept_state}
        combined_nfa = NFA(states, start_state, {accept_state})

        # Keep track of the starting and accepting states of each copy.
        copies = []

        # Determine how many copies we need.
        if maximum is None:
            copy_count = minimum + 1
        else:
            copy_count = maximum

        # Create independent copies of the child NFA.
        for _ in range(copy_count):
            # Give every state in this copy a unique state ID.
            state_map = {}

            for old_state in child_nfa.states:
                state_map[old_state] = next_state
                next_state += 1

            # Add the copied states.
            states.update(state_map.values())

            # Copy transitions using the new state IDs
            # (epsilon transitions are included).
            for source, transitions in child_nfa.transitions.items():
                for symbol, destinations in transitions.items():
                    for destination in destinations:
                        combined_nfa.add_transition(
                            symbol,
                            state_map[destination],
                            state_map[source],
                        )

            # Remember the new start and accepting states.
            copied_start = state_map[child_nfa.start_state]
            copied_accepts = {
                state_map[state] for state in child_nfa.accept_states
            }

            copies.append((copied_start, copied_accepts))

        # Add the copied states to the NFA.
        combined_nfa.states = states

        # Handle unbounded repetition: {minimum,}
        if maximum is None:
            # Connect the required copies first.
            current_state = start_state

            for copied_start, copied_accepts in copies[:minimum]:
                combined_nfa.add_epsilon_transition(
                    copied_start, current_state
                )

                current_state = next(iter(copied_accepts))

            # Allow repetition to stop after the minimum.
            combined_nfa.add_epsilon_transition(
                accept_state, current_state
            )

            # The final copy is the repeating copy.
            loop_start, loop_accepts = copies[minimum]

            combined_nfa.add_epsilon_transition(
                loop_start, current_state
            )

            for loop_accept in loop_accepts:
                # Allow another repetition.
                combined_nfa.add_epsilon_transition(
                    loop_start, loop_accept
                )

                # Or finish after this repetition.
                combined_nfa.add_epsilon_transition(
                    accept_state, loop_accept
                )

        # Handle bounded repetition: {minimum, maximum}
        else:
            current_state = start_state

            for index, (copied_start, copied_accepts) in enumerate(copies):
                # Optional copies can be skipped.
                if index >= minimum:
                    combined_nfa.add_epsilon_transition(
                        accept_state, current_state
                    )

                # Enter the next copy.
                combined_nfa.add_epsilon_transition(
                    copied_start, current_state
                )

                # Move forward after this copy.
                # This implementation assumes one accepting state per child NFA.
                current_state = next(iter(copied_accepts))

            # Finish after the final copy.
            combined_nfa.add_epsilon_transition(
                accept_state, current_state
            )

        # Return the completed NFA.
        return combined_nfa

    # Guard against unsupported AST node types
    raise TypeError(f"Unsupported AST node type: {type(node).__name__}")
