
"""

    Atmospheric Rivers Detection and Tracking Tool

    Raul Valenzuela
    2024

"""
from itertools import compress
import csv
import cv2
import numpy as np
import shapely
from shapely.geometry import mapping, Polygon, MultiPolygon, shape
from shapely.geometry.polygon import LinearRing
from shapely.ops import transform
from scipy.spatial import distance as dist
from scipy import interpolate
import pyproj
import fiona
import fiona.crs
from descartes import PolygonPatch
import rasterio.features
from affine import Affine
import ultraplot as pplt
import pickle

class ContourObject():
    """
        Object to be tracked
    """
    def __init__(self):
        self.id = None # id of object
        self.timestamps = [] # time steps while object is active
        self.centroids = [] # observed along time
        self.disappeared = 0 # check for consecutive frames
        self.active = True # dead or alive

        ######
        # statistics within the landfall area
        ######
        self.max_ldf = []
        self.min_ldf = []
        self.avr_ldf = []
        self.med_ldf = []
        self.landfall_latitudes = []


        ######
        # statistics of the object along time
        ######
        self.max_int = []
        self.min_int = []
        self.avr_int = []
        self.med_int = []
        self.avr_aspect = []
        self.avr_angle = []


    def _add_centroid(self, centroid, obID):
        """
            Centroids of IVT contours per time step
        """
        #txt = f'Adding centroid {centroid} to object {obID}'
        # print(txt)
        self.centroids.append(centroid)

    def _add_angle(self, angle):
        """
        Adds a given angle to the list of angles.
        Parameters:
            angle (float): The angle to be added to the list.
        Returns:
            None
        """
        self.avr_angle.append(float(angle))

    def _add_aspect_ratio(self, aspect_ratio):
        """
        Adds a given aspect ratio to the list of aspect ratios.
        Parameters:
            aspect_ratio (float): The aspect ratio to be added to the list.
        Returns:
            None
        """
        self.avr_aspect.append(float(aspect_ratio))

    def _add_ivtstats(self, ivtstats):
        """
            Statistics for the IVT contour per time step
        """
        self.max_int.append(float(ivtstats['max_int']))
        self.min_int.append(float(ivtstats['min_int']))
        self.avr_int.append(float(ivtstats['avr_int']))
        self.med_int.append(float(ivtstats['med_int']))

    def _add_landfallstats(self, landfallstats, obID):
        """
            Statistics for the landfall IVT area per time step
        """
        if len(landfallstats) > 0:
            print(f'Adding landfall to object {obID}')
            self.max_ldf.append(float(landfallstats['max']))
            self.min_ldf.append(float(landfallstats['min']))
            self.avr_ldf.append(float(landfallstats['avr']))
            self.med_ldf.append(float(landfallstats['med']))
        else:
            self.max_ldf.append(np.nan)
            self.min_ldf.append(np.nan)
            self.avr_ldf.append(np.nan)
            self.med_ldf.append(np.nan)

    def _add_timestamp(self, timestamp):
        self.timestamps.append(timestamp)

    def _add_landfall_latitudes(self, landfall_latitudes):
        self.landfall_latitudes.append(landfall_latitudes)

    def print(self):

        fun = lambda x: round(x,2)
        centroids = list(map(lambda x: (round(float(x[0]),2), round(float(x[1]),2)), self.centroids))

        print(f'ID: {self.id}')
        print(f'Timestamps: {self.timestamps}')
        print(f'Centroids: {centroids}')
        print(f'Max intensity: {list(map(fun,self.max_int))}')
        print(f'Min intensity: {list(map(fun,self.min_int))}')
        print(f'Avr intensity: {list(map(fun,self.avr_int))}')
        print(f'Med intensity: {list(map(fun,self.med_int))}')
        print(f'Max ldf intensity: {list(map(fun,self.max_ldf))}')
        print(f'Min ldf intensity: {list(map(fun,self.min_ldf))}')
        print(f'Avr ldf intensity: {list(map(fun,self.avr_ldf))}')
        print(f'Med ldf intensity: {list(map(fun,self.med_ldf))}')
        print(f'Landfall latitudes: {self.landfall_latitudes}')
        print(f'Angle: {list(map(fun,self.avr_angle))}')
        print(f'Aspect ratio: {list(map(fun,self.avr_aspect))}')

class ObjectCollection(list):
    """
        ObjectCollection class extends list functionality
        to perform especific duties on AR object lists

        Attributes exported come from the ContourObject class.
    """
    def __init__(self):
        self.period_beginning = None
        self.period_ending = None

    def export_objects_to_pickle(self, pkl_name):
        #####
        #    Export objects to a pickle file
        #####
        print(f'Exporting objects to {pkl_name}')
        with open(pkl_name, 'wb') as f:
            pickle.dump(self, f)

    def export_objects_to_csv(self, txt_name):
        #####
        #    Export hourly statistics per object
        #    to a csv file.
        #####
        print(f'Exporting hourly objects statistics to {txt_name}')

        with open(txt_name, mode='w', encoding='UTF-8') as outfile:
            for obj in self.__iter__():
                fmt = '%Y%m%d%H'
                timestamps = list(map(lambda x: x.strftime(fmt),obj.timestamps))
                centroids = list(map(lambda x: (round(float(x[0]),2), round(float(x[1]),2)), obj.centroids))
                fun = lambda x: round(x,2)

                outfile.write(f'ID: {obj.id}\n')
                outfile.write(f'Timestamps: {timestamps}\n')
                outfile.write(f'Centroids: {centroids}\n')
                outfile.write(f'Max intensity: {list(map(fun,obj.max_int))}\n')
                outfile.write(f'Min intensity: {list(map(fun,obj.min_int))}\n')
                outfile.write(f'Avr intensity: {list(map(fun,obj.avr_int))}\n')
                outfile.write(f'Med intensity: {list(map(fun,obj.med_int))}\n')
                outfile.write(f'Max ldf intensity: {list(map(fun,obj.max_ldf))}\n')
                outfile.write(f'Min ldf intensity: {list(map(fun,obj.min_ldf))}\n')
                outfile.write(f'Avr ldf intensity: {list(map(fun,obj.avr_ldf))}\n')
                outfile.write(f'Med ldf intensity: {list(map(fun,obj.med_ldf))}\n')
                outfile.write(f'Landfall latitudes: {obj.landfall_latitudes}\n')
                outfile.write(f'Angle: {list(map(fun,obj.avr_angle))}\n')
                outfile.write(f'Aspect ratio: {list(map(fun,obj.avr_aspect))}\n')
                outfile.write('\n')


    def export_statistics_to_csv(self, csv_name):
        #####
        #    Export agreggated statistics per object
        #    to a csv file.
        #####
        print(f'Exporting along-time objects statistics to {csv_name}')

        with open(csv_name, mode='w', encoding='UTF-8') as out_file:
            csv_writer = csv.writer(out_file, delimiter=',',
                                    quotechar='"',
                                    quoting=csv.QUOTE_MINIMAL)

            pbeg = self.period_beginning
            pend = self.period_ending

            header1 = ['Atmospheric River Detection and Tracking Tool']
            header2 = ['Along-time statistics per object']
            header3 = [f'Period: {pbeg} to {pend}']
            header4 = ['ID', 'n_steps','beg_time','end_time',
                      'avr_int','med_int','max_int','min_int',
                      'beg_lon', 'beg_lat','end_lon','end_lat',
                      'avr_angle','avr_aspect',
                      'avr_ldf0','med_ldf0','max_ldf0','min_ldf0',
                      ]

            csv_writer.writerow(header1)
            csv_writer.writerow(header2)
            csv_writer.writerow(header3)
            csv_writer.writerow(header4)

            ######
            # iterate over each object
            ######
            for obj in self.__iter__():
                obID = obj.id
                print("exporting object: ", obID)
                n_steps = len(obj.centroids)

                ######
                # time averages
                ######
                avr_int = np.round(np.mean(obj.avr_int), 1)
                med_int = np.round(np.mean(obj.med_int), 1)
                max_int = np.round(np.mean(obj.max_int), 1)
                min_int = np.round(np.mean(obj.min_int), 1)

                avr_angle = np.round(np.mean(obj.avr_angle), 1)
                avr_aspect = np.round(np.mean(obj.avr_aspect), 1)

                beg_lon = np.round(obj.centroids[0][0],2)
                beg_lat = np.round(obj.centroids[0][1],2)

                if len(obj.centroids) == 1:
                    end_lon = beg_lon
                    end_lat = beg_lat
                else:
                    end_lon = np.round(obj.centroids[-1][0],2)
                    end_lat = np.round(obj.centroids[-1][1],2)
                beg_time = obj.timestamps[0]
                end_time = obj.timestamps[-1]

                ######
                # spatial statistics
                ######
                avr_ldf = np.array(obj.avr_ldf)
                med_ldf = np.array(obj.med_ldf)
                max_ldf = np.array(obj.max_ldf)
                min_ldf = np.array(obj.min_ldf)

                if np.any(np.isfinite(avr_ldf)):
                    avr_ldf0 = np.round(avr_ldf[np.isfinite(avr_ldf)][0],1)
                    med_ldf0 = np.round(med_ldf[np.isfinite(med_ldf)][0],1)
                    max_ldf0 = np.round(max_ldf[np.isfinite(max_ldf)][0],1)
                    min_ldf0 = np.round(min_ldf[np.isfinite(min_ldf)][0],1)
                else:
                    avr_ldf0 = np.nan
                    med_ldf0 = np.nan
                    max_ldf0 = np.nan
                    min_ldf0 = np.nan

                line = [obID, n_steps,beg_time, end_time,
                        avr_int, med_int, max_int, min_int,
                        beg_lon, beg_lat, end_lon, end_lat,
                        avr_angle, avr_aspect,
                        avr_ldf0, med_ldf0, max_ldf0, min_ldf0]

                csv_writer.writerow(line)

        print('Done')


class ObjectTracker():
    ######
    # CentroidTracker class work over each time step but saves
    # the history of tracking objects.
    #
    # Returns all tracked objects detected during the
    # analyzed period.
    ######
    def __init__(self, maxDisappeared=1, tolerance=10, verbose=True):
        ######
        # Initialize the next unique object ID along with two ordered
        # dictionaries used to keep track of mapping a given object
        # ID to its centroid and number of consecutive frames it has
        # been marked as "disappeared", respectively
        ######
        self.nextObjectID = 0
        self.objects = ObjectCollection()

        ######
        # store the number of maximum consecutive frames a given
        # object is allowed to be marked as "disappeared" until we
        # need to deregister the object from tracking
        ######
        self.maxDisappeared = maxDisappeared

        ######
        # helps to print info to screen
        ######
        self.print = verboseprint(verbose)

        ######
        # max distance to consider same object
        ######
        self.tolerance = tolerance

    def update(self, detector, time):
        """
        Updates the tracking of objects based on the detected centroids.

        Parameters:
        detector (Detector): The detector object containing the detected
        centroids and other statistics.

        time (any): The current timestamp.

        Returns:
        ObjectCollection: The updated collection of tracked objects.
        """
        self.print('  Updating tracking')
        self.print('---------------------\n')

        inputCentroids = np.array(detector.out['centroids'])
        ellipses_angles = np.array(detector.out['ellipses_angles'])
        ellipses_aspects = np.array(detector.out['ellipses_aspects'])
        ivtstats = detector.ivtstats
        landfallstats = detector.landfallstats
        landfall_latitudes = detector.out['landfall_latitudes']

        group = (inputCentroids, ivtstats, landfallstats,
                    ellipses_angles, ellipses_aspects,
                    landfall_latitudes
                    )

        if not self.objects and not inputCentroids.size:
            return self.objects

        if not self.objects and inputCentroids.size:
            self.register_group(time, *group)
            return self.objects

        if inputCentroids.size:
            self.print(f'Input centroid:\n{inputCentroids}')
            self.print(f'Ellipse angles:\n{ellipses_angles}\n')
            self.update_existing_objects(time, *group)
            if inputCentroids.size:
                self.register_group(time, *group)
        else:
            self.deactivate_disappeared_objects()

        return self.objects

    def update_existing_objects(self, time, *args):
        """
            Updates the tracking of existing objects based on the detected centroids.
        """
        inputCentroids, ivtstats, landfallstats, ellipses_angles, ellipses_aspects, landfall_latitudes = args
        objectIDs = [o.id for o in self.objects if o.active]
        for obID in objectIDs:
            self.print(f'obID: {obID}')
            lastCentroid = self.objects[obID].centroids[-1]
            self.print(f'Last centroid: {lastCentroid}')

            if not inputCentroids.size:
                self.objects[obID].disappeared += 1
            else:
                idx, min_dist = self.find_closest_centroid(lastCentroid, inputCentroids)
                if min_dist < self.tolerance:
                    ######
                    # update object
                    ######
                    self.update_object(time, obID, idx, inputCentroids, ivtstats,
                                       landfallstats,  ellipses_angles, ellipses_aspects,
                                       landfall_latitudes)

                    #####
                    # remove registered values from numpy arrays
                    ####
                    inputCentroids = np.delete(inputCentroids, idx, axis=0)
                    ellipses_angles = np.delete(ellipses_angles, idx, axis=0)
                    ellipses_aspects = np.delete(ellipses_aspects, idx, axis=0)

                    #####
                    # remove registered values from list
                    ####
                    del landfallstats[idx]
                    del ivtstats[idx]
                    del landfall_latitudes[idx]

                else:
                    self.objects[obID].disappeared += 1

            if self.objects[obID].disappeared > self.maxDisappeared:
                self.objects[obID].active = False

    def find_closest_centroid(self, lastCentroid, inputCentroids):
        D = dist.cdist(np.array([lastCentroid]), inputCentroids) # cdist is Euclidian distance
        self.print(f'D: {D}')
        idx = D.argmin()
        return idx, D.flatten()[idx]

    def update_object(self, time, obID, idx, inputCentroids, ivtstats, landfallstats, ellipses_angles, ellipses_aspects, landfall_latitudes):
        self.print(f'Updating object ID: {obID} with index {idx}')
        self.print(f'Adding angle: {ellipses_angles[idx]} to obj ID {obID}\n')
        self.objects[obID]._add_centroid(inputCentroids[idx], obID)
        self.objects[obID]._add_ivtstats(ivtstats[idx])
        self.objects[obID]._add_timestamp(time)
        self.objects[obID]._add_landfallstats(landfallstats[idx], obID)
        self.objects[obID]._add_angle(ellipses_angles[idx])
        self.objects[obID]._add_aspect_ratio(ellipses_aspects[idx])
        self.objects[obID]._add_landfall_latitudes(landfall_latitudes[idx])


    def deactivate_disappeared_objects(self):
        objectIDs = [o.id for o in self.objects if o.active]
        for obID in objectIDs:
            self.objects[obID].disappeared += 1
            if self.objects[obID].disappeared > self.maxDisappeared:
                self.objects[obID].active = False

    def register_group(self, time, *args):
        """
        Registers a group of new tracking objects with the given parameters.

        Parameters:
        inputCentroids (list of tuples): A list of centroid coordinates for the new objects.
        ivtstats (list): A list of IVT statistics associated with the new objects.
        landfallstats (list): A list of landfall statistics associated with the new objects.
        landfall_angle (list): A list of angles associated with the new objects.
        time (any): The timestamp for the new objects.

        Returns:
        None

        Notes:
        - Iterates over the provided lists of centroids, IVT statistics,
          landfall statistics, and angles.
        - Registers each new object using the `register` method.
        - Prints the input centroid for each registered object if verbose mode is enabled.
        """
        # group = zip(inputCentroids, ivtstats, landfallstats, ellipses_angles, ellipses_aspects)
        # for centroid, stat, lfstat, angle, aspect in group:
        for centroid, stat, lfstat, angle, aspect, lf_lats in zip(*args):
            self.register(time, centroid, stat, lfstat, angle, aspect, lf_lats)
            self.print(f'Input centroid: {centroid}')
            self.print(f'Input angle: {angle}')
            self.print(f'Input aspect: {aspect}\n')

    def register(self, time, centroid, ivtstats, landfallstats, angle, aspect, lf_lats):
        """
        Registers a new object with the given parameters.

        Parameters:
        centroid (tuple): The centroid coordinates of the new object.
        ivtstats (dict): The IVT statistics associated with the new object.
        time (datetime): The timestamp for the new object.
        landfallstats (dict): The landfall statistics associated with the new object.
        landfall_angle (any): The angles associated with the new object.

        Returns:
        None

        Notes:
        - Initializes a new instance of ContourObject.
        - Assigns a unique ID to the new object.
        - Adds the centroid, IVT statistics, timestamp, landfall statistics, and angles to the new object.
        - Appends the new object to the list of tracked objects.
        - Increments the nextObjectID for future objects.
        """
        self.print('--Tracking new object--')

        obj = ContourObject()

        obj.id = self.nextObjectID
        self.print(f'new obID: {obj.id}')

        obj._add_centroid(centroid, obj.id)
        obj._add_ivtstats(ivtstats)
        obj._add_timestamp(time)
        obj._add_landfallstats(landfallstats, obj.id)
        obj._add_angle(angle)
        obj._add_aspect_ratio(aspect)
        obj._add_landfall_latitudes(lf_lats)

        self.objects.append(obj)
        self.nextObjectID += 1

class Detector():
    """
    The Detector class processes each time step to detect atmospheric
    rivers present in the scene. It returns all objects detected that
    fit the threshold criteria.
    """
    def __init__(self, ivt_thres=None, smooth_level=None, shapefile_for_landfall=None,
                        verbose=True):
        """
        Initializes the Detector class with the given parameters.

        Args:
            ivt_thres (int, optional):
                IVT threshold to detect. Defaults to None.

            smooth_level (_type_, optional):
                Blur level applied to the image with CV. Defaults to None.

            shapefile_for_landfall (_type_, optional):
                Path to shapefile to apply the intersection of atmospheric rivers
                with the continent. Defaults to None.

            verbose (bool, optional):
                Print some outputs for debugging and verification. Defaults to True.
        """
        self.ivt_thres = ivt_thres
        self.smooth = smooth_level
        self.shapefile_for_landfall = shapefile_for_landfall
        self.target_shape = None
        self.out = None
        self.ivtstats = None
        self.landfallstats = None
        # self.landfall_angle = None
        self.verbose_status = verbose
        self.print = verboseprint(verbose)
        self.ivt_time = None
        # self.min_geo_cnt_area = 80000  # km2
        self.min_geo_cnt_area = 120E3  # km2

    def run(self, ivt):
        """
        Detects atmospheric river objects in a given
        IVT (Integrated Vapor Transport) timestep.

        Parameters:
        ivt (DataFrame): A DataFrame representing one
        timestep of gridded IVT data.

        Returns:
        None

        Prints:
        - Detection process information if verbose mode is enabled.

        Notes:
        - Sets the IVT time attribute.
        - Initializes minimum geographic contour area for detection.
        """
        self.print('  Detecting objects')
        self.print('---------------------\n')

        self.ivt_time = ivt.time

        ######
        # function to interpolate from cv2 pixels
        # to geographic coordinates
        ######
        pixel2geo = pixel_to_geo(ivt)

        ######
        # Shapefile used to detect landfalling contours
        ######
        with fiona.open(self.shapefile_for_landfall, "r") as src:
            first = next(iter(src))['geometry']
            self.target_shape = shape(first)

        ar_contours = []
        ar_areas_km2 = []
        centroids = []
        ellipses_angles = []
        ellipses_aspects = []
        ellipses_polygon = []
        landfall_polygon = []
        landfall_statistics = []
        landfall_latitudes = []

        ####
        # Return all objects detected in the scene
        ####
        contours, ivtstats = self.get_all_objects_in_timestep(ivt,
                                                  self.verbose_status
                                                  )
        check_list = np.zeros(len(contours))

        for i, cnt in enumerate(contours):
            self.print(f'Contour {i+1} of {len(contours)}\n')

            ######
            # centroid of contour
            ######
            M = cv2.moments(cnt)  # moments
            cx = float(M['m10']/M['m00'])
            cy = float(M['m01']/M['m00'])
            centroid_lon, centroid_lat = pixel2geo(cx, cy)

            ######
            # using this to filter out contours over
            # Argentina and Brazil
            ######
            max_lon = self.target_shape.bounds[2]
            # max_lon = float(ivt.longitude.max())

            ######
            # required for later cv2 processing
            ######
            if centroid_lon < max_lon:
                contour_pixels = np.vstack(cnt)

                ######
                # check that contour is within domain boundaries
                ######
                if all(value >= 0 for value in contour_pixels[:,0]):

                    ######
                    # objects polygons
                    ######
                    contour_lons, contour_lats = pixel2geo(contour_pixels[:,0], contour_pixels[:,1])

                    ######
                    # creates shapely Polygon object
                    ######
                    geo_cnt = Polygon(zip(contour_lons, contour_lats))
                    geo_cnt_area = get_area_in_km2(geo_cnt)

                    if geo_cnt_area > self.min_geo_cnt_area:

                        ######
                        # add area of contour in km2
                        ######
                        ar_areas_km2.append(geo_cnt_area)

                        ######
                        # add contour polygon in geographic coordinates
                        ######
                        ar_contours.append(geo_cnt)

                        ######
                        # add centroid of contour in geographic coordinates
                        #####
                        centroids.append(np.array((centroid_lon, centroid_lat)))
                        self.print(f'Centroid pixel: ({cx}, {cy})')
                        self.print(f'Centroid geoid: ({centroid_lon}, {centroid_lat})')

                        ######
                        # compute contour ellipse
                        ######
                        ellipse = cv2.fitEllipseDirect(cnt) #returns rotated rectangle

                        ######
                        # At this point ellipses in pixel units can be valid and
                        # have negative values. Before converting to geographic
                        # we check that all values are positive.
                        ######
                        poly_elli = ellipse_param_to_poly(ellipse) #pixel vertices
                        if all(poly_elli[:,0]>=0) and all(poly_elli[:,1]>=0):
                            elli_lons, elli_lats = pixel2geo(poly_elli[:,0], poly_elli[:,1])
                            poly_elip = Polygon(zip(elli_lons, elli_lats))

                            #####
                            # Add ellipse polygon in geographic coordinates
                            #####
                            ellipses_polygon.append(poly_elip)
                        else:
                            ######
                            # if ellipse lays outside the domain
                            # then append None
                            ######
                            ellipses_polygon.append(None)

                        aspect_ratio = ellipse[1][1]/ellipse[1][0]
                        ellipses_aspects.append(aspect_ratio)
                        ellipses_angles.append(ellipse[2])
                        self.print(f'Aspect ratio: {aspect_ratio}')
                        self.print(f'Angle: {ellipse[2]}\n')

                        check_list[i] = 1

                        ######
                        # convert contour polygon to linering
                        ######
                        lring = LinearRing(list(geo_cnt.exterior.coords))

                        ######
                        # intersects contour polygon with input shapefile (land to be intersected by Atmospheric River),
                        # it returns a MultiLineString object of landfall area
                        ######
                        landfall = lring.intersection(self.target_shape)
                        print("===== landfall =====")
                        print(landfall.geom_type)
                        print("======================")
                        ######
                        # it checks if this object made landfall
                        # (this is faster than using
                        # x.interesects(y) method)
                        ######
                        if (not np.isnan(landfall.bounds).all()) and \
                            (landfall.geom_type == 'MultiLineString'):
                            print('AR landfall found!!\n')

                            ######
                            # TopologicalError from shapely can be solved
                            # by using a smooth level in Detector
                            ######
                            try:
                                ######
                                # Intersects IVT contour (geo_cnt) with shapefile
                                # polygon to get landfall area
                                ######
                                landfall2 = geo_cnt.intersection(self.target_shape)
                                self_intersection = False
                            except shapely.errors.TopologicalError:
                                ######
                                # if there is a self-intersection issue
                                ######
                                geo_cnt2 = geo_cnt.buffer(0)
                                landfall2 = geo_cnt2.intersection(self.target_shape)
                                self_intersection = True

                            print("===== landfall2 =====")
                            print('geo_cnt type', geo_cnt.geom_type)
                            print('shapefile type', self.target_shape.geom_type)
                            print('landfall type', landfall2.geom_type)
                            print('Self_intersection: ',self_intersection)
                            print("======================")

                            if landfall2.geom_type == 'Polygon':
                                landfall2 = MultiPolygon([landfall2])
                            
                            # Extract landfall max/min latitude coordinates
                            latitudes = []
                            for polygon in landfall2.geoms:
                                for coord in polygon.exterior.coords:
                                    latitudes.append(coord[1])  # Latitude is the second value in the tuple
                            min_latitude = round(min(latitudes),2)
                            max_latitude = round(max(latitudes),2)
                            landfall_latitudes.append((min_latitude, max_latitude))
                            print(f"Landfall Minimum Latitude: {min_latitude}")
                            print(f"Landfall Maximum Latitude: {max_latitude}\n")

                            landfall_polygon.append(landfall2)

                            ######
                            # Get statistics for entire landfall area
                            ######
                            ivt_landfall_stats = landfall_stats(ivt, landfall2)
                            landfall_statistics.append(ivt_landfall_stats)

                        else:
                            landfall_polygon.append([])
                            landfall_statistics.append([])
                            landfall_latitudes.append(())
                    else:
                        landfall_statistics.append([])
                        self.print('Contour area too small\n')
                else:
                    landfall_statistics.append([])
                    self.print('Contour outside domain\n')
            else:
                landfall_statistics.append([])
                self.print('Centroid is not over Pacific\n')

        outdict = {"contours": ar_contours,
                    "centroids": centroids,
                    "ellipses_angles": ellipses_angles,
                    "ellipses_aspects": ellipses_aspects,
                    "landfall_polygon": landfall_polygon,
                    "ellipses_polygon": ellipses_polygon,
                    "landfall_latitudes": landfall_latitudes, # <- TODO: MAKE THIS TO REGISTER TO OBJECTS
                   }
        self.out = outdict

        ######
        # ivtstats retains stats for valid contours
        # only
        ######
        valid_ivtstats = list(compress(ivtstats, check_list))
        valid_landfallstats = list(compress(landfall_statistics, check_list))

        self.ivtstats = valid_ivtstats
        self.landfallstats = valid_landfallstats

    def get_all_objects_in_timestep(self,ivt,verbose_status=False):
        """
        Processes the given IVT (Integrated Vapor Transport) data to extract and analyze objects.

        Parameters:
        ivt (DataFrame): A DataFrame containing the IVT data.

        Returns:
        - Contours detected with CV2 (cv2 contour object)
        - IVT statistics for each contour (dict)

        Prints:
        - IVT threshold and smoothing level.
        - Verbose debugging information if enabled.

        Notes:
        - Scales the IVT data to a range of [0, 255] for further processing.
        """
        print(f'IVT_thres: {self.ivt_thres} kg m-1 s-1\n')
        print(f'Smooth level: {self.smooth}\n')

        ######
        # use True for debugging
        ######
        verbose = verboseprint(verbose_status)

        # rows, cols = ivt.shape
        max_ivt = ivt.values.max()
        max_int = 255 # max integer in scaled array

        #######
        # ivt scaled to [0, 255]
        #######
        img_gray = (max_int * ivt.values/max_ivt).astype('uint8')

        ######
        # resize is needed
        ######
        # scale_size = 1
        # img_gray =  cv2.resize(img_gray,(cols*scale_size,rows*scale_size))

        ######
        # ivt threshold scaled in the [0,255] range
        ######
        thres_scaled = int(np.ceil((max_int*self.ivt_thres/max_ivt)))
        verbose('Thres_scaled: {}'.format(thres_scaled))

        ######
        # smooth image to get soften contours and avoid later
        # shapely processing issues
        ######
        if self.smooth is not None:
            input_img = cv2.blur(img_gray,(self.smooth, self.smooth))
        else:
            input_img = img_gray

        ######
        # This loop gets contours for a given (scaled) ivt threshold
        # (between 0 and 255). There are cases when the min ivt value
        # within the contour area is lower then the ivt threshold
        # requested, so the loop will iterate until the min requested
        # ivt theshold is achieved in each contour.
        ######
        offset = 0
        done = False
        while not done:
            ######
            # original threshold incremented by one if contours
            # fail to produce ivt containing that minimum value
            ####
            _ , thresh = cv2.threshold(input_img, thres_scaled+offset, max_int,
                                        cv2.THRESH_BINARY)
            contours, hierarchy = cv2.findContours(thresh,
                                                    cv2.RETR_TREE,
                                                    cv2.CHAIN_APPROX_NONE)
            len_cnts = len(contours)
            check_list = np.zeros(len_cnts)
            for n, cnt in enumerate(contours):
                out = extract_values_from_cnt(img_gray, cnt)
                out_min_value = np.min(out[np.nonzero(out)])
                if out_min_value >= thres_scaled:
                    check_list[n] = 1

            if all(check_list):
                done = True
                final_thres = thres_scaled+offset
            else:
                offset += 1

        verbose(f'Final thresh: {final_thres}')

        ######
        # remove embedded contorus
        ######
        contours = removeChilds(contours, hierarchy)

        ######
        # retrieve contours that have non-zero moments
        # and more than 4 points
        #####
        contours_filtered = []
        for cnt in contours:
            M = cv2.moments(cnt)
            if all(value==0 for value in M.values()) or len(cnt) < 5:
                continue
            contours_filtered.append(cnt)

        ######
        # after we have the final contours, get the
        # ivt statistics for each one of them
        ######
        ivtstats = []
        for cnt in contours_filtered:
            out = extract_values_from_cnt(img_gray, cnt)
            ivt = out*max_ivt/255
            avr_ivt_cnt = np.mean(ivt[np.nonzero(ivt)])
            max_ivt_cnt = np.max(ivt[np.nonzero(ivt)])
            min_ivt_cnt = np.min(ivt[np.nonzero(ivt)])
            med_ivt_cnt = np.median(ivt[np.nonzero(ivt)])

            ####
            # Statistics for each contour
            ####
            ivtstats.append({'max_int': max_ivt_cnt,
                             'min_int': min_ivt_cnt,
                             'avr_int': avr_ivt_cnt,
                             'med_int': med_ivt_cnt
                            })

            out_min_value = np.min(out[np.nonzero(out)])
            out_max_value = np.max(out[np.nonzero(out)])
            verbose(f'Min value in cnt: {out_min_value}')
            verbose(f'Max value in cnt: {out_max_value}')
            ivt_min_value = out_min_value*max_ivt/255
            ivt_max_value = out_max_value*max_ivt/255
            verbose(f'Min value in ivt: {ivt_min_value}')
            verbose(f'Max value in ivt: {ivt_max_value}')

        return contours_filtered, ivtstats

class Plotter():

    def __init__(self, detected, objects, lonlims, latlims):
        self.ivt_time = detected.ivt_time
        self.ivt_thres = detected.ivt_thres
        self.smooth = detected.smooth
        self.out = detected.out
        self.objects = objects
        self.lonlims = lonlims
        self.latlims = latlims

    def drawDetected(self,output_png_dir='./'):
        """
            Produce a plot with detected objects
        """
        fig = pplt.figure(figsize=(8,5))
        ax = fig.subplots(proj='eqc')
        time = str(self.ivt_time.dt.strftime('%Y-%m-%d %H:%M UTC').values)
        thres = self.ivt_thres
        smooth = self.smooth
        title = f'AR-DATT output {time} \n'
        title += f'Threshold: {thres} kg m-1 s-1, Smooth: {smooth}'
        ax.format(
            suptitle=title,
            coast=True,
            latlines=30, lonlines=30,
            lonlim=self.lonlims,
            latlim=self.latlims,
            labels=True
        )

        #####
        # These lists are not in the same order as objects list.
        # NEED TO FIX THIS
        ####
        contours = self.out['contours']
        centroids = self.out['centroids']
        lnfs = self.out['landfall_polygon']
        ellipses = self.out['ellipses_polygon']
        ellip_aspects = self.out['ellipses_aspects']
        ellip_angles = self.out['ellipses_angles']

        ## consider adding to verboseprint
        # print(ellip_aspect)
        # print(ellip_angle)
        # print([obj.id for obj in self.objects])

        type1 = shapely.geometry.multipolygon.MultiPolygon
        type2 = shapely.geometry.polygon.Polygon

        group = zip(contours, centroids, lnfs ,ellipses)
        for cnt, cid, lnf, elp in group:
            ax.add_patch(PolygonPatch(cnt, fc='none', ec='red', lw=2))
            if elp is not None:
                ax.add_patch(PolygonPatch(elp, fc='none', ec='blue', lw=1))
            ax.plot(cid[0], cid[1],'o', color='b')

            if (isinstance(lnf,type1) and len(lnf.geoms) > 0) or isinstance(lnf,type2):
                ax.add_patch(PolygonPatch(lnf, fc='blue', ec='none', alpha=0.5))

        # for obj, angle, aspect in zip(self.objects, ellip_angles, ellip_aspects):
        #     text = f"ID {obj.id}\nangle:{angle:.1f}\naspect:{aspect:.1f}"
        #     lontxt,lattxt = obj.centroids[-1]
        #     if obj.active:
        #         ax.text(lontxt,lattxt,text,va='bottom')

        for obj in self.objects:
            text = f"ID {obj.id}\nangle:{obj.avr_angle[-1]:.1f}\naspect:{obj.avr_aspect[-1]:.1f}"
            lontxt,lattxt = obj.centroids[-1]
            if obj.active:
                ax.text(lontxt,lattxt,text,va='bottom')

        time = str(self.ivt_time.dt.strftime('%Y%m%d_%H%M_UTC').values)
        output = output_png_dir + f'ar_datt_objects_{time}_th{thres}.png'
        fig.savefig(output, dpi=150)
        pplt.close()

def pixel_to_geo(input_ds):
    """
    Creates function to_geo that converts pixel
    coordinates to geographic coordinates.

    Parameters:
    input_ds (xarray.Dataset): An xarray Dataset containing the longitude
    and latitude dimensions or variables.

    Returns:
    tuple: A tuple containing two interpolation functions:
        - flon: Function to convert pixel x-coordinates to longitudes.
        - flat: Function to convert pixel y-coordinates to latitudes.

    Notes:
    - The function checks if the input dataset has 'longitude' and 'latitude' dimensions.
      If not, it uses 'lon' and 'lat' variables instead.
    - The convertion functions are created using scipy's `interp1d` method.
    """
    if 'longitude' in input_ds.dims:
        longitude_array = input_ds.longitude
        latitude_array = input_ds.latitude
    else:
        longitude_array = input_ds.lon
        latitude_array = input_ds.lat

    ######
    # Image size in pixels
    ######
    lon_size = len(longitude_array)
    lat_size = len(latitude_array)

    xi = np.arange(lon_size).astype(float)
    yi = np.arange(lat_size).astype(float)

    flon = interpolate.interp1d(xi, longitude_array)
    flat = interpolate.interp1d(yi, latitude_array)

    def to_geo(cx, cy):
        cx = np.array(cx).astype(float)
        cy = np.array(cy).astype(float)
        cx[cx>=lon_size] = np.nan
        cy[cy>=lat_size] = np.nan
        return flon(cx),flat(cy)

    return to_geo

def ellipse_param_to_poly(cvEllipse):

    center = (int(cvEllipse[0][0]), int(cvEllipse[0][1]))
    axes = (int(cvEllipse[1][0] / 2), int(cvEllipse[1][1] / 2))
    angle = int(cvEllipse[2])
    return cv2.ellipse2Poly(center, axes, angle, 0, 360, 1)

def ellipse_equation(center,width,height,phi):

    a = np.array([np.radians(v) for v in list(range(0, 360))])
    th = phi
    w = width
    h = height
    xe = w*np.cos(a)*np.cos(th) - h*np.sin(a)*np.sin(th) + center[0]
    ye = w*np.cos(a)*np.sin(th) + h*np.sin(a)*np.cos(th) + center[1]
    return xe, ye

def verboseprint(status):

    if status:
        def printer(*args):
            # Print each argument separately so caller doesn't need to
            # stuff everything to be printed into a single string
            for arg in args:
                print(arg),
    else:
        def printer(*args):
            pass

    return printer

def get_area_in_km2(geo_polygon):

    proj = pyproj.Transformer.from_proj(
                pyproj.Proj('epsg:4326'), # WGS84 [degree]
                pyproj.Proj('epsg:3857'), # WGS84 spherical mercator [m]
                always_xy=True
                )

    s_new = transform(proj.transform, geo_polygon)

    return s_new.area*1e-6

def save_to_shapefile(geo_polygon, outname):
    ######
    # Define a polygon feature geometry with one attribute
    ######
    schema = {
        'geometry': 'Polygon',
        'properties': {'id': 'int'},
    }

    ######
    # geographic crs
    ######
    wgs84 = fiona.crs.from_epsg(4326)

    # Write a new Shapefile
    with fiona.open(outname, 'w', crs=wgs84, driver='ESRI Shapefile',
                    schema=schema) as shp:
        ## If there are multiple geometries, put the "for" loop here
        shp.write({
            'geometry': mapping(geo_polygon),
            'properties': {'id': 123},
        })

def removeChilds(contours, hierarchy):
    parents = hierarchy[0][:,3]
    indexes = np.where(parents > -1)[0]
    contours_list = list(contours)
    for index in sorted(indexes, reverse=True):
        del contours_list[index]

    contours = tuple(contours_list)
    return contours

def extract_values_from_cnt(img_gray, cnt):
    mask = np.zeros_like(img_gray)
    out = np.zeros_like(img_gray)
    fill_value = 255
    thickness = -1  # Filled
    all_cnt = -1
    cv2.drawContours(mask, [cnt], all_cnt, fill_value, thickness)
    out[mask==fill_value] = img_gray[mask==fill_value]
    return out

def clip_to_polygon(array, polygon):

    """
        Return masked array
    """

    if 'longitude' in array.dims:
        longitude_array = array.longitude
        latitude_array = array.latitude
    else:
        longitude_array = array.lon
        latitude_array = array.lat

    pixel_in_degs = 0.5

    lbds = polygon.bounds
    lonv = longitude_array
    latv = latitude_array
    lef, rgt = find_nearest_index(lonv, [lbds[0], lbds[2]])
    low, upp = find_nearest_index(latv, [lbds[1], lbds[3]])
    clipped = array[upp:low+1, lef:rgt+1]
    a = pixel_in_degs
    b = 0
    c = lbds[0]
    d = 0
    e = -pixel_in_degs # not sure why has to be negative
    f = lbds[3]

    shifted_affine = Affine(a, b, c, d, e, f)

    ####
    #  create a mask using the geometry
    #  anything the geometry touches with be 0, otherwise 1
    ###
    mask = rasterio.features.rasterize(
        [(polygon, 0)],
        out_shape=clipped.shape,
        transform=shifted_affine,
        fill=1,
        all_touched=True,
        dtype=np.uint8
    )

    ######
    # convert to masked array
    ######
    clippedm = np.ma.array(clipped)

    ######
    # apply the mask to clipped (bitwise OR)
    ######
    clippedm.mask = clippedm.mask | mask

    return clippedm

def landfall_stats(array, polygon):
    """ Return max, min, mean and median values of the array clipped to the polygon

    Args:
        array (Xarray): IVT array
        polygon (OpenCV object): polygon with landfall area (intersection
        of IVT contour and Chile shapefile)

    Returns:
        Dictionary with max, min, mean and median values
    """
    ivt_landfall = clip_to_polygon(array, polygon)

    lmax = ivt_landfall.max()
    lmin = ivt_landfall.min()
    lavr = ivt_landfall.mean()
    lmed = np.ma.median(ivt_landfall)

    out = {'max': lmax,'min': lmin,'avr': lavr,'med': lmed}

    return out

def find_nearest_index(array, values):
    """
        https://stackoverflow.com/questions/2566412/
        find-nearest-value-in-numpy-array
    """
    array = np.asarray(array)
    idxs = []
    for value in values:
        idx = (np.abs(array - value)).argmin()
        idxs.append(idx)

    return np.array(idxs)
