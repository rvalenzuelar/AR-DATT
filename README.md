# AR-DATT v1.1 — Atmospheric River Detection and Tracking Tool

AR-DATT v1.1 is the development version of 6 January 2025. Valle, Martinez-Villalobos
and Valenzuela (in preparation) used it for their statistical characterization of
atmospheric rivers over western extratropical South America. It serves as the
computational baseline in the AR-DATT software paper (Valenzuela et al., Computers &
Geosciences, in preparation).

This release keeps the detection and tracking code of that version byte for byte
(`AR_DATT.py`, identical to commit `b6ca418`). The release commit adds only the
license, this README, `CITATION.cff`, `CHANGELOG.md` and `.gitignore`, and replaces one
local input folder in the example driver with a relative path.

**For new work, use AR-DATT v2.2** (https://github.com/rvalenzuelar/AR-DATT2). Version
2.2 rewrites detection, geometry and tracking and corrects the v1.1 limitations listed
below.

## Files

| File | Role |
|---|---|
| `AR_DATT.py` | Classes `Detector`, `ObjectTracker`, `ObjectCollection`, `Plotter` |
| `ar_detection_file_with_all_timesteps.py` | Example driver for monthly IVT files holding all time steps |
| `ar_detection_one_file_per_timestep.py` | Example driver for one IVT file per time step |
| `notebook-example.ipynb` | Worked example (June 2023, Chile) |
| `classes.png` | Class diagram |
| `requirements.yaml` | Conda environment exported on 19 November 2024 (macOS arm64) |
| `shp/` | Continental Chile coastline used for landfall statistics |

## Method in brief

1. The IVT field is scaled to an 8-bit image, smoothed with a box filter and thresholded
   (OpenCV).
2. Contours of the thresholded image become objects. Objects smaller than 120,000 km²
   are discarded. Area comes from the contour polygon.
3. An ellipse fitted to each contour gives orientation and aspect ratio.
4. Objects are tracked by greedy nearest-neighbour matching of centroids, with distances
   in degrees (default tolerance 10°) and one allowed missing step.
5. Landfall statistics use the intersection of each object with the coastline shapefile.
6. Results go to a CSV table, and one map per time step goes to PNG.

## Installation

The environment was built in this order:

    micromamba install shapely descartes matplotlib scipy scikit-learn pyproj fiona rasterio cartopy xarray -c conda-forge
    pip install opencv-python netcdf4
    pip install git+https://github.com/proplot-dev/proplot.git@refs/pull/459/head

`requirements.yaml` records the exact package versions.

### Patch for descartes with Shapely 2

`descartes` (used for the maps) needs two edits in `site-packages/descartes/patch.py`
to work with Shapely 2
([reference 1](https://stackoverflow.com/questions/75287534/indexerror-descartes-polygonpatch-wtih-shapely),
[reference 2](https://stackoverflow.com/questions/76074394/typeerror-multipolygon-object-is-not-iterable)):

* Line 63: replace `asarray(t.exterior)[:, :2]` with `asarray(t.exterior.coords)[:, :2]`
  and `asarray(r)[:, :2]` with `asarray(r.coords)[:, :2]`.
* Line 46: replace `polygon = [Polygon(p) for p in polygon]` with
  `polygon = [Polygon(p) for p in polygon.geoms]`.

## Usage

Edit the IVT folder, period and threshold in `ar_detection_file_with_all_timesteps.py`,
then run

    python ar_detection_file_with_all_timesteps.py

The driver writes `run_ERA5_<begin>_<end>_thres_<threshold>.csv` and maps in
`output_png/`.

## Known limitations

These behaviours belong to v1.1 and are kept unchanged here so that published results
remain reproducible. AR-DATT v2.2 corrects all of them.

1. **Object representation.** Objects are image contours, so area and centroid are
   planar approximations of the contour polygon.
2. **Tracking metric.** Matching is greedy and nearest-neighbour, with Euclidean
   distances in degrees of latitude and longitude. The result depends on the order of
   the active tracks.
3. **Track registration.** `ObjectTracker.update_existing_objects` removes matched
   centroids from a local copy of the array only. `ObjectTracker.update` then registers
   every centroid of the time step as a new track, including those already matched to an
   existing track. Inside the matching loop, the centroid array and the landfall list
   shrink after each match while the IVT, angle and aspect lists keep their full length.
   From the second match of a time step onwards, a track can therefore receive the IVT
   statistics, angle and aspect of another object.
4. **Gap counter.** The missing-step counter of a track increases after each miss and
   stays unchanged after a successful match. Two misses separated by detections
   therefore close a track.
5. **Angle and aspect.** As a consequence of item 3, ellipse angle and aspect ratio can
   be assigned to the wrong object in the statistics and the maps. Commit `b2e6706` on
   `main` (28 January 2025) corrected the angle and aspect alignment.
6. **Shapely warnings.** Shapely 2 emits deprecation and invalid-geometry warnings during
   landfall intersection. They leave the run in progress.
7. **Version metadata.** The CSV header holds no version string. Record the release tag
   (`v1.1`) together with any results.

## Citation

Please cite the software paper and this release (see `CITATION.cff`).

## License

MIT, see `LICENSE`.
