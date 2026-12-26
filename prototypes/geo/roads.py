"""People who walk over a campus to a building, along the shortest path.

Shows a road network from a file, routing, and movement along the shape of the road.
The roads are an ordinary Network, and a route is a LineString.
"""

import sys
from itertools import pairwise
from pathlib import Path

import geopandas as gpd
import networkx as nx
import numpy as np
import shapely

from mesa import Agent, Model
from mesa.discrete_space import Network
from mesa.experimental.continuous_space import ContinuousSpace
from mesa.experimental.geo import road_graph
from mesa.experimental.locations import ContinuousLocation

DATA = Path(__file__).parents[3] / "mesa-examples/gis"


class Walker(Agent):
    """A person who walks to a goal and then picks the next one."""

    position = ContinuousLocation("campus")

    def __init__(self, model, start, speed=80):
        """Start at a junction; the speed is in meters per step."""
        super().__init__(model)
        self.position = start.position
        self.speed = speed
        self.arrivals = 0
        self.pick_goal()

    def pick_goal(self):
        """Plan a route from here to another junction."""
        roads = self.model.roads
        here = roads.find_nearest_cell(self.position)
        while (goal := roads.all_cells.select_random_cell()) is here:
            pass
        self.goal = goal
        path = nx.shortest_path(roads.G, here.node_id, goal.node_id, weight="length")
        points = [path[0]]
        for a, b in pairwise(path):
            line = roads.G.edges[a, b]["line"].coords[:]
            points += line[1:] if line[0] == a else line[-2::-1]
        self.route = shapely.LineString(points)
        self.walked = 0

    def step(self):
        """Walk along the route."""
        self.walked += self.speed
        self.position = shapely.get_coordinates(self.route.interpolate(self.walked))[0]
        if self.walked >= self.route.length:
            self.arrivals += 1
            self.pick_goal()


class Campus(Model):
    """The walkways of a university campus."""

    def __init__(self, data=DATA, n=100, rng=42):
        """Read the walkways and place people at random junctions."""
        super().__init__(rng=rng)
        path = Path(data) / "agents_and_networks/data/gmu/Mason_walkway_line.zip"
        gdf = gpd.read_file(path)
        gdf = gdf.to_crs(gdf.estimate_utm_crs())
        graph = road_graph(gdf.geometry)
        self.roads = Network(graph, layout={n: n for n in graph}, random=self.random)
        self.roads.crs = gdf.crs
        x_min, y_min, x_max, y_max = gdf.total_bounds
        self.campus = ContinuousSpace(
            [[x_min, x_max], [y_min, y_max]], crs=gdf.crs, random=self.random
        )
        for _ in range(n):
            Walker(self, self.roads.all_cells.select_random_cell())

    def step(self):
        """Let everyone walk."""
        self.agents.shuffle_do("step")


if __name__ == "__main__":
    model = Campus(*sys.argv[1:])
    for _ in range(100):
        model.step()
    print(f"{len(model.roads.G)} junctions, {model.roads.G.number_of_edges()} paths")
    print("Arrivals per person:", np.mean([a.arrivals for a in model.agents]))
