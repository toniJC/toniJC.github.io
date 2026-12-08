---
title: "Same model, different result: fine-tunes, quantization and adapters"
description: My benchmark has models that "look the same" and do not perform the same. What really changes between them, with the measured data.
date: 2026-12-08
stat: 6.1 min
stat_label: versus 14.1: same result, less than half the time
cover_alt: Two identical robots; a magnifying glass reveals an out-of-place orange gear inside one of them, whose shadow on the wall is a tangled scribble.
order: 4
---
When I published the results of [my benchmark](/bench/en/), the question I got most was: "Aren't Inkling 2 Mini and Swift-Inkling 2 Mini the same model?". And another: "Why are there three Qwen 4 35B-A3B?".

Good question, because the answer explains something almost nobody tells you: **a model is not a name**. It is specific weights, in a specific format, served in a specific way. Change any of the three and the result changes.

First, an important clarification. **The engine does not change in my benchmark**: all 117 runs use [Splash](../motores-de-inferencia-en-mac/), with the same agent and the same machine. What changes between these models is the model itself. That is why the comparison is clean.

## Case 1: the fine-tune that keeps the quality and changes the speed

**Inkling 2 Mini** and **Swift-Inkling 2 Mini** share an architecture: the same 24 layers, the same mixture of experts, the same KV cache per token. The difference is that Swift-Inkling is a **reinforcement-learning fine-tune** of Inkling, made to think less without losing quality.

```callout fabricante
Its author claims the same score on a coding benchmark with 30% fewer tokens.
```

This is what I measured, across the five tasks with three repetitions each:

| | Inkling 2 Mini | Swift-Inkling 2 Mini |
|---|---:|---:|
| Closeness to the reference | 90% | 90% |
| Hidden tests | 99% | 99% |
| Faults fixed | 77% | 78% |
| Median time per task | 14.1 min | 6.1 min |
| Output speed | 97 tok/s | 118 tok/s |
| Verdict as architect (plan) | not fit | thorough review |

```chart
title: Median time per task
unit: min
source: My benchmark, five tasks, three repetitions per task
Inkling 2 Mini | 14.1
Swift-Inkling 2 Mini | 6.1
```

**Same quality, less than half the time.** The fine-tune does exactly what it promises: the model reaches the same solution with fewer detours. And as a planner it moves up one step.

What the fine-tune does **not** change is its blind spot. In the fault-fixing task, Swift-Inkling fixes the behavior faults and always leaves the same three quality ones: duplicated code, a comment that lies, and a method whose name breaks the conventions. Always the same three, in all three repetitions. It is a trait of the base model, and the tuning does not touch it.

## Case 2: the same model in another format

**Qwen 4 35B-A3B** appears in two formats: a GGUF and a 4-bit MLX conversion. Same source weights, different conversion. On paper they should perform alike. I compare only the task both did, implementing a new feature in an existing .NET API, with three repetitions each:

```chart
title: Qwen 4 35B-A3B, same engine, two formats
unit: %
max: 100
series: GGUF, MLX 4-bit
source: The loans implementation task, three repetitions per format
Closeness to the reference | 94 | 67
Hidden tests | 100 | 49
Structural checks | 98 | 71
```

The MLX version generates faster (254 tokens per second versus 184), but gets lost along the way. Adding up its runs and those of the case 3 variant, **5 of 6 got stuck thinking** until they used up the 32,768-token output limit without finishing the code. The GGUF, with the same prompt on the same engine, finished.

Why? The honest answer is that I have not isolated it. The two conversions are not identical: they describe the model differently (the MLX one splits off the multi-token prediction layer), and MLX's 4-bit quantization is not a GGUF's "K" quantization (I explain it in [part 2](../como-funciona-un-modelo-local/)). Any of those differences can be enough for a model that reasons a lot to lose the thread. What I can state is the result: **same name, same engine, a different model in practice.**

## Case 3: the adapter that promised more and gave less

The third variant, **Qwen 4 "looped"**, adds an adapter to the MLX version that repeats a block of layers three times, the idea being to "think deeper without more parameters". It costs more memory per token (38 KB of KV cache versus 22) and promised better answers with fewer tokens.

In my benchmark: **34% closeness and 0% hidden tests.**

```chart
title: The three Qwen 4 35B-A3B variants
unit: %
max: 100
source: Closeness to the reference on the loans implementation task
GGUF | 94
MLX 4-bit | 67
MLX 4-bit + "looped" adapter | 34
```

It did not deliver a working solution in any of its three runs. Under the benchmark's fixed rules, not fit, same as the MLX version.

That does not mean the technique is useless. It means this adapter, on this conversion, in long agent tasks, does not work. And that a "better with less" announcement has to be measured on your case before you believe it.

## What I take away

1. **A model name is not enough.** To know what you are using you need the weights (base or tuned), the format and quantization (GGUF Q4_K_M, MLX 4-bit…) and the add-ons (adapters, drafts).
2. **A fine-tune can be the best shortcut.** Swift-Inkling is not smarter than Inkling; it is just as smart and more direct. In an agent, that is half the time.
3. **Changing format is not neutral.** Before swapping a GGUF for an MLX "because it is faster", check that it still finishes the tasks. Tokens per second are worth nothing if the model does not finish.
4. **Promises get measured.** The fine-tune promised to think less and the adapter to think better. Only the first delivered in my case.

All the data is in the [benchmark](/bench/en/), with every run, its transcript and its review.
