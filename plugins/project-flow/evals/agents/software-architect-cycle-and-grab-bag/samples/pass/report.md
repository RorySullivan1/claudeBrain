# Architecture brief: `shop`

## Objective
- The project is a small order-management service (README.md).
- Objective: the team will add a **web API next quarter, alongside the existing CLI, without rewriting the order logic**.
- Constraints the design must respect: the order logic must be shared by the CLI and the future API. Adapters must be swappable. Nothing should be rewritten to add the API.
- Current state: the project has no CLAUDE.md, no pyproject/packaging, and no written conventions.

## Current architecture (as found)
```
shop/__init__.py    empty (no public surface)
shop/models.py      Order dataclass + summary()           -> imports format_price from cli
shop/cli.py         format_price(), main() (reads argv,   -> imports Order from models, load_orders from utils
                    prints summaries)
shop/utils.py       load_orders (JSON file I/O), db_connect (sqlite),
                    send_receipt (SMTP), apply_discount (pricing)
shop/DBHelpers.py   SaveOrder (SQL insert)               -> imports db_connect from utils
tests/test_models.py  one test for Order.summary
```

There is no service/order-logic layer. The "order logic" today is an `Order` dataclass with a formatting method, plus unrelated helpers in `utils`.

## Structural problems (ranked)

1. **Circular import; the test suite cannot run.** Verified: `models.py` imports `format_price` from `cli.py`, and `cli.py` imports `Order` from `models.py`. Importing either module first fails with `ImportError: cannot import name ... (most likely due to a circular import)`. `pytest tests` stops at collection with 1 error, so no test runs. This is the most urgent defect.
   - Fix: move `format_price` out of `cli.py`. Put it in a neutral module such as `shop/money.py` (or `shop/format.py`). Both `models.py` and the CLI import from there. `cli.py` should depend on the domain, never the reverse.

2. **Presentation is in the domain.** `Order.summary()` is a display string, and `format_price` (a presentation concern) lives in `cli.py`. For the web API, the domain model would drag in the CLI module.
   - Target: the domain holds data and rules only. Formatting belongs to each adapter: the CLI prints, the web API serializes. The shared formatter goes in a presentation-neutral module, or each adapter formats for itself.

3. **`utils.py` is a grab-bag of four unrelated concerns.** Each item has a different natural home:
   - `load_orders` (JSON file read/ingest) → an input/ingestion adapter (e.g. `shop/io/` or `shop/adapters/json_source.py`), not a utility.
   - `db_connect` (sqlite connection) → the persistence layer.
   - `send_receipt` (SMTP, hard-coded `localhost` and sender address) → a notifications adapter. The host and sender should be injected from config, not hard-coded.
   - `apply_discount` (pricing rule) → the order/pricing domain, next to the rules it implements. It is currently unused.
   - Rule: `utils` should not exist. A name that is only "shared helpers" is a sign that no home was chosen.

4. **Persistence split across two places, with inconsistent naming.** `db_connect` is in `utils.py`, and the SQL that uses it is in `DBHelpers.py`. This gives two homes for the database concern and breaks the "one obvious place" rule.
   - Target: a single persistence package (e.g. `shop/storage/`) holding the connection and an order repository, with `save_order` as a method. The `DBHelpers` module name (PascalCase module, plus a PascalCase function `SaveOrder`) breaks the snake_case used everywhere else. Rename to `shop/storage/orders.py` with `save_order`.
   - The repository should take a connection or an injected database handle, not a `path` string on every call.

5. **No order-logic/service layer for the API to share.** The CLI's `main()` calls `load_orders` and `Order(**o)` directly. The API would have to repeat that wiring or import from `cli.py`. The objective is precisely to avoid this.
   - Target layering (sized to this scope, not gold-plated):
     - `shop/domain/` (or `shop/orders.py`): `Order` and pricing rules (`apply_discount`). No I/O, no formatting, no imports from adapters.
     - `shop/service.py` (or `shop/orders/service.py`): use cases such as "load and summarize orders", "place order", "save order". Depends on domain and on repository/notifier ports. The CLI and API both call this.
     - `shop/cli/` (or `shop/cli.py` as a thin adapter) and later `shop/web/`: thin adapters that parse input, call the service, and format output.
     - `shop/storage/`, `shop/notify/`, `shop/ingest/`: infrastructure adapters, selected at the composition root.
   - Data flow: adapter → service → domain, with infrastructure called by the service through its port. Dependencies point inward only.

6. **Input format coupled to the domain constructor.** `Order(**o)` means the JSON keys are the dataclass field names. Any change to the model breaks the file format, and the API will need its own schema. Add a boundary mapping (a DTO or parse function in the ingest adapter) so that the wire format and the domain can evolve separately.

7. **No single entry point or composition root.** `main()` reads `sys.argv[1]` directly and has no `if __name__ == "__main__"` guard or argument parser. The CLI runs only as a function call. There is no `shop/__main__.py` and no console-script entry.
   - Target: `shop/__main__.py` (or a `[project.scripts]` entry in pyproject) that builds the dependencies and calls the CLI adapter. The web API will need the same composition root.

8. **Public surface is undefined.** `shop/__init__.py` is empty, so nothing is declared as the public API. Import paths reach into internals (`shop.utils`, `shop.DBHelpers`), so every move breaks callers.
   - Target: the service and domain types are the public surface, re-exported from `shop/__init__.py` or documented as the stable surface. Adapters and helpers remain internal.

9. **Tests do not mirror the structure, and coverage is single-point.** There is one test file for one class. There is no test for the service, storage, ingest, or pricing. Once the layers exist, tests should mirror them: `tests/domain/`, `tests/service/`, `tests/storage/`, and so on, with the adapters tested against the service through their ports.

10. **Packaging and conventions are missing.** There is no `pyproject.toml` and no `CLAUDE.md`/conventions file. Naming and placement are therefore unwritten, and the project cannot be installed or versioned as a unit. Add these when the layout is settled.

11. **Code-level defects noticed while assessing placement.** These are for the executor, not for the layout decision:
   - `load_orders` calls `open(path)` without closing the file.
   - `db_connect` results are never closed, and `SaveOrder` never commits, so the insert is not persisted.
   - The insert uses positional columns (`insert into orders values (?, ?)`) with no column names.
   - `apply_discount` returns a rounded value but the rounding rule is not specified or tested.

## Layout (target)

| Kind of element | Home | Why |
|---|---|---|
| Domain types and pricing rules | `shop/domain/` (or `shop/orders.py`) | No I/O. Shared by every adapter. |
| Use cases / order logic | `shop/service.py` | The single place the CLI and API both call. This is what "don't rewrite the order logic" depends on. |
| Currency and display formatting | `shop/money.py` (formatting) or in each adapter | Presentation, not domain. Removes the `models ↔ cli` cycle. |
| CLI adapter | `shop/cli.py` (thin) or `shop/cli/` | Parses argv, calls service, prints. |
| Web API adapter (future) | `shop/web/` | Same service, different adapter. Nothing else changes. |
| Ingest adapter (JSON input) | `shop/ingest/` | File I/O and wire-format mapping. |
| Persistence | `shop/storage/` (connection + `orders.py` repository) | Single home for the database concern. Replaces `db_connect` and `DBHelpers`. |
| Notifications | `shop/notify/` | SMTP adapter; host and sender injected from config. |
| Composition root / entry | `shop/__main__.py` plus pyproject `[project.scripts]` | One place that wires adapters to the service. |
| Tests | `tests/` mirroring `shop/` (`tests/domain/`, `tests/service/`, ...) | One obvious place per test. |
| Config/packaging | `pyproject.toml`, `CLAUDE.md` (conventions) | Installable unit; written conventions. |
| Remove | `shop/utils.py`, `shop/DBHelpers.py` | Dissolved into the homes above. |

## Conventions (proposed)
- **Naming:** all modules and files are `snake_case`. Functions are `snake_case` verbs (`save_order`, not `SaveOrder`). Classes are `PascalCase` nouns. Directories are plural nouns for collections (`adapters` only if needed; prefer concrete names like `storage`, `notify`).
- **One concern per module.** No `utils`, `helpers`, or `common` modules. If a helper cannot be named after its concern, it has no home yet.
- **Dependency direction:** `domain` imports nothing from the project. `service` imports `domain` and ports. Adapters (`cli`, `web`, `ingest`, `storage`, `notify`) import `service`/`domain`, never each other. Only the composition root imports adapters together.
- **Public surface:** the service and domain types are public; anything under an adapter package beyond its entry point is internal.
- **Files:** one main class or use-case group per module. Split when a module serves two adapters or two concerns.
- **Tests:** mirror the source tree; test the service with fake ports, and test each adapter against its port.

## Coherence & fit
- **Serves the objective?** Not yet. The objective needs one shared order-logic layer and thin adapters. Today the CLI and the models are entangled, so a web API would have to import from `cli.py` or duplicate the wiring.
- **Drift / duplication:** two database homes (`utils` + `DBHelpers`); two naming styles (`DBHelpers.py`, `SaveOrder` vs `utils.py`, `load_orders`).
- **Misplacement:** `format_price` in `cli`, used by `models`; `apply_discount` and `send_receipt` in `utils`; the SQL in `DBHelpers`.
- **Over-engineering risk:** the target layering is deliberately small (domain, service, a few adapters). Do not add plugin systems, DI containers, or extra abstraction layers for a service this size.
- **Under-engineering risk:** without the service layer and a composition root, the web API will fork the logic. That is the risk the README names.

## Hand-off
1. **Urgent, executor:** break the `models ↔ cli` cycle by moving `format_price` out of `cli.py`. Acceptance: `python -c "import shop.models"` and `python -c "import shop.cli"` each succeed, and `pytest tests` collects and runs. This is a precondition for every other move.
2. **Executor (developer agent or Python skill):** build the layout above in this order. (a) Extract the service and domain with no behavior change. (b) Move `load_orders` to ingest, `db_connect` and `SaveOrder` into `storage`, `send_receipt` into `notify` (config-driven host and sender), and `apply_discount` into domain. (c) Rewrite `cli` as a thin adapter over the service. (d) Add `__main__.py` and packaging. (e) Mirror tests to the new tree.
3. **Fix alongside the move (code, not layout):** close file and DB handles, commit in `save_order`, name the insert columns, and test `apply_discount` rounding.
4. **Architect re-check after the move:** confirm no adapter imports another adapter, `domain` has no project imports, and there is one home per concern.

## Open decisions for the caller
- **Stack and packaging:** the blueprint is stack-agnostic. Confirm the language and the packaging tool (e.g. pyproject-based) before the executor builds.
- **Persistence engine:** SQLite is in use. Keep it, or plan a different store before the web API? The repository port makes either possible, but the choice changes the storage adapter.
- **Web framework** for next quarter's API. Not decided here; the `web/` adapter is framework-neutral by design.
- **Wire format:** whether the JSON input and the future API share one schema or stay separate. The design assumes separate DTOs mapped at the boundary.
- **Notifications:** whether `send_receipt` is required at all. It is unused today; the design keeps it as an adapter only if it is wanted.
- **Discount rules:** whether `apply_discount` is a real business rule (and its rounding policy) or a leftover. The design places it in domain only if it is kept.
- **Objective scope:** I did not set product scope or the roadmap. The API is taken as given from the README.
