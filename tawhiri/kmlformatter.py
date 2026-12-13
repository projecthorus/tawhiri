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
from xml.sax.saxutils import escape

from tawhiri.filenames import prediction_filename

def _standard_description(request):
    return f"Ascent rate: {request['ascent_rate']:.1f}, descent rate: {request['descent_rate']:.1f}, with burst at {request['burst_altitude']:.1f}m."


def _path_placemark(prediction, description):
    coordinates = "".join(
        f"{point['longitude']:.5f},{point['latitude']:.5f},{point['altitude']:.1f}\n"
        for stage in prediction for point in stage["trajectory"])
    return f"""<Placemark>
<name>Flight path</name>
<description>{description}</description>
<styleUrl>#yellowPoly</styleUrl>
<LineString>
<extrude>1</extrude>
<tesselate>1</tesselate>
<altitudeMode>absolute</altitudeMode>
<coordinates>
{coordinates}
</coordinates>
</LineString></Placemark>"""


def _standard_placemarks(prediction):
    # Launch
    _point = prediction[0]['trajectory'][0]
    _launch = f"""
<Placemark>
<name>Balloon Launch</name>
<description>Balloon launch at {_point['latitude']:.5f},{_point['longitude']:.5f}, at {_point['datetime']}.</description>
<Point><altitudeMode>absolute</altitudeMode><coordinates>{_point['longitude']:.5f},{_point['latitude']:.5f},{_point['altitude']:.1f}</coordinates></Point>
</Placemark>
"""
    # Burst
    _point = prediction[0]['trajectory'][-1]
    _burst = f"""
<Placemark>
<name>Balloon Burst</name>
<description>Balloon burst at {_point['latitude']:.5f},{_point['longitude']:.5f}, at {_point['datetime']}.</description>
<Point><altitudeMode>absolute</altitudeMode><coordinates>{_point['longitude']:.5f},{_point['latitude']:.5f},{_point['altitude']:.1f}</coordinates></Point>
</Placemark>
"""
    # Landing
    _point = prediction[-1]['trajectory'][-1]
    _landing = f"""
<Placemark>
<name>Balloon Landing</name>
<description>Balloon landing at {_point['latitude']:.5f},{_point['longitude']:.5f}, at {_point['datetime']}.</description>
<Point><altitudeMode>absolute</altitudeMode><coordinates>{_point['longitude']:.5f},{_point['latitude']:.5f},{_point['altitude']:.1f}</coordinates></Point>
</Placemark>
"""
    return _launch + _burst + _landing


def _document(name, description, body):
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2">
<Document>
<name>{name}</name>
<description>{description}</description>
<Style id="yellowPoly">
<LineStyle>
<color>7f00ffff</color>
<width>4</width>
</LineStyle>
<PolyStyle>
<color>7f00ff00</color>
</PolyStyle>
</Style>
{body}
</Document></kml>
"""


def _flight_folder(flight, path_description):
    if "error" in flight:
        content = f"<description>{escape(flight['error']['description'])}</description>"
    else:
        path = _path_placemark(flight["prediction"], path_description)
        content = f"{path}\n{_standard_placemarks(flight['prediction'])}"
    return f"""<Folder>
<name>Launch {flight['launch_datetime']}</name>
{content}
</Folder>"""


def format_kml(data):
    """ Format a Tawhiri prediction as KML """

    # Flight Path Descriptions
    if data['request']['profile'] == "standard_profile":
        # Standard Profile
        _linestr_description = _standard_description(data['request'])
        _flight_info = f"Flight Data for start time {data['request']['launch_datetime']}, at site: {data['request']['launch_latitude']:.4f},{data['request']['launch_longitude']:.4f}, standard flight profile."
    elif data['request']['profile'] == "float_profile":
        # Float Profile
        _linestr_description = f"Ascent rate: {data['request']['ascent_rate']:.1f}, with float at {data['request']['float_altitude']:.1f}m."
        _flight_info = f"Flight Data for start time {data['request']['launch_datetime']}, at site: {data['request']['launch_latitude']:.4f},{data['request']['launch_longitude']:.4f}, float profile, with {data['request']['float_altitude']:.1f}m float."
    elif data['request']['profile'] == "reverse_profile":
        # Reverse Profile
        _linestr_description = f"Reverse Prediction with ascent rate: {data['request']['ascent_rate']:.1f}, with start altitude at {data['request']['launch_altitude']:.1f}m."
        _flight_info = f"Reverse prediction for start time {data['request']['launch_datetime']}, at start point: {data['request']['launch_latitude']:.4f},{data['request']['launch_longitude']:.4f} at {data['request']['launch_altitude']:.4f}m altitude."
    else:
        raise InternalException("Unknown Flight Profile for KML export.")


    # Generate Placemark information
    _placemarks = ""
    if data['request']['profile'] == "standard_profile":
        _placemarks += _standard_placemarks(data["prediction"])

    elif data['request']['profile'] == "float_profile":
        # Float Profile
        # Launch
        _point = data["prediction"][0]['trajectory'][0]
        _launch = f"""
<Placemark>
<name>Balloon Launch</name>
<description>Balloon launch at {_point['latitude']:.5f},{_point['longitude']:.5f}, at {_point['datetime']}.</description>
<Point><altitudeMode>absolute</altitudeMode><coordinates>{_point['longitude']:.5f},{_point['latitude']:.5f},{_point['altitude']:.1f}</coordinates></Point>
</Placemark>
"""
        # Float Start
        _point = data["prediction"][0]['trajectory'][-1]
        _float = f"""
<Placemark>
<name>Float Start</name>
<description>Float start at {_point['latitude']:.5f},{_point['longitude']:.5f}, at {_point['datetime']}.</description>
<Point><altitudeMode>absolute</altitudeMode><coordinates>{_point['longitude']:.5f},{_point['latitude']:.5f},{_point['altitude']:.1f}</coordinates></Point>
</Placemark>
"""
        # Prediction End
        _point = data["prediction"][-1]['trajectory'][-1]
        _end = f"""
<Placemark>
<name>Prediction End</name>
<description>Prediction end at {_point['latitude']:.5f},{_point['longitude']:.5f}, at {_point['datetime']}.</description>
<Point><altitudeMode>absolute</altitudeMode><coordinates>{_point['longitude']:.5f},{_point['latitude']:.5f},{_point['altitude']:.1f}</coordinates></Point>
</Placemark>
"""
        _placemarks += _launch + _float + _end

    elif data['request']['profile'] == "reverse_profile":
        # Reverse Profile
        _point = data["prediction"][0]['trajectory'][0]
        _start = f"""
<Placemark>
<name>Start</name>
<description>Start at {_point['latitude']:.5f},{_point['longitude']:.5f}, at {_point['datetime']}.</description>
<Point><altitudeMode>absolute</altitudeMode><coordinates>{_point['longitude']:.5f},{_point['latitude']:.5f},{_point['altitude']:.1f}</coordinates></Point>
</Placemark>
"""
        _point = data["prediction"][-1]['trajectory'][-1]
        _launch = f"""
<Placemark>
<name>Launch Prediction</name>
<description>Launch predicted at {_point['latitude']:.5f},{_point['longitude']:.5f}, at {_point['datetime']}.</description>
<Point><altitudeMode>absolute</altitudeMode><coordinates>{_point['longitude']:.5f},{_point['latitude']:.5f},{_point['altitude']:.1f}</coordinates></Point>
</Placemark>
"""
        _placemarks += _start + _launch

    else:
        raise InternalException("Unknown Flight Profile for KML export.")

    # Generate the final KML output
    _path = _path_placemark(data["prediction"], _linestr_description)
    _output = _document("Flight Path", _flight_info, f"{_path}\n{_placemarks}")

    return {
        "filename": prediction_filename(data["request"], ".kml"),
        "data": _output
    }


def format_batch_kml(data):
    request = data["request"]
    description = f"Batch predictions from {request['launch_datetime']}, at site: {request['launch_latitude']:.4f},{request['launch_longitude']:.4f}, standard flight profile."
    path_description = _standard_description(request)
    folders = "\n".join(_flight_folder(flight, path_description)
                        for flight in data["predictions"])

    return {
        "filename": prediction_filename(request, "_batch.kml"),
        "data": _document("Flight Paths", description, folders)
    }
