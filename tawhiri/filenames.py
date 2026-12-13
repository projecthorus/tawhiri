# Copyright 2026 (C) Tawhiri contributors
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
from dateutil.parser import parse


def prediction_filename(request, suffix):
    launch = parse(request["launch_datetime"]).strftime("%Y%m%d-%H%M%SZ")
    dataset = parse(request["dataset"]).strftime("%Y%m%d%HZ")
    return (f"{launch}_{request['launch_latitude']:.4f}_"
            f"{request['launch_longitude']:.4f}_{request['profile']}_"
            f"{dataset}{suffix}")
