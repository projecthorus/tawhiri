Introduction
============

The project is separated into three parts:

* the predictor: provides an API over which requests for a prediction can be made. This API is public, and can be used by main predictor web UI, as a live predictor by mapping software, and potential future uses we haven't thought of.
* the web UI
* the dataset downloader: runs as a single standalone separate process, watches for new datasets published by the NOAA and retrieves them.

Setup & Installation
--------------------

Predictor
~~~~~~~~~

Use 64-bit Python 3.11 or newer with a C compiler and Python headers.

.. code:: bash

    $ python3.14 -m venv venv
    $ source venv/bin/activate
    $ python -m pip install -e '.[test]'
    $ python -m pytest

Repeat the install after changing Cython sources.

Downloader
~~~~~~~~~~

The downloader was written before Python had good cooperative concurrency support, and so is instead a `separate application <https://github.com/cuspaceflight/tawhiri-downloader>`_ in OCaml.

Web API
~~~~~~~

The web API may be run in a development web-server using the ``tawhiri-webapp``
script. If necessary, you can use the ``TAWHIRI_SETTINGS`` environment variable
to load configuration from a file:

.. code:: bash

    $ cat > devel-settings.txt <<EOL
    ELEVATION_DATASET = '/path/to/ruaumoko-dataset'
    WIND_DATASET_DIR = '/path/to/tawhiri-datasets'
    EOL
    $ TAWHIRI_SETTINGS="$PWD/devel-settings.txt" tawhiri-webapp runserver -rd

See the output of ``tawhiri-webapp --help`` and ``tawhiri-webapp runserver --help`` for
more information.

