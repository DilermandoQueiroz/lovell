---
type: benchmark-result
title: The layer D corpus is too easy for Sonnet
description: 65 of 66 bare calibration runs resolved; 21 of 22 tasks fell in the easy band.
sources:
  - id: calibration
    resource: ../bench/agents/CALIBRATION.md
  - id: runs
    resource: ../bench/agents/results/
---

The 22 reviewed tasks ran three times each with no lovell: 65 of 66 runs resolved, 21 tasks
were easy and one medium, so the preregistered prediction was refuted.[^calibration] The
signal lovell can act on is comments: 13 of the 66 runs added comments that the `comments`
gate flags.[^runs]

The full run waits for harder, longer tasks.
