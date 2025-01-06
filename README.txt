Executed in order:
====================
micromamba install shapely descartes matplotlib scipy scikit-learn pyproj fiona rasterio cartopy xarray -c conda-forge
pip install opencv-python netcdf4
pip install git+https://github.com/proplot-dev/proplot.git@refs/pull/459/head


Error in shapely/descartes (19/nov/2024)
===========================

There are two error messages associated with shapely and descartes versions. Up today, the only solution is
applying a fix in the source code based on these comments:
https://stackoverflow.com/questions/75287534/indexerror-descartes-polygonpatch-wtih-shapely
https://stackoverflow.com/questions/76074394/typeerror-multipolygon-object-is-not-iterable 

Both issues are in the following file:
"Users/raulvalenzuela/micromamba/envs/ardatt2/lib/python3.10/site-packages/descartes/patch.py"

* Fix 1:
change line 63:
        concatenate([asarray(t.exterior)[:, :2]] +
                    [asarray(r)[:, :2] for r in t.interiors])
for (add .coords):
        concatenate([asarray(t.exterior.coords)[:, :2]] +
                    [asarray(r.coords)[:, :2] for r in t.interiors])                

* Fix 2:
change line 46:
 polygon = [Polygon(p) for p in polygon]
for (add .geoms):
 polygon = [Polygon(p) for p in polygon.geoms]