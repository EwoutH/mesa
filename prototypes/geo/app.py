"""An interactive map of the infection model: ``solara run prototypes/geo/app.py``."""

import sys
from pathlib import Path

import solara
from matplotlib.figure import Figure

from mesa.visualization import Slider, SolaraViz, make_plot_component
from mesa.visualization.utils import update_counter

sys.path.insert(0, str(Path(__file__).parent))
from sir import GeoSir

COLORS = {
    "susceptible": "tab:green",
    "infected": "tab:red",
    "recovered": "tab:blue",
    "dead": "black",
}


@solara.component
def Map(model):
    """Draw the neighborhoods by their number of infected people, and the people."""
    update_counter.get()
    fig = Figure(figsize=(8, 6), layout="constrained")
    ax = fig.subplots()
    model.neighborhoods.to_geodataframe().plot(
        "infected", ax=ax, cmap="Reds", vmin=0, edgecolor="0.6", linewidth=0.4
    )
    # The rows of agent_positions are in the order of active_agents
    colors = [COLORS[person.state] for person in model.city.active_agents]
    ax.scatter(*model.city.agent_positions.T, s=8, c=colors)
    ax.set_axis_off()
    solara.FigureMatplotlib(fig)


page = SolaraViz(
    GeoSir(),
    components=[Map, make_plot_component(COLORS)],
    model_params={"n": Slider("People", 200, 10, 1000, 10)},
    name="Infection in Toronto",
)
page  # noqa: B018
