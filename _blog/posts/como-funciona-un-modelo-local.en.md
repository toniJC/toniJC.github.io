---
title: How a local model works inside
description: Weights, quantization, context and the KV cache, unified memory, and speculative decoding. The five concepts behind almost every problem you will hit.
date: 2026-12-08
stat: 64 KB
stat_label: of memory per token of context on a dense 27B
cover_alt: A chip cut open like a miniature warehouse: below, forklifts stack crates; above, a pile of green cubes almost reaches the ceiling while a gauge moves into orange.
order: 2
---
When I started, I thought running a model locally meant downloading a file and pressing "play". Then came the out-of-memory crashes, the speeds that did not add up, and a 27-billion-parameter model running at half the speed of a 35-billion one.

All of it comes down to five concepts. You do not need the maths; you need to know where the memory goes and where the time goes.

## 1. Weights: the model is a very big file

A model is, at heart, a huge list of numbers (the weights, or parameters). "27B" means 27 billion of them. To generate each word, the engine has to read a good part of those numbers from memory.

That gives the first rule: **a local model's speed depends mostly on how many bytes it reads per token**, not on how "smart" it is.

And here is the difference that took me longest to grasp: **dense models versus mixture of experts (MoE)**.

- A **dense** 27B model uses all 27 billion parameters for every token.
- An **MoE** model like Qwen 4 35B-A3B has 35 billion in total but only activates about 3 billion per token (that is what "A3B" means). It takes more memory, but reads far less per token.

In July I compared the two in an experiment of my own: the 35B MoE matched or beat the dense 27B and was 4 to 12 times faster. I wrote it down like this: **the real lever is active versus total experts, not bits.**

## 2. Quantization: fewer bits, more speed, some quality

Weights are trained at 16 bits per number. Quantizing stores them with fewer: 8, 6, 4 bits. The file is smaller and the engine reads less per token, so it is faster.

My numbers with the same 27B model: about **26 tokens per second at 8 bits versus about 49 at 4 bits**. Almost double.

```chart
title: Same 27B model, two quantizations
unit: tok/s
source: My measurement, August 2026
4-bit | 49
8-bit | 26
```

And quality? It depends, and you have to measure it. With Inkling 2 Mini I compared the 8-bit and the 4-bit versions in a blind review: the 8-bit one was not better and decoded 30% slower (75 versus 108 tokens per second). I kept the 4-bit one.

What I have learned:

- **4 bits is the sweet spot** for almost everything I use.
- **Below 3 bits, be careful.** A giant model at 1 or 2 bits performs worse than a mid-size one at 5 or 8. What counts is parameters times real bits.
- **The format name matters.** `Q4_K_M` is a [llama.cpp](https://github.com/ggml-org/llama.cpp/blob/master/tools/quantize/README.md) "K" quantization that mixes types across layers: on an 8B model, `Q4_K_M` averages 4.89 bits per weight. MLX does something else: affine quantization by groups of weights, each group with its own scale ([Apple, WWDC25](https://developer.apple.com/videos/play/wwdc2025/315/)). Two "4-bit" files of the same model are not the same model. In [part 4](../mismo-modelo-distinto-resultado/) I show how much that can change.

## 3. Context and the KV cache: the memory nobody tells you about

This is the one that has caused me the most trouble.

When the model reads your conversation, it stores some vectors for each token (the keys and values, the "KV cache") so it does not recompute them. That cache **grows with every token of context**, and in agent sessions, where context easily passes 100,000 tokens, it can weigh as much as the model itself.

The formula is simple: 2 (key and value) × full-attention layers × KV heads × head size × bytes per number. For my models:

```chart
title: KV cache per token of context
unit: KB
source: Computed from each model's metadata (f16)
Qwen 3.8 27B (dense) | 64
Inkling 2 Mini | 48
Qwen 4 35B-A3B (MoE) | 22
```

At 200,000 tokens, the gap between 64 KB and 22 KB per token is about 8 GB of memory. Modern models save by using full attention only in some layers (in Qwen 3.8 27B, 16 of 64), which is why the cache is much smaller than its 27B would suggest.

The practical lesson: **when you work out whether a model fits, add weights plus the KV cache for your real context**, not just the file size. This is Qwen 3.8 27B in a 200,000-token agent session:

```stack
title: Qwen 3.8 27B at 4 bits with 200,000 tokens of context
unit: GB
source: Weights and draft from my memory sheets; KV cache at 64 KB per token
Weights | 16.1
KV cache | 13.1
Draft | 3.8
```

The file says 16 GB; the real session asks for twice that. I got this wrong myself: with Splash I once concluded that 256,000 tokens did not fit, then realized I had confused the engine's shared memory with what each session needs. It did fit.

```callout pruebalo
Do this same sum with your model and your context in the [benchmark's calculator](/bench/en/equipos.html#calculadora). Start from one of the measured models, such as Qwen 3.8 27B, or enter your own values, and it tells you how much memory it needs and how long it would take.
```

## 4. Unified memory: the Mac's advantage, with small print

On an Apple Silicon Mac, the CPU and GPU share the same memory ([Apple](https://developer.apple.com/videos/play/wwdc2025/315/)). There is no copying the model onto a 24 GB graphics card: with 128 GB you can load models that would need several GPUs on a PC.

The small print:

- **Everything competes for the same memory**: the model, the KV cache, the browser, Docker, your IDE.
- **Do not trust Activity Monitor.** `ps` told me Splash was using 16-19 GB; the engine's own metrics said 51.5 GB. Weights are mapped from disk and do not count as process memory. Look at the engine's metrics.

```callout ojo
**By default, macOS only lets the GPU use about 75% of memory.** On 128 GB that is about 96 GB; the rest stays for the system and your apps. A 90 GB model, with its KV cache, goes over that cap: either it does not load, or it runs very slowly because it falls back to disk. You can raise the cap (`sudo sysctl iogpu.wired_limit_mb=...`), at the cost of leaving less memory for everything else. Videos almost never mention it.
```

## 5. Speculative decoding: the "2x" trick

Generating text is sequential: one token after another. Speculative decoding ([Leviathan et al., 2023](https://arxiv.org/abs/2211.17192)) cheats without cheating: a small model (the "draft") proposes several tokens, and the big one verifies them all at once. When it guesses right, you get several tokens for the price of one. The output is identical to what the big model would have produced alone.

```steps
The draft proposes | A small model writes several tokens in a row (Splash proposes 7 per step).
The big model verifies | The big model checks all those tokens in a single pass.
Keep what was right | The good tokens are accepted at once; from the first miss on, the big model takes over.
```

It comes in two flavors:

- **A separate draft**: a small model trained to imitate the big one. Splash ships one per model (in my sheets: 3.8 GB for Qwen 3.8 27B, 1 GB for Inkling).
- **MTP (multi-token prediction)**: the model itself has extra heads that predict several tokens ([Gloeckle et al., 2024](https://arxiv.org/abs/2404.19737)). MTPLX is built on this.

```callout medido
In a long agent session, with 147,000 tokens of context, the draft got **32%** of its proposals right: about 3.2 tokens per verification pass. Good, but far from the "up to 3x" in the announcements.
```

When you read a speed figure for an engine, always ask with what context it was measured.

## The mental map

If you keep one thing:

- **Speed** ≈ bytes read per token: active parameters × bits, minus what speculation saves.
- **Memory** ≈ weights + KV cache × context tokens + everything else you have open.
- **Quality** ≈ the model, its quantization and how the engine serves it. And that has to be measured, not assumed.

In [part 3](../motores-de-inferencia-en-mac/) we get into that last point: the engines.
