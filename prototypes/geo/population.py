"""People who live in the cells of a population raster and stay out of the lake.

Shows a raster as a grid, and that the raster, the lake and the people line up. The
rules are those of population in mesa-examples.
"""

import math
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio

from mesa import Agent, Model
from mesa.experimental.continuous_space import ContinuousSpace
from mesa.experimental.geo import Raster, RegionSpace
from mesa.experimental.locations import CellLocation, ContinuousLocation

DATA = Path(__file__).parents[3] / "mesa-examples/gis"
# The raster has no CRS. Its coordinates are those of UTM zone 36S
CRS = "EPSG:32736"


class Person(Agent):
    """A person at a point, in a cell of the raster, and never in the lake."""

    position = ContinuousLocation("area")
    cell = CellLocation("grid", follows=position)
    lake = CellLocation("lakes", follows=position, outside="leave")

    def step(self):
        """Move to a random place on land in a cell next to this one."""
        land = [cell for cell in self.cell.neighborhood if cell.land]
        if land:
            self.model.settle(self, self.random.choice(land))


class Population(Model):
    """The population around a bay of Lake Victoria."""

    def __init__(self, data=DATA, rng=42):
        """Read the raster and the lake, and place the people."""
        super().__init__(rng=rng)
        data = Path(data) / "population/data"
        with rasterio.open(f"/vsigzip/{(data / 'popu.asc.gz').as_posix()}") as file:
            raster = Raster.from_dataset(file, "population", crs=CRS)
        lake = gpd.read_file(data / "lake.zip").to_crs(CRS)

        self.area = ContinuousSpace(raster.dimensions, crs=CRS, random=self.random)
        self.grid = raster.to_grid(random=self.random)
        self.lakes = RegionSpace.from_geodataframe(lake, random=self.random)
        self.grid.create_property_layer("land", True, dtype=bool)
        for cell in self.grid:
            try:
                self.lakes.find_nearest_cell(cell.position)
            except ValueError:
                pass
            else:
                cell.land = False

        for cell in self.grid:
            if cell.land and cell.population > 0:  # also False for a missing value
                for _ in range(math.ceil(cell.population)):
                    self.settle(Person(self), cell)

    def settle(self, person, cell):
        """Move a person to a random point in a cell, on land."""
        half = self.grid.cell_size / 2
        while True:
            offset = [self.random.uniform(-0.999999 * h, 0.999999 * h) for h in half]
            person.position = cell.position + offset
            if person.lake is None:
                return

    def step(self):
        """Let everyone move once."""
        self.agents.shuffle_do("step")


if __name__ == "__main__":
    model = Population(*sys.argv[1:])
    counts = np.array(
        [[len(model.grid[x, y].agents) for x in range(109)] for y in range(109)]
    )
    print(f"{len(model.agents)} people, at most {counts.max()} in a cell")
    model.step()
    print("In the lake after a step:", sum(len(cell.agents) for cell in model.lakes))
