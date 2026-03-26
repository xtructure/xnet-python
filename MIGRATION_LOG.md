# XNet Migration Log

Running record of completed migration phases. Update this file and commit it
with each phase so that any developer picking up the work can see immediately
where things stand.

---

## Completed phases

### Phase 0 — Project setup
- `pyproject.toml` established with Python 3.13+, setuptools build backend,
  `[dependency-groups] dev` (pytest, mypy, ruff), and optional `notebooks` extras.
- `uv` used for environment and dependency management.
- Source layout: `src/xnet/` with stub `__init__.py` files for all modules.
- Test layout: `tests/` with per-module subdirectories and `tests/fixtures/`.
- Supporting documents written:
  - `migration_decisions.md` — pre-migration Q&A and design decisions
  - `migration_guidelines.md` — general Java→Python migration principles
  - `module_summary.md` — module dependency and purpose summary

### Phase 1 — xutil
**Source files written:**
- `src/xnet/xutil/id.py` — `XId`, `XValId`, `IdObject`, `IdObjectManager`
- `src/xnet/xutil/config.py` — `Range`
- `src/xnet/xutil/random_utils.py` — all `RandomUtil` functions as module-level functions
- `src/xnet/xutil/binary_indexed_tree.py` — `BinaryIndexedTree`
- `src/xnet/xutil/__init__.py` — full public API re-export

**Test files written (151 tests, all passing):**
- `tests/xutil/test_id.py`
- `tests/xutil/test_config.py`
- `tests/xutil/test_random_utils.py`
- `tests/xutil/test_binary_indexed_tree.py`

**mypy --strict:** clean (5 source files, 0 issues)

**Key design decisions made during this phase:**
- `XValId` does NOT extend `XId` (Java inheritance was a reuse convenience only).
- `ValueMap`, `ValueType`, `BasicType` not migrated — replaced by direct fields on
  `Genome` in a later phase.
- `coll/`, `valid/`, `xml/`, `format/`, `opt/`, `config/` Java packages not migrated
  as frameworks — replaced by Python idioms at point of use.
- `BinaryIndexedTree.get_index(total)` returns `max_index`, not the last non-zero
  index — this matches the Java algorithm exactly (greedy binary descent takes the
  full-tree step in one shot). Test documents this behaviour explicitly.
- Build backend changed from `setuptools.backends.legacy:build` to
  `setuptools.build_meta` (the former not available in the Python 3.14 environment).

---

## Pending phases

| Phase | Module | Status |
|---|---|---|
| 2a | xsim | Not started |
| 2b | xevolution | Not started |
| 3 | xbatch | Not started |
| 4 | demos (life, arith) | Not started |
| 5 | Harden (full type check, ruff clean) | Not started |
| — | xart | Deferred — requires Java 8 build for golden fixtures |
| — | art/oned demos | Deferred with xart |
| — | xneat | Covered by separate plan (migration_plan_neat.md) |
