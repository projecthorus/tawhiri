# T&#257;whirim&#257;tea

[![Documentation Status](https://readthedocs.org/projects/tawhiri/badge/?version=latest)](https://readthedocs.org/projects/tawhiri/?badge=latest)

## Introduction

Tawhiri is the name given to the next version of the CUSF Landing Prediction
Software, which will probably be different enough from the current version
(see below) to warrant a new name.

The name comes from a
[M&#257;ori](http://en.wikipedia.org/wiki/M%C4%81ori_people)
god of weather, which rather aptly
&ldquo;drove Tangaroa and his progeny into the sea &rdquo;
[(WP)](http://en.wikipedia.org/wiki/Tawhiri).

This repository is a fork of the original [CUSF repository](https://github.com/cuspaceflight/tawhiri) with the following additions:
* Docker container build scripts.
* Addition of 'reverse profile' predictions, allowing estimation of balloon launch sites.
* Addition of KML and CSV formatted responses.

### SondeHub Tawhiri Instance
An instance of this predictor is used within the [SondeHub](https://sondehub.org) Radiosonde and Amateur balloon tracking database and mapping system, with the main API URL available at: https://api.v2.sondehub.org/tawhiri  (e.g. replace http://predict.cusf.co.uk/api/v1/ in the CUSF [API documentation](https://tawhiri.readthedocs.io/en/latest/api.html) with https://api.v2.sondehub.org/tawhiri)

Please note this API is intended for use by the SondeHub and SondeHub-Amateur tracker websites, for other internal SondeHub use, and limited use by other amateur high-altitude-ballooning applications (e.g. ChaseMapper). If you intend to use this API heavily, or in a commercial setting, please [contact us](https://github.com/projecthorus/sondehub-infra/wiki#contacts) to discuss options. Heavy use of this API may result in it rate limiting or IP blocks. 


## More information

Please see the [CUSF wiki](http://www.cusf.co.uk/wiki/), which contains pages
on [Tawhiri](http://www.cusf.co.uk/wiki/tawhiri:start) and [prediction in
general](http://www.cusf.co.uk/wiki/landing_predictor).

[More detailed API and setup documentation](http://tawhiri.cusf.co.uk/).

## Setup

### Predictor

Use 64-bit Python 3.11 or newer with a C compiler and Python development
headers. Pip installs Cython in the isolated build environment.

```bash
python3.14 -m venv venv
source venv/bin/activate
python -m pip install -e .
```

Repeat the install after editing Cython files.

Run with:
```bash
tawhiri-webapp runserver
```

### Running Locally for testing

The default paths are `/srv/tawhiri-datasets/` for wind files named by UTC
forecast hour (`YYYYMMDDHH`) and `/srv/ruaumoko-dataset` for elevation.
To use a local directory containing both, create a Python settings file:

```bash
cat > settings.py <<EOF
WIND_DATASET_DIR = "$PWD/dataset"
ELEVATION_DATASET = "$PWD/dataset/ruaumoko-dataset"
EOF
export TAWHIRI_SETTINGS="$PWD/settings.py"
tawhiri-webapp runserver
```

### Downloader

The downloader was written before Python had good cooperative concurrency
support, and so is instead a [separate
application](https://github.com/cuspaceflight/tawhiri-downloader) in OCaml.

A containerised version of tawhiri-downloader, intended for use within the [SondeHub system](https://github.com/projecthorus/sondehub-infra/wiki) is available here: https://github.com/projecthorus/tawhiri-downloader-container/

## License

Tawhiri is Copyright 2014 (see AUTHORS & individual files) and licensed under
the [GNU GPL 3](http://gplv3.fsf.org/) (see LICENSE).
