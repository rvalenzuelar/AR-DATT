
"""

    Atmospheric river detection algorithm

    It uses object-based identification (via CV module)
    to isolate objects.


    TODO:
        - save more features per object (e.g. area, max flux)
        - export statistic per object

"""


import xarray as xr
import numpy as np
from datetime import datetime, timedelta
import matplotlib.pyplot as plt
import pandas as pd
from descartes import PolygonPatch
from cartopy import crs as ccrs
from cartopy.feature import NaturalEarthFeature
from AR_DATT import CentroidTracker, Detector

from shapely.geometry import shape
import fiona

# plt.switch_backend('Qt5Agg') # need install qt bindings
plt.switch_backend('macosx') # need install python.app
# plt.switch_backend('TkAgg')  # crashes
# plt.switch_backend('GTKAgg')  # not found
# plt.switch_backend('WXAgg')  # crashes

# plt.ion()

coast = NaturalEarthFeature(category='physical', scale='10m',
                            facecolor='none', name='coastline')

with fiona.open("./shp/Chile_continental_dissolved.shp", "r") as src:
    first = next(iter(src))['geometry']
    chile_shape = shape(first)

''' get CFSR IVT for datetime '''
ncp = '/Volumes/RV_Passport/CFSR/ivt/%Y/'
ncf = ncp + '%Y%m%d%H00_ivt_pgbhnl.nc'

''' test case '''
# dates = pd.date_range('2002-05-21 06:00',
#                       '2002-05-30 06:00',
#                       freq='6H')

''' test case '''
# dates = pd.date_range('2006-07-09 00:00',
#                       '2006-07-19 12:00',
#                       freq='6H')

''' EPE case Carriel Sur '''
# dates = pd.date_range('2003-06-10 00:00',
#                       '2003-06-24 12:00',
#                       freq='6H')

''' EPE case Carriel Sur '''
# dates = pd.date_range('2001-06-18 00:00',
#                       '2001-07-13 12:00',
#                       freq='6H')

''' ZAR case '''
# dates = pd.date_range('2017-05-13 00:00',
#                       '2017-05-15 00:00',
#                       freq='6H')

''' EPE case Carriel Sur (shorter)'''
dates = pd.date_range('2001-07-01 00:00',
                      '2001-07-06 06:00',
                      freq='6H')

ivt_thres = 250

plot_sector = False

detector = Detector(ivt_thres=ivt_thres, smooth=5, target_shape=chile_shape,
                        verbose=True)
tracker = CentroidTracker(verbose=True)

proj = ccrs.PlateCarree()

if plot_sector:
    fig_size = [4.82, 4.67]
else:
    fig_size = [10.65,  4.67]

for t in dates:

    print(t.strftime('\n****** %Y-%m-%d %HUTC ******\n'))

    ds = xr.open_dataset(t.strftime(ncf))
    ds['lon'] = ds['lon'] - 360
    ds2 = ds.sel(lon=slice(-150,-60), lat=slice(-10,-50))
    ivt = np.sqrt(ds2['ivt_u']**2 + ds2['ivt_v']**2)

    fig, ax = plt.subplots(figsize=fig_size,
                            subplot_kw={'projection':proj})

    """ plot ivt image """
    ivt.plot(ax=ax, vmin=0, vmax=800, add_colorbar=False)

    """ add title """
    title_time = t.strftime('%Y-%m-%d %HUTC')
    title_ivt_thres = 'IVT_thres:{} kg m-1 s-1'.format(ivt_thres)
    ax.set_title('{}, {}'.format(title_time,title_ivt_thres),
                 ha='center')

    """ add country and coastal lines """
    ax.add_feature(coast, edgecolor='w')
    ax.add_patch(PolygonPatch(chile_shape, fc='none', ec='white'))

    """ add matplotlib contour """
    # ivt.plot.contour(levels=[ivt_thres], colors='k')

    """ detect objects """
    detector.run(ivt)
    # detector.drawObjects(ax)

    """ track objects """
    objects = tracker.update(detector, t)
    # objects.drawIDs(ax)

    # plt.tight_layout()

    if plot_sector:
        ax.set_xlim([-84, -67])
        ax.set_ylim([-40, -22])
        txt = '_sector'
    else:
        txt = '_pacific'

    # plt.show()

    nameout = './png/case_200107/ivt_detect_%Y%m%d%H_thrs_{}{}.png'. \
                    format(ivt_thres, txt)
    plt.savefig(t.strftime(nameout))
    plt.close()

# objects.export_to_csv('run_2006070900_2006071912_ivt500.csv')
