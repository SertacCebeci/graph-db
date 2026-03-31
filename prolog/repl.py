"""Interactive Prolog REPL and CLI entry point."""

import sys
from .engine import PrologEngine
from .ast import Variable, Compound, Query
from .parser import Parser, ParseError
from .solver import Solver
from .unifier import apply_substitution


def repl(engine: PrologEngine):
    """Interactive Prolog REPL."""
    print("PyProlog v0.1.0")
    print("Type 'halt.' to exit.\n")

    while True:
        try:
            line = input("?- ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBye!")
            break

        if not line:
            continue

        if line == "halt.":
            print("Bye!")
            break

        # Strip optional ?- prefix (user might paste it)
        if line.startswith("?-"):
            line = line[2:].strip()

        # Allow input without trailing dot
        if not line.endswith("."):
            line += "."

        try:
            query_str = "?- " + line
            clauses = Parser(query_str).parse()
            if not clauses or not isinstance(clauses[0], Query):
                print("Error: not a valid query.")
                continue

            query = clauses[0]
            goals = query.goals

            # Collect original variable names
            original_vars = []
            seen = set()
            for goal in goals:
                engine._collect_variables(goal, original_vars, seen)

            solver = Solver(engine._kb, engine._builtins)
            found = False
            for sub in solver.solve(goals, {}):
                found = True
                if not original_vars:
                    print("true.")
                    break

                bindings = {}
                for var in original_vars:
                    val = apply_substitution(var, sub)
                    if val != var:
                        bindings[var.name] = str(val)

                if bindings:
                    parts = [f"{k} = {v}" for k, v in bindings.items()]
                    print(",\n".join(parts), end="")
                else:
                    print("true", end="")

                # Ask for more solutions
                try:
                    ans = input(" ").strip()
                except (EOFError, KeyboardInterrupt):
                    print()
                    break
                if ans == ";":
                    continue
                else:
                    print()
                    break

            if not found:
                print("false.")

        except ParseError as e:
            print(f"Syntax error: {e}")
        except Exception as e:
            print(f"Error: {e}")


def main():
    """CLI entry point."""
    engine = PrologEngine()

    # Load any files passed as arguments
    files = [arg for arg in sys.argv[1:] if not arg.startswith("-")]
    for filename in files:
        try:
            engine.load(filename)
            print(f"Loaded {filename}")
        except FileNotFoundError:
            print(f"Error: file '{filename}' not found.", file=sys.stderr)
            sys.exit(1)
        except Exception as e:
            print(f"Error loading '{filename}': {e}", file=sys.stderr)
            sys.exit(1)

    repl(engine)


if __name__ == "__main__":
    main()
