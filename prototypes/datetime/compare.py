# ruff: noqa: DTZ001
"""Run the same dated model with the option this checkout implements.

Run from the repository root with ``python prototypes/datetime/compare.py``. It
detects whether Mesa has option A (``start_date``) or B (``step_duration``), and
otherwise uses the separate converter (C).
"""

import inspect
from datetime import datetime, timedelta

from calendar_converter import Calendar, start_of_next_month

from mesa import Agent, Model
from mesa.experimental.actions import Action, HasActions
from mesa.experimental.data_collection import DataRecorder, RecordingPolicy
from mesa.experimental.mesa_signals import HasEmitters
from mesa.experimental.states import ContinuousState, Threshold
from mesa.time import Priority, Schedule

START = datetime(2024, 1, 1, 8)
STEP = timedelta(minutes=15)
CALENDAR = Calendar(START, STEP)

parameters = inspect.signature(Model.__init__).parameters
if "start_date" in parameters:
    OPTION, OPTIONS = "A", {"start_date": START, "time_unit": STEP}
elif "step_duration" in parameters:
    OPTION, OPTIONS = "B", {"start_time": START, "step_duration": STEP}
else:
    OPTION, OPTIONS = "C", {}


def now(model):
    """Return the current date of the model."""
    if OPTION == "A":
        return model.date
    return model.time if OPTION == "B" else CALENDAR.date(model.time)


def at(date):
    """Return a date in the form this option accepts."""
    return CALENDAR.time(date) if OPTION == "C" else date


def after(delta):
    """Return a duration in the form this option accepts."""
    return CALENDAR.duration(delta) if OPTION == "C" else delta


def until_next_month(model):
    """Return the interval until the first of the next month."""
    return after(start_of_next_month(now(model)) - now(model))


class Household(Model):
    """A model with steps of 15 minutes, monthly bills and one dated event."""

    def __init__(self):
        """Create the model."""
        super().__init__(rng=1, **OPTIONS)
        self.steps_run = self.weekend_steps = 0
        self.events = []
        self.schedule_recurring(self.bill, Schedule(interval=until_next_month))
        self.schedule_event(self.inspect, at=at(datetime(2024, 2, 29, 12)))

    def step(self):
        """Count the steps, and those in a weekend."""
        self.steps_run += 1
        self.weekend_steps += now(self).weekday() >= 5

    def bill(self):
        """Note a monthly bill."""
        self.events.append(f"bill {now(self)}")

    def inspect(self):
        """Note the one-off event."""
        self.events.append(f"inspection {now(self)}")


class Worker(HasActions, HasEmitters, Agent):
    """An agent with an action, a continuous state and a threshold."""

    energy = ContinuousState(10.0, rate=-1.0)
    tired = Threshold(energy, 7.5, "rest", "falling")

    def rest(self):
        """Note when the energy crosses the limit."""
        self.model.log.append(f"tired at {now(self.model)}")


class Work(Action):
    """An action that notes when it is done."""

    def on_complete(self):
        """Note the time."""
        self.model.log.append(f"work done at {now(self.model)}")


def record(policy, monthly=False):
    """Return the times recorded with a policy, or by a monthly collect()."""
    model = Model(rng=1, **OPTIONS)
    model.x = 1
    recorder = DataRecorder(model)
    dataset = model.data_registry.track_model(model, "data", fields=["x"])
    dataset.record(recorder, policy=policy)
    if monthly:
        schedule = Schedule(interval=until_next_month)
        model.schedule_recurring(recorder.collect, schedule, priority=Priority.LOW)
    model.run_until(at(datetime(2024, 4, 2)))
    return recorder.get_table_dataframe("data")["time"].tolist()


def main():
    """Print the results."""
    print("option", OPTION)

    model = Household()
    model.run_until(at(datetime(2024, 7, 1)))
    print("steps", model.steps_run, "(expected 17440)")
    print("weekend steps", model.weekend_steps, "(expected 4992)")
    print(*model.events, sep="\n")

    model = Model(rng=1, **OPTIONS)
    model.log = []
    worker = Worker(model)
    worker.energy = 10.0
    print("energy at the start", worker.energy)
    worker.start_action(Work(worker, duration=after(timedelta(hours=2))))
    model.run_for(after(timedelta(hours=1)))
    print("energy after an hour", worker.energy, "(expected 6.0)")
    model.run_for(after(timedelta(hours=2)))
    print(*model.log, sep="\n")

    daily = record(RecordingPolicy(interval=after(timedelta(days=1))))
    print("daily recording:", len(daily), "rows, last at", daily[-1])
    # A policy that starts far in the future, so only collect() records
    never = RecordingPolicy(start_time=at(datetime(9000, 1, 1)))
    print("monthly recording at", record(never, monthly=True))


if __name__ == "__main__":
    main()
