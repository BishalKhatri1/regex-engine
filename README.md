# Regex Engine

A regular expression engine built **from scratch in Python** — no `re` module,
no libraries. It answers one question:

> **Does this text match this pattern?** → `True` or `False`

```python
from main import full_match

full_match("a(b|c)*", "abcbc")   # True
full_match("a(b|c)*", "abd")     # False
full_match(r"\d+", "12345")      # True
full_match(r"\d+", "12a45")      # False
```

I built this as a learning project to understand how regular expressions
actually work under the hood.

---

## Table of contents

1. [What is a regular expression?](#what-is-a-regular-expression)
2. [What does this project do?](#what-does-this-project-do)
3. [Quick start](#quick-start)
4. [Supported syntax](#supported-syntax)
5. [How it works (step by step)](#how-it-works-step-by-step)
6. [Project structure](#project-structure)
7. [Running the tests](#running-the-tests)
8. [Known limitations](#known-limitations)
9. [Ideas for the future](#ideas-for-the-future)
10. [Want to learn more?](#want-to-learn-more)

---

## What is a regular expression?

A **regular expression** (regex) is a short piece of text that describes a
*pattern* of characters. Instead of writing every possible string you want to
accept, you write one pattern that describes all of them.

For example, the pattern `colou?r` describes two words:

| Text      | Matches `colou?r`? | Why                                   |
|-----------|--------------------|---------------------------------------|
| `color`   | Yes                | the `u` is optional (`?`)             |
| `colour`  | Yes                | the `u` is present                    |
| `colouur` | No                 | `?` allows at most one `u`            |

Regexes are used everywhere: validating emails and phone numbers, searching
text in editors, tools like `grep`, and parsing code.

## What does this project do?

You give the engine two things:

1. a **pattern** (like `a(b|c)*`)
2. a **text** (like `abcbc`)

and it tells you whether the **whole text** fits the pattern.

This works like Python's built-in `re.fullmatch()`, but every part is written
by hand. The interesting part is *how* it decides — the engine does not just
call a ready-made function. It turns your pattern into a small **machine** (an
automaton) and then runs the text through that machine. The steps are explained
in [How it works](#how-it-works-step-by-step).

**What it does not do:** it doesn't search for a match *inside* a longer text,
and it doesn't extract or replace anything. It only answers "does the whole text
match?" (see [Known limitations](#known-limitations)).

---

## Quick start

You need **Python 3.8 or newer**. There is nothing to install.

```bash
git clone https://github.com/BishalKhatri1/regex-engine.git
cd regex-engine
```

### Use it from the command line

```bash
python main.py                          # runs a few demo examples
python main.py "a(b|c)*" abcbc          # prints True
python main.py "a(b|c)*" abd            # prints False
python main.py "a(b|c)*" abcbc --dfa    # same, but uses the DFA matcher
```

Running `python main.py` with no arguments prints something like:

```
abc                  abc             NFA: True  DFA: True
a(b|c)*              abcbc           NFA: True  DFA: True
a(b|c)*              abd             NFA: False DFA: False
\d+                  12345           NFA: True  DFA: True
...
```

(NFA and DFA are two ways of running the same pattern. Both always give the
same answer. See [How it works](#how-it-works-step-by-step).)

### Use it from your own Python code

```python
from main import full_match, compile_regex

# One-off check
full_match("colou?r", "colour")              # True

# Compile once, match many times (faster if you check lots of texts)
matcher = compile_regex(r"\w+@\w+\.com")
matcher.accepts("me@site.com")               # True
matcher.accepts("not an email")              # False

# Use the DFA instead of the NFA
matcher = compile_regex("a(b|c)*", use_dfa=True)
matcher.accepts("abcb")                      # True
```

If the pattern is invalid you get a clear error:

```python
full_match("(ab", "ab")
# ParserError: Expected RPAREN, but got EOF
```

---

## Supported syntax

| Syntax      | Meaning                                            | Example pattern | Matches            |
|-------------|----------------------------------------------------|-----------------|--------------------|
| `abc`       | Literal characters, one after another              | `cat`           | `cat`              |
| `a\|b`      | Alternation: `a` **or** `b`                        | `cat\|dog`      | `cat`, `dog`       |
| `( )`       | Grouping                                           | `(ab)+`         | `ab`, `abab`       |
| `*`         | Zero or more of the previous item                  | `ab*`           | `a`, `abbb`        |
| `+`         | One or more of the previous item                   | `ab+`           | `ab`, `abbb`       |
| `?`         | Zero or one of the previous item                   | `colou?r`       | `color`, `colour`  |
| `.`         | Any single character (except a newline)            | `h.llo`         | `hello`, `h9llo`   |
| `\d`        | A digit (0-9)                                      | `\d\d`          | `42`               |
| `\w`        | A letter, digit or underscore                      | `\w+`           | `hello_1`          |
| `\s`        | A whitespace character (space, tab, ...)           | `a\sb`          | `a b`              |
| `\.` `\(` … | Backslash + special character = match it literally | `a\.b`          | `a.b`              |

Any other character (letters, digits, spaces, `_`, `-`, `@`, ...) simply matches
itself.

---

## How it works (step by step)

When you call `full_match("a(b|c)*", "abc")`, the pattern goes through five
stages. Here is what happens to the pattern `a(b|c)*`, which means:
*"an `a`, followed by any number of `b` or `c`"*.

```
pattern ──► Lexer ──► Parser ──► Thompson ──► NFA ──► (Subset construction) ──► DFA
"a(b|c)*"   tokens      tree      building   machine                             faster machine
```

### Stage 1 — Lexer (`lexer.py`)

The lexer reads the pattern one character at a time and groups the characters
into **tokens** — labeled pieces that are easier to work with.

```
a ( b | c ) *   →   LITERAL(a)  LPAREN  LITERAL(b)  PIPE  LITERAL(c)  RPAREN  STAR  EOF
```

(`EOF` just means "end of the pattern".)

### Stage 2 — Parser (`Parser.py`)

The parser reads the tokens and figures out the **structure** of the pattern:
which operators apply to what. For example, in `a(b|c)*` the `*` applies to the
whole group `(b|c)`, not just to `c`. The result is a tree called an
**AST** (Abstract Syntax Tree). The node types are defined in `ast_nodes.py`.

```
Concat(Literal('a'), Star(Alt(Literal('b'), Literal('c'))))
```

As a picture:

```
        Concat
        /    \
   Literal   Star
     'a'       |
              Alt
             /   \
        Literal   Literal
          'b'       'c'
```

The parser uses **recursive descent**, a technique where each level of priority
has its own function. From lowest to highest priority:

| Level          | Handles                  | Function           |
|----------------|--------------------------|--------------------|
| expression     | `\|` (or)                | `parse_expression` |
| term           | things next to each other | `parse_term`       |
| factor         | `*` `+` `?`              | `parse_factor`     |
| atom           | letters, `.`, `\d`, `( )` | `parse_atom`       |

That is why `ab|cd` means "`ab` or `cd`" and not "`a`, then `b` or `c`, then `d`".

### Stage 3 — Thompson's construction (`thompson.py`)

Now the tree is turned into a **machine** called an **NFA**
(Non-deterministic Finite Automaton). An NFA is just:

- a set of **states** (think of them as circles),
- **arrows** between states, labeled with the character that must be read to
  follow them,
- a **start state**,
- one or more **accepting states** (if you finish there, the text matches).

*Thompson's construction* gives a small ready-made machine for every kind of
node and snaps them together:

- `Literal('a')` → two states with one arrow labeled `a`
- `Concat` → connect the first machine's end to the second machine's start
- `Alt` (`|`) → a new start that can go into either machine
- `Star` (`*`) → arrows that let you skip the machine or loop back through it

Some arrows are **epsilon (ε) transitions**: arrows that can be followed
*without reading any character*. They are the "glue" between the small machines.
In the code, an epsilon arrow is stored with the label `None`.

For `a(b|c)*` this produces an NFA with 10 states (numbered 0–9). State `0` is
the start and state `9` is the accepting state.

### Stage 4 — Matching with the NFA (`nfa.py`)

To check a text, we run it through the machine, one character at a time. Because
an NFA can be in **several states at once**, we keep track of a *set* of current
states.

Example: does `a(b|c)*` match `abc`?

| Step          | Character read | Set of current states        | Contains accept state `9`? |
|---------------|----------------|------------------------------|----------------------------|
| start         | —              | `{0}`                        | no                         |
| read `a`      | `a`            | `{1, 2, 4, 6, 8, 9}`         | yes (so `a` alone matches) |
| read `b`      | `b`            | `{2, 3, 4, 6, 7, 9}`         | yes                        |
| read `c`      | `c`            | `{2, 4, 5, 6, 7, 9}`         | **yes → match!**           |

After each character we also add every state reachable through epsilon arrows
(this is called the **epsilon closure**, `epsilon_closure` in `nfa.py`). At the
end, if the set contains an accepting state, the text matches.

### Stage 5 — Converting the NFA to a DFA (`subset_construction.py`, `dfa.py`)

A **DFA** (Deterministic Finite Automaton) is a simpler kind of machine: from
every state, each character leads to **exactly one** next state. There is
always only one "current state", so running it is fast and easy.

Every NFA can be converted into an equivalent DFA with the **subset
construction** algorithm:

1. Remove epsilon arrows (`eliminate_epsilon_transitions`).
2. Treat every *set* of NFA states as a single DFA state.
3. Work out where each possible character leads from each set
   (`convert_to_dfa`).

For `a(b|c)*` the DFA has 5 states. Matching a text is then just following one
arrow per character, and checking at the end whether you stopped in an
accepting state.

The DFA also handles `.`, `\d`, `\w` and `\s` by sorting input characters into
groups (digit, word character, space, newline, other) so it doesn't need an
arrow for every possible character.

**Why have both?** The NFA is quicker to build; the DFA is quicker to run. In
this project they always give the same answer, and the tests check that.

---

## Project structure

```
regex-engine/
├── lexer.py                 # Stage 1: pattern text  -> tokens
├── Parser.py                # Stage 2: tokens        -> AST (tree)
├── ast_nodes.py             #          the node classes used by the AST
├── thompson.py              # Stage 3: AST           -> NFA
├── nfa.py                   # Stage 4: the NFA class and its matching
├── subset_construction.py   # Stage 5: NFA           -> DFA
├── dfa.py                   #          the DFA class and its matching
├── main.py                  # connects all stages; command line tool
├── tests/
│   └── test_regexengine.py  # unit tests
├── README.md
└── .gitignore
```

| File                     | What it does                                                         |
|--------------------------|----------------------------------------------------------------------|
| `lexer.py`               | `tokenize(pattern)` splits a pattern into tokens                     |
| `Parser.py`              | `Parser(tokens).parse()` builds the AST                              |
| `ast_nodes.py`           | `Literal`, `Concat`, `Alt`, `Star`, `Plus`, `Question`, `Dot`, ...   |
| `thompson.py`            | `thompson(ast)` builds an NFA                                        |
| `nfa.py`                 | `NFA` class, with `accepts(text)`                                    |
| `subset_construction.py` | `eliminate_epsilon_transitions(nfa)` and `convert_to_dfa(nfa)`       |
| `dfa.py`                 | `DFA` class, with `accepts(text)`                                    |
| `main.py`                | `compile_regex(...)`, `full_match(...)` and the command line tool    |

### The whole pipeline in code

This is what `main.py` does internally. You can use the stages one by one if you
want to explore:

```python
from lexer import tokenize
from Parser import Parser
from thompson import thompson
from subset_construction import eliminate_epsilon_transitions, convert_to_dfa

tokens = tokenize("a(b|c)*")             # Stage 1
ast = Parser(tokens).parse()             # Stage 2
print(ast)                               # Concat(Literal('a'), Star(Alt(...)))

nfa = thompson(ast)                      # Stage 3
print(nfa.accepts("abcbc"))              # Stage 4 -> True

dfa = convert_to_dfa(eliminate_epsilon_transitions(nfa))   # Stage 5
print(dfa.accepts("abcbc"))              # True
```

---

## Running the tests

```bash
python -m unittest discover tests
```

The tests cover:

- every supported feature (literals, `|`, `*`, `+`, `?`, groups, `.`, `\d`, `\w`, `\s`, escapes),
- error cases (unbalanced parentheses, trailing backslash, ...),
- both the NFA and the DFA,
- a **random test** that generates a few hundred patterns and checks that this
  engine gives the same answer as Python's built-in `re` module.

---

## Known limitations

- **Full match only.** The entire text must match the pattern. There is no
  "find a match somewhere inside the text" function yet.
- **Not supported yet by the parser:** character sets (`[a-z]`), anchors
  (`^`, `$`) and counted repetition (`{2,5}`). The lexer already recognises these
  symbols, and `thompson.py` can already build NFAs for anchors and repetition —
  only the parser part is missing.
- Anchors are not supported when converting to a DFA.
- No capture groups, backreferences or lazy quantifiers (`*?`).
- Only a few escapes are special (`\d`, `\w`, `\s`). Any other escaped
  character is taken literally, so `\n` means the letter `n`, not a newline.

## Ideas for the future

- [ ] Parse character sets like `[a-z]` and `[^0-9]`
- [ ] Parse anchors `^` and `$`
- [ ] Parse counted repetition `{n}`, `{n,m}`, `{n,}`
- [ ] A `search()` function that finds a match inside a longer text
- [ ] Draw the NFA/DFA as a diagram (for example with Graphviz)
- [ ] DFA minimization

## Want to learn more?

These are the ideas this project is built on:

- **Regular expressions & finite automata** — the theory that proves every
  regex can be turned into a machine
- **Thompson's construction** — the algorithm that turns a regex into an NFA
- **Subset construction** (powerset construction) — NFA to DFA
- **Recursive descent parsing** — the parsing technique used in `Parser.py`

A great article to read next: *"Regular Expression Matching Can Be Simple And
Fast"* by Russ Cox, which explains why this NFA/DFA approach is used in
real-world tools.
