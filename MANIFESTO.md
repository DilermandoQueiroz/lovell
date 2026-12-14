![lovell: Out of contact, never off course.](assets/cover.png)

# Manifesto

On 24 December 1968, Apollo 8 fired its engine behind the Moon. No radio reached the far
side, so Houston could not watch the burn that would put three people into lunar orbit or
leave them lost. The crew went anyway, because the numbers had been checked before. Jim
Lovell, the navigator, had sighted stars through the sextant for days to confirm the
computer’s position. When the spacecraft came back around the Moon, it was on course.

This stack is named after him. Its promise is his: **out of contact, never off course.**

## Why it exists

The machines now write most of my code, and soon most of my experiments. They work faster
than I can watch, and more and more of their work happens out of my sight. I want to let
them go. I will not let them go on numbers nobody checked.

I used a process-heavy stack for months: a skill for every step, a persona for every
review, a router to pick between them. It worked, and it was slow and expensive. Then
results like Microsoft’s FreeHand showed that capable models do better, and spend fewer
tokens, when we stop prescribing how they work. I tried it in my own libraries. The agents
got faster. The one part of the old stack I missed was the adversarial review: a second
model attacking the work, finding the bug before it shipped.

Lauren Tan’s talk *All Code Is Slop (Except Mine)* gave me the missing piece. Trust does
not come from instructions. It comes from the environment: an API that makes the wrong
thing impossible, a lint rule that names the fix, a test that fails first, a proof in
Lean. Every correction to an agent should become a check, not another line of prose.

Research taught me the same lesson from the other side. Systems such as AI co-scientist,
autoresearch and the AI Scientist now run research loops on their own, and agents
coordinate pull requests better than I do. What they lack is not speed. It is the
discipline that makes a result believable: a prediction written before the run, a number
traced to a clean run, a reviewer who did not write the result.

## What I believe

1. **Contracts, not choreography.** Be strict about what must be true when the work lands.
   Leave the agent free in how it gets there.
2. **Checks over prose.** A rule that a machine can verify is a rule. A rule written in
   prose is a wish.
3. **Verification is where the tokens go.** Generation is cheap now. Checking is the work.
4. **The reviewer is not the author.** A different model attacks every result, looking for
   what the checks cannot see.
5. **Taste is a judge, not a script.** My style of writing, accurate, brief and clear, is
   applied to the draft, not dictated to the writer.
6. **Libraries are written for agents too.** A library says what it is for, what it is not
   for, and fails with a message that teaches the fix.
7. **Every part earns its place.** A rule, a gate or a role stays only while a benchmark
   shows it pays for itself. Otherwise it goes.

## Built with itself

lovell is developed under its own rules. Agents write most of it; the same gates decide
what lands. A change to a principle, a gate or a role cites the benchmark result that
justifies it, or says it is unmeasured. A correction to an agent working here becomes a
check in this repository before it becomes advice to anyone else. If lovell cannot keep
its own agents on course, it has no business promising that to yours.

## What this is

A research engineer stack: the principles, the gates and the review that let agents ship
code and knowledge at their own speed while I check the numbers, not every line. It is
open so that other people, and other agents, can adopt it, measure it and make it better.

<sub>Cover: *Earthrise*, Apollo 8, NASA.</sub>
