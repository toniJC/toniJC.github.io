---
title: "Inference engines on a Mac: LM Studio, Ollama, llama.cpp, MLX, oMLX, Splash and MTPLX"
description: I have used almost all of them over seven months, on the same Mac with similar models. What each one is, what I measured, and which I would pick for what.
date: 2026-12-29
stat: 2x
stat_label: faster on Splash than MTPLX in my long sessions
cover_alt: A glowing green core on a pedestal, surrounded by four very different vehicles with their bonnets open, waiting to receive it.
order: 3
---
The model is the brain; the inference engine is what makes it run on your machine. And picking the wrong engine has cost me more than picking the wrong model: the same Qwen 3.8 27B went from crashing at 110,000 tokens to handling 147,000-token sessions just by switching engines.

This article is my experience with each one, in the order I met them, on an M5 Max with 128 GB. I always separate **what I measured** from **what the vendor says**. Versions and dates are as of December 2026; this changes every week.

## The map in one table

| Engine | What it is | Formats | For whom |
|---|---|---|---|
| LM Studio | Desktop app with a local server | GGUF, MLX | Anyone who wants to start without a terminal |
| Ollama | CLI and server, `pull` and `run` | GGUF, MLX | Developers who want simplicity |
| llama.cpp | The reference engine in C/C++ | GGUF | Full control, any model |
| MLX / mlx-lm | Apple's framework and its LLM package | MLX | Python, research, tuning models |
| oMLX | Menu-bar MLX server for agents | MLX | Coding agents with lots of context |
| MTPLX | Engine built on the model's MTP heads | MLX | Models with native MTP |
| Splash | Engine with per-model kernels and draft | GGUF, MLX | Top speed on the models it supports |

And one that is not an engine but I use daily: **llama-swap**, a proxy that loads and unloads models on demand in front of any OpenAI-compatible engine.

## LM Studio: the way in

**What it is.** A desktop app to download models, chat with them and start a local server with an OpenAI-compatible API (and, according to its docs, Anthropic-compatible too). Under the hood it uses llama.cpp and MLX, and its latest versions let you add other engines as extensions, Splash included ([changelog](https://lmstudio.ai/changelog)).

**My experience (July 2026).** It was my engine through July, with Qwen3-Coder 30B. To get started it is unbeatable: everything is in one window. The problems came when I used it as an agent's server:

- The model aliases in my config did not work: the key is the ID sent to the API.
- `lms load` duplicated instances of the same model (`:2`, `:3`).
- The configured context (262,000 tokens) locked up memory as much as the weights did.

**When I would pick it.** To try models, and for someone starting out. For an agent that works for hours, I prefer something configured as code.

## Ollama: simple, and now with MLX

**What it is.** An open-source (MIT) CLI and server: `ollama pull` and `ollama run` ([GitHub](https://github.com/ollama/ollama)). On Apple Silicon it is no longer "llama.cpp with another face": since version 0.19 it uses MLX, and since 0.30 that is the default. I had assumed otherwise and was wrong; I found out in August reading its release notes.

**My experience (August 2026).** I tested it against `mlx_lm.server` with the same model, Qwen3-Coder 30B, and it was the first decision in the project I made with a measured number. Before that I measured badly, and it is worth telling:

- My first test said Ollama was 10 times faster. It was false: the requests were identical, so I was measuring the prefix cache and not real processing, and a network bug in my agent was also causing retries.
- I repeated it with a unique marker at the start of each request to defeat the cache:

```chart
title: Prompt reading, new content
unit: tok/s
source: My measurement, August 2026, Qwen3-Coder 30B, no prefix cache
MLX via llama-swap | 2631
GGUF via Ollama | 953
```

```chart
title: Generating 500 tokens
unit: tok/s
source: The same measurement
MLX via llama-swap | 76.5
GGUF via Ollama | 48.6
```

I retired Ollama and got 33 GB back. Note: that was a GGUF on the August Ollama; Ollama serves MLX today and this table says nothing about its current version.

**When I would pick it.** If you want the shortest path from "I want to try a model" to "I have a working API", and its catalog is enough for you.

## llama.cpp: the one that supports everything

**What it is.** The community's reference engine, the one that created the GGUF format ([GitHub](https://github.com/ggml-org/llama.cpp)). `llama-server` exposes OpenAI- and Anthropic-compatible APIs, prompt caching, several models, and speculative decoding with a draft model, EAGLE-3 or MTP.

**My experience.** It was my first engine, in May, with Devstral. I have gone back to it when I needed something the others do not support, such as loading a base model with a LoRA adapter. The price is speed on a Mac: with the same model I measured **19 tokens per second on llama.cpp versus 49 on MLX**. And with the LoRA adapter, about 17.5 versus about 85 on Splash.

```chart
title: Same model, two engines
unit: tok/s
source: My measurement, same model and same machine
MLX | 49
llama.cpp | 19
```

**When I would pick it.** When a model or a new architecture is not available anywhere else yet. It is usually the first to support it.

## MLX and mlx-lm: the base of almost everything on a Mac

**What it is.** MLX is Apple's open-source (MIT) framework for Apple Silicon, and mlx-lm is its package to generate, quantize and fine-tune language models ([GitHub](https://github.com/ml-explore/mlx-lm)). It ships `mlx_lm.server`, a simple OpenAI-compatible server that its own documentation does not recommend for production.

**My experience (July and August 2026).** I had it behind llama-swap for two months. It works, but I hit concrete limits: with some models that mix attention layers with linear layers, the prefix cache only hits when the request is identical, and in an agent loop that means a 0% hit rate. And new architectures take a while to arrive (in October, mlx-lm did not yet support Qwen 3.8 Flash-Next's).

**When I would pick it.** To work with models from Python, convert them or fine-tune them. As an agent's server, there are better options built on top of it.

## MTPLX: fast, until it runs out of memory

**What it is.** A Mac engine that uses the model's own multi-token prediction heads as the draft, with exact verification: the output is the same as without the speed-up ([PyPI](https://pypi.org/project/mtplx/)).

**My experience (August to November 2026).** It was my main engine through September with Qwen 3.8 27B, at about 85 tokens per second with little context. The problem was memory in long sessions: on 16 and 18 September it crashed eleven times, between 69,000 and 120,000 tokens of context, peaking at 206 GB on a 128 GB machine. I worked around it by lowering the window to 160,000 tokens, and five days later Splash arrived. I uninstalled it in November, along with 311 GB of saved sessions nobody was using.

**When I would pick it.** If your model ships MTP heads and your sessions are short. It cannot add MTP to a model that lacks it.

## Splash: the one I use today

**What it is.** An open-source (Apache-2.0) engine from Inco AI with a different philosophy: "the engine is built around the model" ([Inco's blog](https://inco.ai/blog/splash/)). Specific kernels, a draft model trained for each model, and a memory plan computed at startup. It serves GGUF and MLX, with OpenAI- and Anthropic-compatible APIs.

**My experience (since 23 September 2026).** I installed it the day I found it, and the first real session ran 53 turns without an error. In a long session, with 141,000 to 147,000 tokens of context, it averaged 30-34 tokens per second in wall time, against MTPLX's 17 at 125,000 tokens. It was not a controlled benchmark, but the difference was obvious: roughly double, and without crashing. The prefix cache hit 99.2%.

```chart
title: Real speed in long agent sessions
unit: tok/s
source: My session, September 2026; wall time, not controlled. Splash: average of 30 to 34
Splash (141,000–147,000 tokens) | 32
MTPLX (125,000 tokens) | 17
```

Every run in [my benchmark](/bench/en/) runs on Splash.

The small print:

- **It only supports the models it has kernels for.** At launch there were two; there are more today, but it is not "any GGUF".
- **It moves fast and breaks things.** Version 1.3.1 stopped loading the packages 1.3.0 used, and the persistent cache could not be reused between them.
- **The MLX version of a fine-tuned model can go wrong.** Swift 1.5's was loaded as the base Qwen and wrote gibberish; the GGUF works.

```callout fabricante
Splash's "2x" figures are against oMLX, Ollama and others, on a 48 GB M5 Pro ([Inco's blog](https://inco.ai/blog/splash/)). My "2x" against MTPLX is a different measurement, with another engine and another machine. Neither one is universal.
```

**When I would pick it.** If your model is on its list, it is the fastest thing I have tried on a Mac today, and the one that handles long contexts best.

## oMLX: the one I have not tried (and I say so)

**What it is.** An MLX server with a menu-bar icon, aimed at coding agents ([GitHub](https://github.com/jundot/omlx)). Its strong point is a tiered KV cache, in memory and on SSD, that survives restarts, and it manages several models with automatic eviction.

**My experience.** None first-hand. I have followed it by reading its releases since September, and the figures I have seen (such as "5x") are third-party or against its own engine without the speed-up. I include it because it is Splash's most direct competitor, and Splash's own blog names it as the closest comparison.

## llama-swap: the glue

It is not an engine, it is a proxy ([GitHub](https://github.com/mostlygeek/llama-swap)): you define your models in one file, each with the command that starts it, and llama-swap brings up whichever one each request asks for and unloads it when nobody uses it. That way an agent can use one model to plan and another to implement without two engines holding memory at the same time.

Two warnings from someone who uses it every day: after upgrading it with `brew upgrade` you have to restart the service by hand, and once an upgrade left it stopped because of a code-signing problem.

## How I would choose today

- **I am starting and want to try models:** LM Studio.
- **I want an API in two commands:** Ollama.
- **My model is new or unusual, or I want a LoRA adapter:** llama.cpp.
- **I want top speed and my model is supported:** Splash.
- **Several models and an agent:** any of the above behind llama-swap.

```callout clave
One rule for all of them: **measure it yourself, with your model, your context and your task.** None of the figures in this article, mine included, holds for your case until you check it.
```

## Sources

- LM Studio: [changelog](https://lmstudio.ai/changelog) and [docs](https://lmstudio.ai/docs/developer).
- Ollama: [repository and releases](https://github.com/ollama/ollama/releases).
- llama.cpp: [server](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md).
- MLX: [mlx](https://github.com/ml-explore/mlx) and [mlx-lm](https://github.com/ml-explore/mlx-lm).
- MTPLX: [PyPI](https://pypi.org/project/mtplx/).
- Splash: [repository](https://github.com/incoai/splash) and [announcement](https://inco.ai/blog/splash/).
- oMLX: [repository](https://github.com/jundot/omlx).
- llama-swap: [repository](https://github.com/mostlygeek/llama-swap).
