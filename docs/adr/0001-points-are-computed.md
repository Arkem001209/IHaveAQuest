# Points are computed from quests, never stored

The leaderboard resets monthly, and a done quest can be undone until it gets a heart. We work out points from done quests on every read instead of keeping a running score, so the reset needs no scheduled job and an undo can't leave a wrong total. The accepted cost is that undoing a quest after the month ends can change that month's result.
