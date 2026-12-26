# Geographic data in Mesa: a prototype

Pathfinding for replacing Mesa-Geo with a thin layer on Mesa's own spaces, not meant to be merged as is. Based on [#5094](https://github.com/mesa/mesa/pull/5094) (7beb7dd2), which gives every discrete space property layers and its own cell class.

![The three example models](models.png)

## What is new

In core, without new dependencies:

- `CellLocation(..., outside="leave")`: an agent that moves to a point without a cell leaves the space, instead of the move being refused.
- `crs` on spaces: a label that is only compared. Locations refuse to combine spaces with a different one, or, with `outside="leave"`, spaces that don't overlap at all.

In `mesa.experimental.geo`, with `pip install mesa[geo]`:

- `RegionSpace`: polygons as cells, from and to a GeoDataFrame.
- `Raster`: values looked up by position, from an open rasterio dataset. `to_grid` turns it into a grid that agents can live in.
- `road_graph`: a graph from the lines in a road file, to use with `Network` and to find routes in.

There is no geographic agent class, no agent creator, no reprojection and no map widget. Agents that are a line or polygon themselves aren't supported: they are rare in existing models, and can be added later as another kind of location.

## Try it

The models read their data from a clone of [mesa-examples](https://github.com/mesa/mesa-examples) next to this repository, or from the path to its `gis` folder as an argument. `population.py` also needs rasterio.

```bash
pip install -e ".[rec,geo]" rasterio
python prototypes/geo/sir.py
python prototypes/geo/population.py
python prototypes/geo/roads.py
solara run prototypes/geo/app.py
```

## Open questions

- **Neighbors:** regions are neighbors if their outlines meet, also in one point. This is one of the options in [mesa-geo #359](https://github.com/mesa/mesa-geo/issues/359), which has no decision yet.
- **Roads:** `road_graph` connects lines that cross, so a bridge joins the road below it. It also drops the other columns of the road file, such as speed limits. Which options does it need?
- **Raster cells next to property layers:** `Raster` and a grid with property layers overlap. The difference is that a raster has no cells, so it can be large.

## Known gaps

- `SpaceRenderer` doesn't know `RegionSpace` and draws one space at a time. `app.py` draws its map with GeoPandas instead. There is no map with background tiles.
- The `crs` check only covers spaces that are combined with `follows`, not a geometry that is passed to a query.
- CRS labels are compared with `!=`, so two texts for the same CRS, such as `"epsg:4326"` and `"EPSG:4326"`, count as different.
- Nothing warns if a CRS is in degrees, where distances are meaningless.
- A layer can't have the name of an attribute of the space. On a grid that includes `height`, so call it `elevation`.
- Regions can't be added, removed or changed. Rasters that are rotated are refused.
- There is no migration guide for Mesa-Geo.
