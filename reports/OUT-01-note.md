# OUT-01 cause finder: short note

**Most likely cause: `eta-routing`**, picked by the rule. This is a strong clue, not proof.

- **It failed first.** Its first `ERROR` or `FATAL` was at 18:02:11, over 3 minutes before any other service. It had 28 errors. A separate count from the raw log gave the same time and count.
- **`dispatch-matching` is the loudest, but looks like a victim.** All 46 of its errors came from calling other services, 32 of them `eta-routing`.
- **Second suspect: `maps-geocode`.** 17 of the 28 `eta-routing` errors point to it, and it logged 13 warnings from 17:52:04 to 17:58:17. Its first real error came later, at 18:05:44.

**Still open:** the model has not given its independent answer. `z-ai/glm-5.3:free` was overloaded (HTTP 429) on every try, so only the rule supports this result so far.

**Scope:** the log only contains OUT-01. OUT-02 to OUT-06 have not been analyzed.

Full output: [OUT-01-terminal-output.txt](OUT-01-terminal-output.txt)
