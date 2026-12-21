---
name: coding-standards
description: >-
  Load before reviewing or refactoring code for quality in any language: naming, readability,
  error handling, types, code smells, house standards.
---

# Coding Standards & Best Practices

The conventions that hold in any stack. This skill is the **shared floor, not a language
playbook**: each rule is stated once, with a short per-language note only where the rule
takes a different form in that language. For a stack with no skill of its own, apply this
floor together with that language's official style guide.

For stack-specific depth, use the dedicated skills instead, where their plugin is enabled:

- python-dev's **`python-development`** (new Python), **`python-review`** (bugs, security
  and the Python traps such as mutable defaults and bare `except:`) and
  **`python-maintenance`** (debugging, refactoring, modernizing).
- vsto-office's **`vsto-development`**: C#/VB.NET Office add-ins and the Office object model.
- vba-office's **`vba-development`**: VBA, which has its own comment and error-handling rules.

## Scope Boundaries

When to reach for this skill is the frontmatter `description`'s job; it is not
restated here. What that field cannot carry is the negative half:

Do **not** use this skill as the primary source for:

- deep framework architecture (web request pipelines, UI frameworks, Office interop)
- backend service/repository layering or database design
- language traps and idioms that a language skill covers (defer to it by name)

## Code Quality Principles

1. **Readability first.** Code is read far more often than it is written. Prefer clear
   names and self-documenting code over comments. Let the stack's standard formatter own
   formatting, with its config committed (`.editorconfig` + `dotnet format`, `ruff format`,
   Prettier).
2. **KISS.** The simplest solution that works. Easy to understand beats clever.
3. **DRY.** Extract common logic into well-named functions, but don't abstract before the
   duplication is real.
4. **YAGNI.** Don't build for requirements that haven't arrived. Avoid speculative
   generality; refactor when the need is real.

## Naming

- Names say what a thing is or does: `market_search_query`, not `q`.
- Booleans read as a question: `is_authenticated`, `has_items`.
- Functions and methods start with a verb: `fetch_market_data`, `IsValidEmail`.
- Follow the language's case convention exactly; mixed conventions in one codebase are a
  finding.

| Language | Convention |
|---|---|
| C# | `PascalCase` for types, methods, properties and public members; `camelCase` for locals and parameters; `_camelCase` for private and internal instance fields (`s_camelCase` when static); `PascalCase` for constants, private ones too; `I` prefix for interfaces |
| Python | `snake_case` for functions, variables and modules; `PascalCase` for classes; `UPPER_SNAKE` for constants |
| TypeScript / JavaScript | `camelCase` for variables and functions; `PascalCase` for classes, types, interfaces and components |

## Immutability (CRITICAL)

Prefer new values over in-place mutation, which makes change-tracking and concurrency far
safer. Never mutate a collection or object that other code holds; build a new one.

- **C#:** `record` types with `with` expressions, `init`-only and `readonly` members,
  `System.Collections.Immutable`.
- **Python:** `@dataclass(frozen=True)` with `dataclasses.replace`, and new collections
  (`[*items, new_item]`) over `append` on shared state.
- **TypeScript:** `readonly` and `Readonly<T>`, spread copies (`{ ...user, name }`).

## Error Handling

Handle failures explicitly; never swallow errors silently.

- Catch the **narrowest** exception that fits, and only where you can act on it.
- Preserve the cause when you wrap: C# passes the inner exception, Python uses
  `raise … from`, JavaScript passes `new Error(message, { cause })`.
- Log through the logging framework, not `Console.Write`, `print` or `console.log`.
- Define domain exceptions instead of throwing a bare `Exception` or `Error`.
- A catch-all that returns `null` or a default hides the bug that caused it.

## Async / Concurrency

Run independent work in parallel; await in sequence only when there is a real dependency
(C# `Task.WhenAll`, Python `asyncio.gather`, JavaScript `Promise.all`). Never start async
work whose errors nobody observes: no C# `async void` outside event handlers, no
fire-and-forget Python coroutine or task, no unawaited JavaScript promise.

## Type Safety

Make types explicit and turn the checker on: C# `<Nullable>enable</Nullable>`, Python
type hints checked by `mypy` or `pyright`, TypeScript `strict`. Model a closed set with an
enum or a literal union. Reach for the escape hatches (`dynamic`/`object`, `Any`, `any`)
only at true boundaries, and comment why.

## Input Validation

Validate untrusted input once, at the boundary, against a declared schema, and pass only
validated values inward (C# DataAnnotations, Python pydantic, a schema library in
TypeScript).

Per-language traps:

- **C# positional records:** an attribute on a positional record parameter lands on the
  constructor parameter unless it carries a `property:` target, and
  `Validator.ValidateObject` reads the attributes on the properties. Without the target,
  validation can silently pass everything. Write `[property: Required]`, or declare a
  non-positional record.
- **C# on .NET Framework:** `MinLengthAttribute` historically handled only arrays and
  strings; counting other collections is modern-.NET behaviour. Verify `[MinLength]` on an
  `IReadOnlyList<T>` against your target framework.
- **pydantic v2:** `Field(min_length=1)` bounds any iterable, so it also enforces a
  non-empty list.

## File Organization

- Group by role (entry points, business logic, data access, models, helpers) and keep the
  layout predictable from one module to the next.
- Tests mirror the source layout.
- Follow the language's file convention: C# uses one public type per file named for it
  (`MarketRepository.cs`, `IMarketRepository.cs`); Python uses `snake_case` modules with
  tests prefixed `test_` (`market_repository.py`, `test_market_repository.py`).

## Comments & Documentation

Explain **why**, not **what**: the code already says what.

```python
# PASS: why
# Exponential backoff avoids hammering the API during outages.
delay = min(1000 * 2 ** retry_count, 30_000)

def search_markets(query: str, limit: int = 10) -> list[Market]:
    """Search markets by semantic similarity.

    Args:
        query: Natural-language search query.
        limit: Maximum number of results.

    Returns:
        Markets sorted by similarity score, highest first.

    Raises:
        DataFetchError: If the embedding service is unavailable.
    """
    ...

# FAIL: noise
count += 1  # increment counter
```

Document public APIs in the language's doc form (docstrings, C# `///` XML doc comments,
TSDoc `/** */`); skip comments that restate code. VBA has no doc-comment form; see
vba-office's `vba-development` § Comments.

### How much, by scope

That rule is a floor — it says a docstring must exist. This is the ceiling, and it is
deliberately scope-dependent, because the length that is right for a class is wrong for
a function:

| Scope | Rule |
|---|---|
| **File top** | The file's *purpose* — what it is for, not how it came to be |
| **Class** | May be verbose. This is where a design decision belongs |
| **Function** | Limited but descriptive: what it does, its contract, its surprises |
| **Inline** | The non-obvious only — a notice, a trap, a *why* the code cannot say |
| **A documented constant** | Its own scope, not inline prose. A language that has a form for documenting a public constant (Python's `#:`, a doc comment) is asking for a docstring, and it is budgeted like one |
| **Emitted output** | An HTML template, a CSS bundle, a generated header: its comments reach the consumer and cost bytes there. A higher bar, not the same one. What the build *compiles away* is free; what it *emits* is not |

The test is **contract, not history**. The Python example above runs twelve lines and
every one is contract — what it takes, what it returns, what it raises. A six-line
docstring recounting which change introduced a parameter is the longer of the two,
because none of it tells a caller anything.

**No line counts here, on purpose.** A cap that fits one codebase is wrong for the
next, so numbers belong in a project's own check rather than in a cross-project
standard. What travels is the shape.

Prose that overruns its scope is usually misplaced rather than unwanted, and the
reasoning in a mature codebase is load-bearing — it is why a bad idea does not come
back. Route it with claudebrain's **`knowledge-router`** rather than discarding it or letting it
bloat the nearest docstring: cutting a docstring by *moving* its content is the goal,
cutting it by losing the content is a regression that looks like progress.

## Performance

Optimize where it's measured, not speculatively.

- Compute an expensive result once and cache it when it is pure and repeated.
- Stream large data (generators, `IEnumerable` with `yield`, async iterators) instead of
  materializing it.
- Enumerate a query once, and select only the columns or fields you use.

## Testing

- **Arrange / Act / Assert:** one setup, one action, the assertions, in that order.
- **Names state behaviour:** `returns_empty_list_when_no_markets_match`, not `test_search`
  or `Works`.
- **Parameterize input variations** instead of copying tests: xUnit `[Theory]` +
  `[InlineData]`, `pytest.mark.parametrize`, Jest or Vitest `test.each`.

## Code Smell Detection

- **Long functions:** split by responsibility into small, named steps.
- **Deep nesting:** replace arrow code with guard clauses and early returns.
- **Magic numbers:** name them (`MAX_RETRIES = 3`).
- **Duplicated logic:** extract it once it is real duplication.
- **Boolean or positional flag parameters:** split the function or pass a named option.
- **Mutable global state.**
- **Escape-hatch types** (`dynamic`/`object`, `Any`, `any`) spreading through a module.

---

**Remember:** clear, maintainable code is what makes rapid development and confident
refactoring possible. Every stack-specific skill builds on this floor.
