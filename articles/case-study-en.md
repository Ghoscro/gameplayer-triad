# After 26,597 Steps to Slay the Ender Dragon, We Learned Game AI Amnesia Is Not a FLOP Bottleneck

**Wenyu.Yang/Micker** | Engineering Walkthrough & Reference Code (`v1.0.0`)  
Repository & Reproducible Data: [https://github.com/Ghoscro/gameplayer-triad](https://github.com/Ghoscro/gameplayer-triad)

---

## 1. The Reflex-vs.-Memory Split in 3D Open Worlds

Every team building pixel-level agents for 3D video games hits the same wall:

- **Small End-to-End VLA Policies (e.g., resident 9B models):** Smooth 4–5 Hz frame processing (~25–30 key-mouse action slices/s) with real-time combat reflexes inside ~10 GB VRAM—yet trapped inside a **~30-second sliding KV context**. Once frames roll out of window, the policy forgets dead-end lava tunnels, miscounts bartered items, and loops for hours.
- **Frontier VLM / LLM Planners:** Capable of multi-stage crafting dependency math and stochastic drop budgeting—yet taking **3–15 seconds per turn**, leaving the character frozen inside lethal hitboxes.

Across a **26,597-step (322,264 SHA-256-verified frames)** survival victory in *Mineclonia 0.124.1* and **80 strictly paired cross-game ablations**, we converged on a minimal triad:

> **Strong Slow-Loop Planner + Evidentiary Memory Gate + High-Framerate Small Model = Long-Term Memory Gameplayer AI**

In this division of labor, the 9B model acts as the **embodied hands, feet, and spinal reflexes**; the strong model acts as an asynchronous **strategic planner**; and the **Evidentiary Memory Gate** keeps the shared ledger from poisoning itself over tens of thousands of steps.

---

## 2. The 1.11× Zero-Latency Proof: Faster Small Models Do Not Fix Multi-Hour Wandering

We audited an unbroken **7-hour (`25,200 s`, `3,340`-step)** Nether survival window (`steps 17,869–21,211`) to see where wall-clock time actually went:

- **9B model round-trip inference:** `42m 43s` (`2,563 s`, median `0.67 s/step`) — **only `10.17%` of total wall-clock time**.
- **Pure camera-only rotation steps (`< 0.12` blocks moved):** `1,652 / 3,340` turns (**`49.5%`**).
- **Amdahl zero-latency ceiling:** Even if 9B inference dropped to **`0 ms`**, the 7-hour window would still take `6h 17m` — a maximum speedup of **`1.11×`**.

High framerate keeps the character alive under ghast fireballs; **spatial memory and explicit stopping conditions** determine whether the agent finishes the game.

---

## 3. How Naive Action-Log Memories Poison Themselves

Logging `(screen, model_output)` directly into vector or text memory fails across four real phenomena we captured in the campaign:

1. **Whiffed Attacks:** During the End finale, 3 ground sword swings completely missed the airborne dragon and 10 approaches were interrupted by contact before step `26,588`'s jump-slash emptied the boss bar.
2. **Under-Exposed Frames:** Prior to hanging a third torch at step `23,063` (raising central luminance $\ge 24/255$ from `82.08%` to `96.98%`), dark Nether counters caused unreliable visual confirmation.
3. **Delayed Barter Settlement:** Piglins inspect gold for ~6 seconds before throwing drops (`10` delayed settlements caught across `207` payments, e.g., gold deducted at `23,161` $\rightarrow$ settled at `23,164`). Without a pending-settlement lock, agents either rapid-fire wasted gold or double-count arrivals.
4. **Checkpoint Rollback Phantom Loot:** Across `105` campaign reloads, retaining pre-reload pearl counts corrupts portal crafting math unless active memory filters strictly by `save_epoch`.

Our reference engine (`src/gameplayer_triad/memory_gate.py`) enforces a strict **Three-State Evidentiary Split** (`ActionProposal` $\neq$ `DeliveryReceipt` $\neq$ `WorldDeltaWitness`) tested by 11 normal and adversarial conformance vectors (`spec/conformance_vectors.json`).

---

## 4. Three Takeaways You Can Run in 30 Seconds

1. **Paired Reflection Wins (`p = 0.0156`) at Zero Net VLM Call Overhead + The Crafter Seed-34 Precondition Rule:** Across 70 paired *MiniWorld* episodes, 6-step evidentiary reflection boosted completion from `35/70 (50.0%)` to `42/70 (60.0%)` (`+7/-0`) while cutting environment motor inputs by `3.64%` (`1,948 → 1,877`; even counting `+60` reflection queries, total VLM calls fell `-0.56%` to `1,937`). Analyzing the single regression in *Crafter* Seed 34 (byte-identical frame `dfa395e4...` at step 45 pressing `S` under `"explore"` with 7 wood in bag) yielded `PreconditionGuard`: allow exploration while searching, override exploration once crafting inputs suffice.
2. **Retire Discrete `A/B/C` Letter Heads for 3D Control:** Our 24,648-parameter linear head `pace.npz` jumped from `54.6%` to `89.2%` in straight tunnels (`n=582`), yet scored `0.0 pp` gain on turns $>5^\circ$ and crashed from **`72.4%` to `37.9%`** on OOD cliffs (`n=29`) alongside a `78.3%` option-B menu bias. Switching to zero-weight-update continuous SASH hit **4.40–4.75 Hz** (`26.4–28.5` key-mouse slices/s) in `10.17 GB` FP8 VRAM.
3. **Non-Blocking `GoalLease` Mailboxes Eliminate Planner Freezes:** Decoupling slow planner updates from persistent fast-loop heartbeats prevents synchronous `2.8–4.0 s` freezes and lets low-HP survival reflexes preempt deliberation instantaneously.

```bash
git clone https://github.com/Ghoscro/gameplayer-triad.git
cd gameplayer-triad
python -m unittest discover -s tests -v
python experiments/score_runs.py
python examples/run_all_demos.py
```
