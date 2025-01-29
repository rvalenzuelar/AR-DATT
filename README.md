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