"""People who move through the neighborhoods of Toronto and infect each other.

Shows points that move over regions, and leave them at the edge of the city. The
rules are those of geo_sir in mesa-examples.
"""

import sys
from pathlib import Path

import geopandas as gpd
import numpy as np

from mesa import Agent, Model
from mesa.datacollection import DataCollector
from mesa.experimental.continuous_space import ContinuousSpace
from mesa.experimental.geo import RegionSpace
from mesa.experimental.locations import CellLocation, ContinuousLocation

DATA = Path(__file__).parents[3] / "mesa-examples/gis"
STATES = ("susceptible", "infected", "recovered", "dead")


class Person(Agent):
    """A person at a point, and in the neighborhood around it."""

    position = ContinuousLocation("city")
    neighborhood = CellLocation("neighborhoods", follows=position, outside="leave")

    def __init__(self, model, position, state):
        """Place a person in the city."""
        super().__init__(model)
        self.position = position
        self.state = state

    def step(self):
        """Catch the infection or get over it, and move."""
        if self.state == "susceptible":
            near, _ = self.model.city.get_agents_in_radius(
                self.position, self.model.exposure_distance, exclude=self
            )
            if any(
                other.state == "infected"
                and self.random.random() < self.model.infection_risk
                for other in near
            ):
                self.state = "infected"
        elif self.state == "infected":
            if self.random.random() < 0.2:
                self.state = "recovered"
            elif self.random.random() < 0.1:
                self.state = "dead"
        if self.state != "dead":
            self.position += [self.random.uniform(-100, 100) for _ in range(2)]


class GeoSir(Model):
    """An infection in a city."""

    def __init__(
        self, data=DATA, n=200, exposure_distance=500, infection_risk=0.2, rng=42
    ):
        """Read the neighborhoods and spread people over them."""
        super().__init__(rng=rng)
        self.exposure_distance = exposure_distance
        self.infection_risk = infection_risk

        gdf = gpd.read_file(Path(data) / "geo_sir/data/TorontoNeighbourhoods.geojson")
        # In meters. The original uses Web Mercator, whose "meters" are 0.72 m here
        gdf = gdf.to_crs(gdf.estimate_utm_crs())
        self.neighborhoods = RegionSpace.from_geodataframe(gdf, random=self.random)
        self.neighborhoods.create_property_layer("infected", 0, dtype=int)
        margin = 20_000  # room to walk out of the city
        self.city = ContinuousSpace(
            np.add(self.neighborhoods.dimensions, (-margin, margin)),
            crs=gdf.crs,
            random=self.random,
        )

        for _ in range(n):
            home = self.neighborhoods.all_cells.select_random_cell()
            state = "infected" if self.random.random() < 0.2 else "susceptible"
            Person(self, self.neighborhoods.random_point(home), state)

        self.datacollector = DataCollector(
            {
                state: lambda m, s=state: sum(a.state == s for a in m.agents)
                for state in STATES
            }
        )
        self.collect()

    def collect(self):
        """Count the infected people in each neighborhood."""
        for cell in self.neighborhoods:
            cell.infected = sum(a.state == "infected" for a in cell.agents)
        self.datacollector.collect(self)

    def step(self):
        """Let everyone act once."""
        self.agents.shuffle_do("step")
        self.collect()


if __name__ == "__main__":
    model = GeoSir(*sys.argv[1:])
    for _ in range(20):
        model.step()
    print(model.datacollector.get_model_vars_dataframe().iloc[::5])
    worst = max(model.neighborhoods, key=lambda cell: cell.infected)
    print(f"Most infected: neighborhood {worst.coordinate}, {worst.infected} people")
    print("Outside the city:", sum(a.neighborhood is None for a in model.agents))
