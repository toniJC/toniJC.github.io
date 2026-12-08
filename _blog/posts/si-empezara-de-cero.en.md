---
title: "If I started from scratch: learn local AI with a frontier model at your side"
description: Paradoxical as it sounds in a series about local AI, my advice for getting started is to pay for a cloud model subscription. Let it install, explain and answer every question while you learn by doing.
date: 2026-12-08
stat: €20
stat_label: a month for a tutor that installs, explains and answers every question
cover_alt: A person assembles a small robot at their desk while a glowing green figure sitting on a cloud reads a book and guides them; the questions that come up turn into light bulbs.
order: 6
---
Five articles about models that run on your own Mac, and the advice I close the series with is this: **to get started with local AI, lean on a cloud model.**

It sounds like a contradiction. It is not.

## The paradox

Everything in this series I learned by downloading models, installing engines, wrestling with config files and measuring. Had I done it alone, searching forums and watching videos, it would have taken me months longer. And many of those hours would not have been learning: they would have been fighting a wrong path or a parameter nobody explains.

I did not do it alone. Every step I took with a frontier AI assistant at my side (in my case, Claude), and for about €20 a month I had something I did not have before: **someone who installs, explains and answers every question the moment it comes up**, without judging whether the question is silly.

That is not outsourcing the learning. It is learning by doing, with a tutor that never gets tired.

## My method, in five steps

```steps
Check the promise | Before installing anything, I ask it to read the announcement and tell me what real benefit I would get on my machine and which part is marketing.
Let it install and configure | Download the model, the engine, the config file, the service. It does the work; I read every step.
Ask every question | Why this parameter, what this cache is, why it is slow. Every answer is a lesson made to measure.
Measure before you believe | One test with your model, your context and your task is worth more than any chart in an announcement.
Distrust what you cannot check | Including what the assistant tells you. You lead; it executes.
```

## What it saved me

A few examples from these seven months:

- **Splash, the day I found it.** Reading the announcement, separating what was measured from what was promised, installing, configuring and testing it, all in one conversation. The first real session ran 53 turns without an error.
- **llama-swap.** The file that defines which model loads, with which command, with which context and under which alias. We set it up together, and I understood every line because I asked about every line.
- **The [benchmark](/bench/en/) itself.** The harness that runs the tasks, the hidden tests, the checks and the blind judge was built this way: I decided what to measure and how, and it wrote the code, which I reviewed.

## Where it gets things wrong, and why that teaches too

The assistant is not an oracle, and that is exactly why it works as a method.

- **My first Ollama measurement said it was 10 times faster than MLX.** It was false. Asking "why is the number this good?" is what uncovered the causes: the requests were identical, so I was measuring the prefix cache and not the real work, and a network bug was causing retries. I tell the story in [part 3](../motores-de-inferencia-en-mac/).
- **In the draft of this very series,** a sentence said macOS *reserves* 75% of memory for the GPU. It is the other way round: it is a cap on what the GPU can use. I caught it while reading, and it is fixed in [part 2](../como-funciona-un-modelo-local/).

```callout clave
The assistant speeds you up; you lead. **If you do not understand what it did, it is not finished yet:** ask until you do.
```

## What about privacy?

In [part 1](../ia-local-para-que-sirve/) I say privacy is one of the best reasons to use local models. There is no contradiction, as long as you keep two things apart:

```callout ojo
You ask the cloud assistant about **tools, models and configuration**: which engine to use, how to install it, why it fails. **You do not hand it your client's private code**; that is the local model's job, once it is set up.
```

## What it costs

```stats
€20 | a month, the entry plan of a provider like Anthropic or OpenAI (December 2026; prices change, check them)
€0 | the engines and models in this series: all free to download
1 Mac | is the real cost: memory decides which models you can run
```

I use Claude, but the method works just as well with ChatGPT or whichever provider you prefer. What matters is not which one, but how you use it.

## Where I would start tomorrow

I would open a conversation with an assistant that can work in my terminal and write something like this:

```
I want to run a coding model locally on my 64 GB Mac.
Before installing anything, explain the options I have, what
each one promises and what real benefit it would bring on my machine.
Then install and configure it with me, explaining every step.
```

And from there, every time something does not add up, a question. When you want to understand what is happening inside, the rest of the series is here: [how a local model works](../como-funciona-un-modelo-local/), [which engine to pick](../motores-de-inferencia-en-mac/), [why the same model gives different results](../mismo-modelo-distinto-resultado/) and [how to measure it for real](../como-construi-un-bench-honesto/).

The best way to learn local AI is not watching videos about local AI. It is setting it up, breaking it and asking why.
