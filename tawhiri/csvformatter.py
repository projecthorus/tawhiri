# Copyright 2022 (C) Mark Jessop
#
# This file is part of Tawhiri.
#
# Tawhiri is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# Tawhiri is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with Tawhiri.  If not, see <http://www.gnu.org/licenses/>.
import csv
from io import StringIO

from tawhiri.filenames import prediction_filename

def fix_data_longitudes(data):
    """ Fix all the longitudes in the prediction trajectory to -180 to 180. """
    for stage in data["prediction"]:
        for point in stage["trajectory"]:
            if point['longitude'] > 180.0:
                point['longitude'] = point['longitude'] - 360.0

    return data

def format_csv(data):
    """ Format a Tawhiri prediction as CSV """

    # Generate CSV data.
    _output = "datetime,latitude,longitude,altitude\n"
    for stage in data["prediction"]:
        for point in stage["trajectory"]:
            _output += f"{point['datetime']},{point['latitude']:.5f},{point['longitude']:.5f},{point['altitude']:.1f}\n"

    return {
        "filename": prediction_filename(data["request"], ".csv"),
        "data": _output
    }


def format_batch_csv(data):
    output = StringIO()
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(["launch_datetime", "datetime", "latitude", "longitude",
                     "altitude", "error"])
    for flight in data["predictions"]:
        launch = flight["launch_datetime"]
        if "error" in flight:
            writer.writerow([launch, "", "", "", "",
                             flight["error"]["description"]])
            continue
        for stage in flight["prediction"]:
            for point in stage["trajectory"]:
                writer.writerow([launch, point["datetime"],
                                 f"{point['latitude']:.5f}",
                                 f"{point['longitude']:.5f}",
                                 f"{point['altitude']:.1f}", ""])

    return {
        "filename": prediction_filename(data["request"], "_batch.csv"),
        "data": output.getvalue()
    }
