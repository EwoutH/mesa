# Dates and calendars: prototypes

Pathfinding for https://github.com/mesa/mesa/discussions/5063, not meant to be merged. Based on #5032 (f8e4de37), which makes `model.time` read-only.

Each option is its own commit on this branch. Check one out and run `python prototypes/datetime/compare.py` from the repository root to run the same model with it.

- **C, a separate converter:** `calendar_converter.py`, with no change to Mesa. Present in every commit.
- **A, a number with a derived date:** `Model(start_date=..., time_unit=...)` and `model.date`. Dates and timedeltas are converted where they are passed in.
- **B, a datetime clock:** `Model(start_time=datetime(...), step_duration=timedelta(...))`. This commit replaces A, so its diff also removes A.

There are no tests for the options themselves. Known gaps:

- Neither A nor B handles daylight saving time: 24 hours across the change takes 23 real hours.
- `RecordingPolicy` still needs a fixed interval, so monthly recording goes through `collect()`.
- In B, a policy with a numeric `start_time` starts at the model's start instead.
