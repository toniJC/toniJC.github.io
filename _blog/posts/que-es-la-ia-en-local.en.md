---
title: "What local AI is, and why it is worth it"
description: An AI model that runs on your own computer, offline and with no quotas. What it gives you compared with a frontier cloud model, what it does not, and why for almost everything you do day to day you do not need the best hammer on the market.
date: 2026-12-08
stat: 80%
stat_label: of what people ask ChatGPT is guidance, looking things up or writing
cover_alt: A huge golden hammer on display in a museum case next to a magnifying glass; beside it, on a wooden table, a plain hammer wired to a laptop has just driven a nail into a board.
order: 0
---
When someone says "I use AI" they almost always mean they open ChatGPT, Claude or Gemini in the browser. That is a **frontier model**: each company's most powerful one, running in its data centers, and you send it every question over the internet.

**Local AI** is the same thing, on your machine. You download the model (a big file, several gigabytes), start it with a program on your computer and talk to it just like ChatGPT. The difference is that nothing leaves your machine.

This series tells what I have learned doing it for seven months. This chapter is the way in: what it is, what it gives you, what it does not, and why I think it is enough for most people.

## How that is possible

Some companies and labs publish their models **with open weights**: you can download them and run them wherever you want. Alibaba's Qwen or Mistral's models are well-known examples. They are not each lab's biggest, but they come in every size, and the mid-sized ones already fit on a laptop with enough memory.

To use them you need two things:

- **The model**, the file with what it has learned.
- **An engine**, the program that runs it on your machine: LM Studio, Ollama and others. In [part 3](../motores-de-inferencia-en-mac/) I compare them one by one.

## What it gives you compared with a frontier model

| | Local AI | Frontier model in the cloud |
|---|---|---|
| Privacy | Nothing leaves your machine | Your data travels to the provider |
| Cost | Free once you have the hardware | Subscription or pay per use |
| Limits | None: use it as much as you like | Quotas and usage limits |
| Offline | Works on a plane | Needs the internet |
| Stability | The model does not change unless you change it | The provider updates or retires it |
| Quality on the hardest work | Behind | The best there is |
| Getting started | You install and configure it | Open the browser |

What matters is the left column: **your data, your cost, your rules.** For a developer working with client code, or for anyone who would rather not send their documents to a third party, that is not a detail.

## The hammer and the nail

Now the question everyone asks: isn't it worse?

On the hardest work, yes. But look at what people use AI for. A study by OpenAI and several economists analyzed how ChatGPT is really used, from 1.5 million conversations ([NBER, 2025](https://www.nber.org/papers/w34255)):

```stats
80% | of conversations are asking for practical guidance, looking up information or writing
2 in 3 | writing requests are improving a text that already exists, not creating a new one
4.2% | of messages are about programming
```

Summarizing a document, drafting an email, translating, explaining something you do not understand, polishing a text. They are the same tasks people already did two years ago, and for them you do not need the most powerful model on the market.

```callout clave
**You do not need the best hammer on the market to drive a 25-cent nail.** A bargain-bin hammer will do. The expensive one shows on hard jobs, not on hanging a picture.
```

## The honest part: where it does show

I am not going to tell you local does everything just as well. I use it for coding, which is exactly where the gap shows most, and I have measured it.

In a blind code review, two judges scored the reference solution, written with a frontier model, 27 and 28 out of 30. The local models I tried scored between 18.5 and 21.5. They worked and passed the tests, but a demanding reviewer found faults in them that it did not find in the reference.

So the answer has two sides:

- **For everyday work** (writing, summarizing, translating, asking), a local model on your machine covers what most people need.
- **For demanding work,** like code that has to pass a professional review, the frontier model still makes the difference. And the combination that works best for me is using both: the big one to think, the local one to execute. I cover it in [part 1](../ia-local-para-que-sirve/).

## What you need to start

- **A computer with memory.** It decides which models you can run: the model has to fit in it whole. On an Apple Silicon Mac, memory is shared and used very well; I explain it in [part 2](../como-funciona-un-modelo-local/).
- **An engine** to download and start it. To start without a terminal, LM Studio.
- **A willingness to tinker.** Or, better, an assistant to help you set it up: that is what I suggest in [part 6](../si-empezara-de-cero/).

From here, the series goes from the general to the specific: what it is good for and what not, how it works inside, which engine to pick, why the same model performs differently depending on how you run it, and how to measure it for real.
