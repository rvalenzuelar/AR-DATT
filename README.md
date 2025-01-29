AR-DATT
=======

AR-DATT is a Python code that helps to make detection and tracking of Atmospheric Rivers easy and manageable.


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

Objects will be a list of the IVT contour objects detected with AR-DATT. Then, to examine individual objects:
```python
objects[0].print()
```

This will produce the follwing output:
```
ID: 0
Timestamps: [Timestamp('2023-06-21 08:00:00'), Timestamp('2023-06-21 09:00:00'), Timestamp('2023-06-21 10:00:00'), Timestamp('2023-06-21 11:00:00')]
Centroids: [array([-170.03165183,  -57.26013848]), array([-169.25304878,  -57.04607046]), array([-168.89533965,  -56.92496051]), array([-168.247114  ,  -56.73556999])]
Active status: False
Max intensity: [324.7581787109375, 322.3672180175781, 322.9169006347656, 323.8904724121094]
Min intensity: [279.017578125, 281.5037536621094, 283.17327880859375, 279.0440979003906]
Avr intensity: [300.6289367675781, 300.4681701660156, 301.5057373046875, 299.7066650390625]
Med intensity: [301.8879089355469, 299.665283203125, 298.0771484375, 298.975830078125]
Max ldf intensity: [nan, nan, nan, nan]
Min ldf intensity: [nan, nan, nan, nan]
Avr ldf intensity: [nan, nan, nan, nan]
Med ldf intensity: [nan, nan, nan, nan]
Angle: [81.51049041748047, 79.23797607421875, 75.68013763427734, 72.68045806884766]
Aspect ratio: [9.641142933549851, 8.954774523731468, 7.77983054911532, 6.820544124883457]
```

With the objects loaded in memory, any standard analysis can be performed. For example:
```python
objects[0].max_int # list with mean maximum intensity at each time step for object 0
max(objects[0].max_int) # maximum of the list for object 0
```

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