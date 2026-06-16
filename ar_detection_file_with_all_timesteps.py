#!/usr/bin/env python

"""

    Atmospheric river detection algorithm

    It uses object-based identification (via CV module)
    to isolate objects.


    TODO:
        - save more features per object (e.g. area, max flux)
        - export statistic per object
"""

import xarray as xr
import pandas as pd
from AR_DATT import ObjectTracker, Detector, Plotter

def run(dates, ivt_thres, smooth):

    # ncp = '/Users/raulvalenzuela/Library/CloudStorage/Dropbox/PythonProjects/ar_detection/ERA5_ivt/'
    # ncf = ncp + 'vertical_intergal_of_water_vapour_flux_sl_%Y_%m.nc'

    ncp = '/Users/raulvalenzuela/Library/CloudStorage/Dropbox/PythonProjects/ar_detection/ERA5_ivt/'
    ncf = ncp + 'vertical_intergal_of_water_vapour_flux_sl_%Y_%m_California.nc'

    # output_png_dir = './output_png/'
    output_png_dir = './output_png_California/'

    verbose = False
    detector = Detector(ivt_thres=ivt_thres,
                        smooth_level=smooth,
                        # shapefile_for_landfall="./shp/Chile_continental_dissolved.shp",
                        shapefile_for_landfall="./shp/ca_state/CA_State_geo_single_part.shp",
                        verbose=verbose)
    tracker = ObjectTracker(verbose=verbose)

    for time in dates:

        print(time.strftime('\n*** %Y-%m-%d %HUTC ***\n'))
        ncfile = time.strftime(ncf)
        print(ncfile)
        ivt_3D = xr.open_dataarray(ncfile)

        for ivt in ivt_3D:

            if ivt.time == time:
                #####
                # detect objects
                #####
                detector.run(ivt)

                #####
                # track objects
                #####
                objects = tracker.update(detector, time)

                #####
                # make plot
                #####
                # plotter = Plotter(detector, objects, latlims=(0, -80), lonlims=(-180, -60))
                plotter = Plotter(detector, objects, latlims=(-13, 80), lonlims=(-180, -60))
                plotter.drawDetected(output_png_dir=output_png_dir)

    return objects

if __name__ == '__main__':

    dates = pd.date_range('2023-01-01 00:00',
                          '2023-01-02 00:00',
                          freq='h'
                        )

    ivt_thres = 250
    smooth = 5
    objects = run(dates, ivt_thres, smooth)

    objects.period_beginning = dates[0]
    objects.period_ending = dates[-1]

    fmt = '%Y%m%d%H'
    date_beg = dates[0].strftime(fmt)
    date_end = dates[-1].strftime(fmt)

    file_out = f'run_ERA5_{date_beg}_{date_end}_thres_{ivt_thres}_California.csv'
    objects.export_statistics_to_csv(file_out)

    file_out = f'run_ERA5_{date_beg}_{date_end}_thres_{ivt_thres}_objects_California.csv'
    objects.export_objects_to_csv(file_out)
    
    # file_out = f'run_ERA5_{date_beg}_{date_end}_thres_{ivt_thres}_objects.pickle'
    # objects.export_objects_to_pickle(file_out)