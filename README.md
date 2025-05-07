AR-DATT
=======

AR-DATT is a Python code that helps to make detection and tracking of Atmospheric Rivers easy and manageable.

![til](./animation/movie.gif)

Installation
============

Installation of AR-DATT needed packages can be achieved with micromamba package manager and pip:

```bash
micromamba create -n ardatt
micromamba activate ardatt
micromamba install python=3.10 xarray shapely descartes matplotlib=3.8.0 scipy scikit-learn pyproj fiona descartes rasterio cartopy -c conda-forge
pip install opencv-python netcdf4
pip install git+https://github.com/cvanelteren/proplot.git@v0.9.91
```

Outputs
=======
AR-DATT produces the following productos:
* PNG images for each time step with IVT objects, its centroids, fitted ellipse and angle
* CSV file with summary statistics along time
* CSV file with statistics of each object at each time step
* Pickle file with statistics of each object at each time step

The pickle file can be used to post-process the indiviudal object statistics. En example for reading this file is:
```python
import pickle
fh = open('run_ERA5_2023062108_2023062205_thres_250_objects.pickle','rb')
objects = pickle.load(fh)
```

Objects will be a list of ContourObjects detected with AR-DATT. Then, to examine individual objects:
```python
objects[1].print()
```
producing the follwing output:
```
ID: 1
Timestamps: ['2023062200', '2023062201', '2023062202', '2023062203', '2023062204', '2023062205']
Centroids: [(-104.32, -32.16), (-104.23, -32.05), (-103.28, -32.17), (-102.41, -32.37), (-101.62, -32.59), (-100.69, -32.78)]
Active status: True
Max intensity: [1388.81, 1395.73, 1378.26, 1380.78, 1330.15, 1334.48]
Min intensity: [277.76, 262.73, 275.65, 265.33, 250.38, 256.43]
Avr intensity: [576.56, 564.97, 567.16, 556.4, 541.6, 541.95]
Med intensity: [517.4, 503.56, 502.66, 492.75, 469.46, 470.99]
Max ldf intensity: [727.16, 656.31, 560.03, 537.83, 511.26, 515.47]
Min ldf intensity: [227.59, 367.36, 369.53, 396.25, 395.08, 411.48]
Avr ldf intensity: [497.95, 492.02, 454.88, 446.84, 452.13, 463.39]
Med ldf intensity: [488.32, 484.38, 447.63, 441.78, 451.79, 462.61]
Landfall latitudes: [(-48.25, -35.18), (-44.81, -35.06), (-42.75, -35.06), (-42.16, -34.69), (-41.75, -34.13), (-41.67, -33.91)]
Angle: [103.53, 103.08, 103.41, 103.82, 104.27, 104.42]
Aspect ratio: [4.81, 4.84, 4.83, 4.75, 4.68, 4.81]
```

With the objects loaded in memory, any standard analysis can be performed. For example:
```python
objects[0].max_int # list with object maximum intensity at each time step for object 0
max(objects[0].max_int) # maximum of the list for object 0
```

Variable meaning
================
Avergae values along time per object has the follwing variables:
* ID: object identification
* n_steps: number of time steps that the object was detected
* beg_time: initial time of detection
* end_time: ending time of detection
* avr_int: average of average IVT values in time
* med_int: average of median IVT values in time
* max_int: average of maximum IVT values in time
* min_int: average of minimum IVT values in time
* beg_lon: initial centroid longitude coordinate
* beg_lat: initial centroid latitude coordinate
* end_lon: ending centroid longitude coordinate
* end_lat: ending centroid latitude coordinate
* avr_angle: average ellipse angle in time
* avr_aspect: average ellipse aspect ratio in time
* avr_ldf0: average of average IVT values in time for the landfalling area
* med_ldf0: average of median IVT values in time for the landfalling area
* max_ldf0: average of maximum IVT values in time for the landfalling area
* min_ldf0: average of minimum IVT values in time for the landfalling area

More detailed information can be found in the objects exported in csv or pickle format:
* Timestamps: date and time when the object was detected
* Centroids: coordinates of contour centroid
* Max intensity: maximum IVT at each time step
* Min intensity: minimum IVT at each time step
* Avr intensity: average IVT at each time step
* Med intensity: median IVT at each time step
* Max ldf intensity: maximum IVT at each time step in the landfalling area
* Min ldf intensity: minimum IVT at each time step in the landfalling area
* Avr ldf intensity: average IVT at each time step in the landfalling area
* Med ldf intensity: median IVT at each time step in the landfalling area
* Landfall latitudes: maximum and minimum latitude of landfalling area
* Angle: ellipse angle per time step
* Aspect ratio: ellipse aspect ratio per time step


Bug fixes in shapely/descartes (19/nov/2024)
============================================

There are two error messages associated with shapely and descartes versions. Up today, the only solution is
applying a fix in the source code based on these comments:
https://stackoverflow.com/questions/75287534/indexerror-descartes-polygonpatch-wtih-shapely
https://stackoverflow.com/questions/76074394/typeerror-multipolygon-object-is-not-iterable 

Both issues are in the following file (search the corresponding file in your system):
```bash
/Users/raulvalenzuela/micromamba/envs/ardatt2/lib/python3.10/site-packages/descartes/patch.py
```
* Fix 1:

change line 63:
```python
concatenate([asarray(t.exterior)[:, :2]] +
                [asarray(r)[:, :2] for r in t.interiors])
```
for (add .coords):
```python
concatenate([asarray(t.exterior.coords)[:, :2]] +
                [asarray(r.coords)[:, :2] for r in t.interiors])
```
* Fix 2:

change line 46:
```python
polygon = [Polygon(p) for p in polygon]
```
for (add .geoms):
```python
polygon = [Polygon(p) for p in polygon.geoms]
```