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

### Phase 2a — xsim
**Source files written:**
- `src/xnet/xsim/clock.py` — `Phase` (IntEnum), `STANDARD_PHASES`, `SimTime`
- `src/xnet/xsim/component.py` — `Component` (ABC with phase-dispatch and border hooks)
- `src/xnet/xsim/border.py` — `Address`, `Border`, `Transform`
- `src/xnet/xsim/simulation.py` — `Simulation`, `SimulationState`, `SimulationListener`, `IllegalStateError`
- `src/xnet/xsim/terminator.py` — `Terminator` (ABC), `TickTerminator`, `DataTerminator`
- `src/xnet/xsim/reporter.py` — `Reporter` (ABC)
- `src/xnet/xsim/__init__.py` — full public API re-export

**Test files written (105 tests, all passing):**
- `tests/xsim/test_clock.py`
- `tests/xsim/test_component.py`
- `tests/xsim/test_border.py`
- `tests/xsim/test_simulation.py`
- `tests/xsim/test_terminator.py`
- `tests/xsim/test_reporter.py`

**mypy --strict:** clean (7 source files, 0 issues)

**Key design decisions made during this phase:**
- Java threading (`SimulationThread`, `ReentrantLock`, `Condition`) dropped entirely.
  `run()` loops synchronously; `step()` executes one full tick and returns.
- `Phase` is `IntEnum` (not `Enum`) to give natural ordering for `SimTime`'s
  `order=True` dataclass comparison.
- `Component.update(time)` dispatches to phase methods; the UPDATE-phase callback
  is named `do_update()` (not `update()`) to avoid shadowing the dispatcher.
- `TickTerminator` accesses `sim.tick` directly (no border needed); condition is
  evaluated in `clean_up()`. When it fires during tick N's CLEAN_UP, `sim.tick`
  stays at N (the tick counter increments only after all phases complete).
- GUI (`xsim/gui/` package — Swing) not migrated; visualization deferred to
  Jupyter notebooks per the plan.

### Phase 2b — xevolution
**Source files written:**
- `src/xnet/xevolution/genome.py` — `Genome`, `GENOME_BASE_ID`
- `src/xnet/xevolution/population.py` — `Population`, `POPULATION_BASE_ID`
- `src/xnet/xevolution/config.py` — `EvolutionConfig` (frozen dataclass)
- `src/xnet/xevolution/operator.py` — `MutateOperator`, `CrossoverOperator` ABCs,
  `OperatorSelecter` (roulette wheel with removal-until-reset), `GenomeFactory`,
  `CopyMutateOperator`, `CopyCrossoverOperator`, `OperationFailed`
- `src/xnet/xevolution/evolution.py` — `GenomeDecoder`, `EvaluationStrategy`,
  `SurvivalFilter`, `SimpleGenerationalSurvivalFilter`, `ReproductionStrategy`,
  `EvolutionStrategy`
- `src/xnet/xevolution/persistence.py` — JSON population serialisation/deserialisation
- `src/xnet/xevolution/__init__.py` — full public API re-export

**Test files written (115 tests, all passing):**
- `tests/xevolution/test_genome.py`
- `tests/xevolution/test_population.py`
- `tests/xevolution/test_config.py`
- `tests/xevolution/test_operator.py`
- `tests/xevolution/test_evolution.py`
- `tests/xevolution/test_persistence.py`

**mypy --strict:** clean (24 source files, 0 issues)

**Key design decisions made during this phase:**
- Java's `ValueMap`/`XValId` attribute system collapsed to direct fields on `Genome`
  (`fitness`, `complexity`, `eval_count`, `age`, `death_mark`). No dynamic attribute map.
- Java's `GeneticsFactory<D>` replaced by `GenomeFactory = Callable[[int, object], Genome]`.
- Java's `EvolutionFieldMap` + `AbstractEvolutionConfiguration` collapsed to
  `EvolutionConfig` frozen dataclass with `population_size`, `mutation_probability`,
  `termination_condition`.
- Java's `Condition.isSatisfiedBy(strategy)` / `isSatisfiedBy(population)` replaced by
  `EvolutionStrategy.is_terminated(population)` — subclasses override for custom logic.
- XML persistence replaced with JSON; files named `Population{age}.json` (was `.xml`).
- Java's threading (`ReentrantLock`, etc.) not present in xevolution; no changes needed.
- `AbstractSurvivalFilter.markDeadGenomes` default (mark all) implemented as
  `SimpleGenerationalSurvivalFilter` concrete class.
- `GeneticsObject.ByAttribute` Comparator replaced by plain `sorted(..., key=...)`.
- Java's `incrementEvaluationCount` is NOT called in `evaluate_population` (faithful to Java).
- `OperatorSelecter.select()` removes the selected operator from the available pool
  until `reset()` is called — prevents the same operator from dominating one round.

### Phase 3 — xbatch
**Source files written:**
- `src/xnet/xbatch/batch.py` — `Batch`, `BatchGenerator` ABCs
- `src/xnet/xbatch/processor.py` — `BatchProcessor` (synchronous)
- `src/xnet/xbatch/supervisor.py` — `BatchSupervisor`
- `src/xnet/xbatch/world.py` — `Actor`, `World`, `Fitness`, `ActorBatch` ABCs
- `src/xnet/xbatch/__init__.py` — full public API re-export

**Test files written (38 tests, all passing):**
- `tests/xbatch/test_batch.py`
- `tests/xbatch/test_processor.py`
- `tests/xbatch/test_supervisor.py`
- `tests/xbatch/test_world.py`

**mypy --strict:** clean (5 source files, 0 issues)

**Key design decisions made during this phase:**
- Java's multi-threaded `XBatchProcessorImpl` (ReentrantLock, Condition, Thread) replaced
  with a simple synchronous loop: `while batch.has_more_simulations(): sim.init(); sim.run()`.
- `blocking` parameter from Java's `XBatchProcessor.start(batch, blocking)` dropped —
  synchronous execution is always blocking.
- Java's `Condition.isSatisfiedBy(object)` in `XBatchSupervisorImpl` replaced with
  `Callable[[BatchGenerator], bool]`.
- `Actor`, `World`, `Fitness` migrate as ABCs extending `Component` (from xsim).
  `ActorBatch` extends `Batch`. The Java Phase generic `<F>` is dropped.
- `ActorFactory`, `WorldFactory`, `FitnessFactory` nested interfaces not migrated;
  replaced by plain `Callable[[XId], Actor/World/Fitness]` at point of use.

### Phase 4 — demos (arith + life)
**Source files written:**
- `src/xnet/demos/arith/decoder.py` — `Op` enum (PLUS/MINUS/TIMES/DIVIDE), `decode()`,
  `translate()`, `to_number()`, `to_op()`. `EXPRESSION_LENGTH = 58`.
- `src/xnet/demos/arith/operators.py` — `ArithMutateOperator` (per-bit flip at configurable
  rate), `ArithCrossoverOperator` (single-point crossover, 50/50 half selection).
- `src/xnet/demos/arith/experiment.py` — `ArithDecoder` (fitness = 1/(1+|target−result|),
  0 on div-by-zero), `make_genome_factory()`, `make_arith_strategy()`, `make_population()`,
  `run_arith()`.
- `src/xnet/demos/arith/__init__.py` — full public API re-export.
- `src/xnet/demos/life/square.py` — `State` enum (POPULATED/UNPOPULATED), `Square` with
  `calculate()` (snapshot neighbours) and `update(external=0)` (23/3 rule).
- `src/xnet/demos/life/grid.py` — `Grid(Component)` combining Java's `AbstractGrid` +
  `ComponentGrid`; `Grid.random()` and `Grid.from_states()` constructors; `POPULATION_ID`.
- `src/xnet/demos/life/sim.py` — `make_life_sim()` building two grids connected by a
  shared-edge `Border` (bottom row of TOP ↔ top row of BOTTOM, 3-wide diagonal).
- `src/xnet/demos/life/__init__.py` — full public API re-export.

**Test files written (88 tests, all passing):**
- `tests/demos/arith/test_decoder.py`
- `tests/demos/arith/test_operators.py`
- `tests/demos/life/test_square.py`
- `tests/demos/life/test_grid.py`
- `tests/demos/life/test_sim.py`

**mypy --strict:** clean (9 source files, 0 issues)

**Key design decisions made during this phase:**
- Java's `AbstractGrid` + `ComponentGrid` inner `GridDelegate` collapsed to a single
  `Grid(Component)` class with `Grid.random()` / `Grid.from_states()` classmethods.
- `from_states` is row-major (`states[y][x]`), matching Java's serialisation convention;
  internal storage is column-major (`_squares[x][y]`), matching Java's `_squares[x][y]`.
- Border data is accumulated as integer counts in `add_foreign_data()` and consumed in
  `do_update()` then cleared — faithful to Java's `setData()` / `updateAfterHook()` cycle.
- `Op.DIVIDE.apply` uses `int(x / y)` (truncate toward zero) to match Java integer division.
- `ArithEvolutionStrategy` subclasses `EvolutionStrategy` with no override needed; the
  base class `report()` handles optional JSON persistence via `output_dir`.
- GUI components (`ComponentGridVisualization`, `LifeGuiDemo`) not migrated; visualisation
  deferred to Jupyter notebooks per the plan.
- `LifeSim` Java class (extends `AbstractStandardXSimulation`) replaced by plain
  `make_life_sim()` factory function returning a `Simulation`.

### Phase 5 — Harden
**Scope:** full `mypy --strict` + `ruff check` across all 36 source files and all test files.

**Issues fixed (all in test files):**
- 18 unused imports removed by `ruff --fix`
- 2 assigned lambda expressions rewritten as named `def` (E731) in
  `tests/xbatch/test_supervisor.py` and `tests/xevolution/test_config.py`
- 1 unused local variable removed in `tests/xsim/test_terminator.py` (F841)
- `Population` import restored in `test_config.py` after ruff auto-removal
  (needed for the new `def cond(pop: Population)` annotation)

**Final state:**
- `mypy --strict`: 36 source files, 0 issues
- `ruff check`: all checks passed
- `pytest`: 497 tests, 0 failures

---

## Pending phases

| Phase | Module | Status |
|---|---|---|
| 2a | xsim | **Complete** |
| 2b | xevolution | **Complete** |
| 3 | xbatch | **Complete** |
| 4 | demos (life, arith) | **Complete** |
| 5 | Harden (full type check, ruff clean) | **Complete** |
| — | xart | Deferred — requires Java 8 build for golden fixtures |
| — | art/oned demos | Deferred with xart |
| — | xneat | Covered by separate plan (migration_plan_neat.md) |
