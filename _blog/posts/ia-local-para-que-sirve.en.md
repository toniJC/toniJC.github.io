---
title: "Local AI: what it is good for, and what it is not"
description: Seven months coding with models that run on my own Mac. What really works, what does not, and why the question is not "local or cloud?".
date: 2026-12-15
stat: 99%
stat_label: of hidden tests passed; quality still needs review
cover_alt: A small glowing cloud inside a glass bell jar on a desk, next to a laptop and a magnifying glass, with city lights in the background.
order: 1
---
In May 2026 I set myself a concrete goal: work with a coding agent without sending a single line to the cloud. No Anthropic API key, no OpenAI key. Everything on a Mac with an M5 Max and 128 GB of unified memory.

Seven months later, the agent I use every day runs locally, I have a [benchmark with real .NET tasks](/bench/en/) and a long list of things I wish I had known at the start. This series is that list, in order.

```stats
53 turns | without a provider error in my first serious local session
99% | of hidden tests passed by most models in my benchmark
73% | of what models generate is reasoning, not answer
```

I will start with the question I get asked most: is it worth it?

## The short answer

It depends on what for. That is not a dodge: after measuring it, I have a fairly clear idea of where a local model pays off and where it does not.

## What it is good for

**Real agentic work, not just chatting.** The first serious session with a local model that convinced me did a real task: subagents, chained tool calls, six commits, and not one provider error in 53 turns. It extracted a function and updated the comments instead of doing a blunt find-and-replace. Better than I expected from a local model.

**Closed, well-bounded tasks.** In my benchmark, most local models pass 99% of the hidden tests and land about 10 points away from a reference solution written with a frontier model. In other words: they work, but someone has to review what they deliver. More on this in [part 5](../como-construi-un-bench-honesto/).

**Privacy, non-negotiable.** When the code cannot leave the machine (a client, a regulated sector, a repository that is not yours), local is not a preference, it is the only option. And today it is an option that works.

**Not depending on anyone.** No quotas, no price changes, no provider deciding to retire the model your workflow was tuned for. The model that works today will work the same in a year.

**Learning how this works inside.** I did not expect this one. When the model runs on your machine, every problem forces you to understand something: why it runs out of memory at 110,000 tokens, why a 27-billion-parameter model is slower than a 35-billion one, why the same model gives different results on two engines. That knowledge also pays off when you go back to the cloud.

## What it is not good for (yet)

**Matching the quality of a frontier model.** In a blind review I ran in November, two judges gave the reference code a 27 and a 28 out of 30. The local models scored between 18.5 and 21.5.

```chart
title: Blind review, November 2026
unit: / 30
max: 30
source: Two blind judges, score out of 30. My November review.
Reference code, best score | 28
Reference code, worst score | 27
Best local model | 21.5
Worst local model | 18.5
```

The conclusion I wrote down that day still holds: no local model reaches the level of the original, and code quality needs review, by a human or a judge, whatever the model.

That said, not reaching the level of the best is no drama. This is code that has to pass a professional review, the most demanding thing you can ask of it. For almost everything people do with AI day to day (writing, summarizing, translating, asking) you do not need the best hammer on the market; I explain it in [part 0](../que-es-la-ia-en-local/).

**Huge contexts on the wrong engine.** With one of the engines I tried, long agent sessions crashed from about 110,000 tokens: memory peaked at 206 GB on a 128 GB machine. The same model on another engine handles 147,000 tokens without breaking a sweat. The engine matters as much as the model; I cover it in [part 3](../motores-de-inferencia-en-mac/).

**Giant models.** With 128 GB, models with hundreds of billions of parameters are out. And the classic trap is squeezing them in with 1- or 2-bit quantization: they perform worse than a mid-size model quantized well. What counts is parameters times real bits, not the big number in the name.

**Models that think without brakes.** Reasoning cuts both ways. In my sessions, 73% of what models generate is reasoning, not answer. And when a model falls into a thinking loop, it does not come out: the MLX variant of Qwen 4 burned through the 32,768-token output limit thinking, in two of its three runs, without writing a line of code.

## The right question

```callout clave
The question is not "local or cloud?". It is: **which part of my work can a local model do at the quality I need, and what does reviewing it cost me?**
```

My answer, today:

- **Implementing something well specified** in a project with clear conventions: local, with review.
- **Fixing behavior bugs** that tests catch: local.
- **Spotting subtle quality problems** (duplication, a comment that lies, a name that breaks the conventions): this is where local models are weak, and I have measured it.
- **Planning the architecture** of something new: the best local model gets it right, but most miss critical decisions. For this I still prefer a frontier model, and then let the local one implement the plan.

That last point is, in fact, the combination that works best for me: a big model in the cloud to think, a local one to execute. With a good plan in front of them, local models stray less: in my benchmark, Swift-Inkling 2 Mini goes from 2 to 4 out of 4 on minimality when it follows the plan.

## What is coming in the series

If this is your first contact with local AI, start with [part 0: what it is and why it is worth it](../que-es-la-ia-en-local/). Then:

1. What you just read.
2. [How a local model works inside](../como-funciona-un-modelo-local/): weights, quantization, context, and why memory goes where it goes.
3. [Inference engines on a Mac](../motores-de-inferencia-en-mac/): LM Studio, Ollama, llama.cpp, MLX, oMLX, Splash and MTPLX. What each is and when to use it.
4. [Same model, different result](../mismo-modelo-distinto-resultado/): why two models that "look the same" perform differently.
5. [How I built an honest benchmark](../como-construi-un-bench-honesto/): hidden tests, a blind judge, and why an HTML to-do list tells you nothing.
6. [If I started from scratch](../si-empezara-de-cero/): why I would start by leaning on a cloud model that installs, explains and answers every question.

Everything here comes from my notes and my own measurements, with dates. If a figure is the vendor's, I say so.
