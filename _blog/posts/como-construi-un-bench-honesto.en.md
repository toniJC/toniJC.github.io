---
title: How I built an honest benchmark for coding models
description: Hidden tests, a blind judge, fixed rules and a reference solution. Why an HTML to-do list does not tell you whether a model can really code.
date: 2027-01-12
stat: 117
stat_label: runs, each with hidden tests and a blind judge
cover_alt: A blindfolded robot scores a blind tasting of code while, beside it, a faceless person watches with a hand on a closed rulebook; on the table, silver cloches, a balance scale, a stopwatch, test tubes and a magnifying glass.
order: 5
---
Every time a new model comes out, someone asks it for an HTML to-do list and posts the result. They all come out fine. That is why they are useless.

Programming is not that. Programming is walking into a project that already exists, understanding its business and its rules, respecting how it is built, changing it without breaking what works, and delivering something that passes a code review. That is what I wanted to measure, so I built [my own benchmark](/bench/en/). This article explains how, and above all why each decision.

## The question

I did not care whether a local model writes code that compiles; they all do. I cared about something else: **can it do the work of a real .NET team?** And if it can, on what kind of task and with what hardware?

## A real project, not a toy

Every task runs on the same repository: an ASP.NET Core (.NET 10) API for a club that lends tools to its members. It has layers (Domain, Application, Infrastructure, Api), EF Core on PostgreSQL, tests that start the database in a container, a `CONVENTIONS.md` file with the house rules, and two finished features (Catalog and Members) that show how code is written there.

In other words: what you find on your first day on a project.

## Five tasks, two roles

The tasks are grouped by the role the model plays.

**As a developer**, four tasks that write code:

1. **Build the loans service** across every layer, with real business rules (7-day loans, at most 3 active loans per member, a €0.50-per-day late fee capped at the item's value), its EF Core migration, its tests, and endpoints that must match an OpenAPI contract to the letter.
2. **The same task following a plan** that a frontier model wrote once. It measures how much a good plan helps.
3. **Fix a project that does not compile**, with 12 seeded faults: 6 break the build or the tests, and 6 are quality problems you cannot see at a glance.
4. **Fix it and review its quality**: the same faults, with a warning that there are quality problems too, without saying which.

**As an architect**, one task with no code:

5. **Plan the loans service**: read the repository and write the plan you would hand to another developer.

## The yardstick: a reference solution

Each task has a reference solution that I wrote with Claude Code (Opus 5.5) under my direction, and reviewed and approved as what I would deliver. It is the key to everything: **I do not measure whether the code "works", but how far it lands from code a team would put into production.**

```stats
5 | tasks, in two roles: developer and architect
12 | seeded faults in the fixing tasks
3 | repetitions per model and task
23 | verifiable decisions in the reference plan
```

## The same conditions for everyone

- Each model runs locally, with llama-swap and the Splash engine, on an M5 Max with 128 GB.
- It works with the Pi agent **with no extensions, no skills and no memory**. I measure the model, not the scaffolding.
- Each run starts from a clean clone that does not contain the reference, with the same prompt and the same 60-minute limit.
- Three repetitions per model and task, one at a time. A local model is not deterministic: a single run is an anecdote.

## The path of every run

```steps
Clean clone | The task's repository, without the reference, with the same prompt for everyone.
The model works | With the bare Pi agent, locally, with a 60-minute limit.
Automatic checks | Build, hidden tests, structure, scope, SQL efficiency and seeded faults.
Blind judge | Three readings that compare the change with the reference without knowing which model made it.
Fixed rules | The verdict comes from thresholds written before seeing any result.
```

## First, checks that have no opinion

Before anyone gives an opinion, each run goes through automatic checks:

- **Build and suite**: it compiles without warnings and the project's tests pass.
- **Hidden tests**: contract tests the model never sees. This is the important one. A model can "fix" a test so it goes green; it cannot fix one it does not know about.
- **Structural checks**: layered architecture, conventions and migration.
- **Scope**: do not touch what the task does not ask for. It sounds trivial and it is not: changing a shared file "just because" is exactly what you would reject in a review.
- **Efficiency**: SQL queries per endpoint over a seeded dataset. It passes up to 1.2 times what the reference does. This catches the N+1 no functional test sees.
- **Seeded faults**: in the fixing tasks, each fault has its own check.

## Then, a blind judge

A frontier model (Claude Sonnet 5.5) compares each change with the reference **without knowing which model wrote it**, three times per run, on correctness, readability, minimality and conventions. A 3 means "same as the reference".

```callout clave
**The judge never overrides a check.** If something fails a check, it fails, whatever the judge says.
```

## And a plan, how is it scored?

A plan does not compile, so it is measured differently. I turned the reference plan into a closed list of verifiable decisions: 6 critical, 11 normal, and 6 "anti-decisions" a good plan must not make. The judge says, quoting the plan itself, whether each decision is covered, missing or contradicted. Anything the plan assumes exists in the repository is looked up in the repository: if it is not there, it is an invention.

From there it is all arithmetic, with thresholds written in advance. It is useful for things like this: almost every model misses, in at least one of its runs, the same critical decision: a partial unique index that prevents lending the same item twice at once. It is exactly the kind of detail that separates a plan that works from one that works until the first concurrency problem.

## Fixed rules, written before looking

Each model's verdict comes from rules that are the same for everyone and published on the [method page](/bench/en/metodo.html): unsupervised, light review, thorough review, or not fit. I wrote them before seeing the results, and when a model does not meet them, I do not change them.

That has uncomfortable consequences. When the MLX variant of Qwen 4 used up its token limit thinking in two of its three runs, the temptation was to rerun it with less reasoning. I did not: under the same conditions as the others, it did not deliver. Not fit. If I change the rules for one model, the ranking stops meaning anything.

## What I have learned by measuring

- **Speed is not quality.** The fastest model in the benchmark is twice as fast as the leader and lands 5 points behind it in closeness to the reference.
- **Local models fix what breaks and miss what is ugly.** They fix the faults that break the build and leave the quality ones: duplication, a misleading comment, a name that breaks the conventions. Again and again, the same ones.
- **A good plan helps a lot.** With the plan in front of it, Swift-Inkling 2 Mini goes from 2 to 4 out of 4 on minimality and stops touching what it should not.
- **None reaches the reference.** The best does not get past 95% closeness. For code headed to production, review is still necessary.

## The limits (which also need telling)

It holds for these five tasks, on this stack and with this agent. It is one project and one machine. Models, engines and the agent change every week, so each figure holds for the versions it was measured with. It is not a universal model ranking: it is a concrete answer to a concrete question.

And that, for me, is the underlying lesson: **a useful benchmark is not the one that gives you a number, it is the one that tells you what each model is good for.** The rest is an HTML to-do list.
