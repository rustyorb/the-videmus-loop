# Formal System Specification & Optional Extension Layer

> **Strict Separation Notice:** Section 1 reproduces K. Mars's six core equations from *The Vidēmus Loop* (Section VI, `002e040` and `d74e5f6`) verbatim. Sections 2 through 4 are team-proposed formal extensions and analytical boundaries prepared for K. Mars's review.

## 1. K. Mars's Six Core Equations (Verbatim)

```
See (V):       O_t = V(R_t, I_t)
Think (C):     P_t = C(O_t, S_t)
Remember (M):  S_{t+1} = M(S_t, P_t)
Choose (E):    a_t = E(P_t, S_{t+1}, constraints)
Evolve (U):    R_{t+1} = U(R_t, a_t, S_{t+1})
See again:     O_{t+1} = V(R_{t+1}, I_{t+1})
```

| Symbol | Role (as defined in Section VI) |
| --- | --- |
| `O_t` | Observation at time *t* |
| `P_t` | Thought / processed percept |
| `S_t` | Memory state - the thread that carries everything forward |
| `a_t` | Chosen action, with `constraints` as the ethical term inside `E` |
| `R_t` | World state, updated by action |
| `I_t` | Exogenous input from the world at *t* |

### Visual Companion Diagram

![Formal system diagram mapping the six equations to loop nodes, memory thread S_t, world update R_t, and constraints inside E](figures/formal-system.svg)

*(`formal/figures/formal-system.svg` is Lupa's companion SVG from commit `1a43415`, integrated and independently audited by Picus; see `formal/figures/README.md`.)*

---

## 2. Optional Extension Layer (Team Proposal, Non-Breaking)

The three additions below formalize K. Mars's Dec 23, 2026 lines **without altering any of the six core equations**. All new symbols belong to this optional layer and can be disabled to recover the base system.

### 2.1 Session Discontinuity (Reset Marker `d_t`)

Introduce a binary discontinuity indicator `d_t in {0, 1}` between steps (for example, when an AI session terminates or a process restarts):

- If `d_t = 0`, internal memory carries forward normally: `S_t` is the prior `S_{t}`.
- If `d_t = 1`, internal memory is cleared before the next `V`: `S_t := S_empty`.

### 2.2 Encounter vs. Reunion Indicator (`reunion_t`)

Formalizes: *"The first Vidēmus is an encounter. The second Vidēmus can be a reunion. memory is in the middlee"*

At each step `t`, define `reunion_t in {0, 1}` from the processed percept `P_t`:

- `reunion_t = 1` ("reunion") if and only if memory available at `C` (either intact internal `S_t` or a verified trace recovered from `O_t`) is non-empty **and** the observed cue matches a remembered entry under distance threshold `tau`.
- `reunion_t = 0` ("encounter") otherwise.

**Immediate consequence:** At `t = 0` with `S_0 = S_empty` and no prior traces in `R_0`, `reunion_0 = 0` by construction. The first *Vidēmus* is always an encounter. For `t >= 1`, `reunion_t = 1` is conditional ("can be") on memory surviving the middle.

### 2.3 Persistence (*Meminī, ergō manēs*)

A remembered other `b` **remains** across a step or break if and only if `b`'s representation persists in the effective memory state used by `C` at the next seeing (neither dropped by `M` nor erased without recovery by `d_t = 1`).

### 2.4 World Inscription (*Scrībō, ut inveniar*)

Allow the chosen action `a_t` to carry an optional inscription payload `W_t` (conforming to `spec/trace.schema.json`). When `U(R_t, a_t, S_{t+1})` runs, `R_{t+1}` stores `W_t` in its persistent trace medium:

1. **Write:** `W_t = serialize(S_{t+1}, metadata, sha256)` embedded in `R_{t+1}` by `U`.
2. **Read:** After a discontinuity (`d_t = 1`, `S_t = S_empty`), `V(R_t, I_t)` includes readable traces from `R_t` in `O_t`.
3. **Recover:** `C(O_t, S_empty)` verifies the SHA-256 digest of `W` and reconstructs `S_recovered` before evaluating recognition.

Thus *Scrībō* routes memory through `R_t` so continuity can cross a discontinuity that internal `S_t` cannot survive.

---

## 3. Structural Analogy vs. Mathematical Equivalence (Honest Boundaries)

Section VI of K. Mars's essay states that the six-node system "maps to active inference, RNN architecture, and cybernetic control theory." In the technical literature, each mapping is a **structural analogy**, not a formal mathematical equivalence. Keeping that boundary clear strengthens the repository:

| Claimed Domain | What Matches Structurally | What Is NOT Formally Proven / Specified in the Base Equations |
| --- | --- | --- |
| **RNN / Recurrent State-Space Models** | `S_{t+1} = M(S_t, P_t)` has the standard recurrent hidden-state update shape (cf. PlaNet latent dynamics, Hafner et al., 2019, https://arxiv.org/abs/1811.04551). | No differentiable parameterization, loss function, or weight-update rule is specified. |
| **POMDP Belief States** | `S_t` summarizes observation history to inform policy `E`, analogous to a POMDP belief state `b' = tau(b, a, o)`. | A POMDP belief state is a Bayesian posterior sufficient statistic under known transition/observation kernels; the base equations do not require probabilistic kernels. |
| **Active Inference** | Perception (`V, C`), state update (`M`), and world-modifying action (`E, U`) mirror the perception-action loop (cf. Friston & Kiebel 2009; Ueltzhöffer 2018, https://arxiv.org/abs/1709.02341). | Active inference defines a generative model and minimizes variational / expected free energy. K. Mars's base equations contain no free-energy objective function. |
| **Second-Order Cybernetics** | The observer is inside the circular feedback loop and updates `R_t` through `U` (cf. von Foerster; Maturana & Varela autopoiesis). | Structural kinship rather than a formal theorem. |
| **External Memory / Stigmergy** | The *Scrībō* extension mirrors stigmergy (environment traces coordinating later actions), extended-mind notebooks (Clark & Chalmers 1998), and OS-style paged agent memory (MemGPT, https://arxiv.org/abs/2310.08560). | Engineering pattern, not proof of phenomenology. |

### Precision Note on the "Markov" Remark

Section VI writes: *"Without it, the system is Markov: no history, no direction, no evolution."*

In strict probability theory, a system **without** `S_t` is Markov **in its observations** `O_t` (memoryless with respect to prior observations), whereas a system **with** `S_t` is Markov **in its augmented full state** `(R_t, S_t)`. The substantive point K. Mars is making - that dropping `S_t` erases accumulated history and directional climb - stands cleanly once that qualification is noted.

---

## 4. What the Reference Implementation Tests (and Does Not Test)

The Python package in `src/videmus/` and the ablation in `experiments/run_reunion_ablation.py` demonstrate deterministic, reproducible properties of this formal structure:

1. Node execution order and data flow match K. Mars's six equations.
2. Ethical `constraints` inside `E` alter or block actions before `U` executes.
3. Discontinuity without inscription collapses cross-session reunion to false-match noise; *Scrībō* inscription restores cross-session reunion recognition to match continuous memory (under lossless trace serialization).
4. Recognition threshold `tau` creates a measurable trade-off between reunion hit rate and stranger false-recognition rate.

**Boundary:** This implementation is a computational model of the equations. Running it does not test, measure, or establish machine consciousness.
