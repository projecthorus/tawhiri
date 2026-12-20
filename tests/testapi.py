from __future__ import print_function

import json

from unittest import TestCase
from unittest.mock import patch, MagicMock
from urllib.parse import urlencode

from tawhiri.api import app

# Root path for v1 API
API_ROOT = '/api/v1/'

class BasicApiTest(TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_root_get(self):
        """Check that simply GET-ing the API root with no parameters results in
        a 400 response and a descriptive JSON body.

        """
        # Make request
        response = self.client.get(API_ROOT)

        # Check request is right type with a JSON body
        self.assertEqual(response.status_code, 400)
        json_body = response.json
        self.assertIsNotNone(json_body)

        # Response should have an error description.
        self.assertIn('error', json_body)

    @patch('tawhiri.models.standard_profile')
    @patch('tawhiri.solver.solve')
    @patch('tawhiri.api.WindDataset')
    @patch('tawhiri.api.ruaumoko_ds')
    def test_simple_run(self, ruaumoko_ds_mock, wind_ds_mock, solve_mock, profile_mock):
        """Make a simple request for a landing prediction."""

        # The minimum number of parameters for a prediction is lat, long and
        # time for launch and ascent/descent rate and burst altitude for the
        # profile.
        qs = dict(
            launch_latitude=52.1, launch_longitude=0.3,
            launch_datetime='2014-08-19T23:00:00Z',
            ascent_rate=5, descent_rate=10, burst_altitude=30000,
        )

        # We need to mock various tawhiri components:

        # Mock ruaumoko's elevation API to always return 5m.
        ruaumoko_ds_mock().get = MagicMock(return_value=5)

        # Mock latest dataset's strftime
        wind_ds_mock.open_latest().ds_time.strftime = MagicMock(return_value='strftime_mock')

        # Predictions always return the same value
        mock_prediction = [
            [ [ 1, 52, 0, 0 ], [ 2, 53, 0, 100 ] ], # ascent
            [ [ 3, 54, 1, 0 ] ], # descent
        ]
        solve_mock.configure_mock(return_value=mock_prediction)

        # Make request
        response = self.client.get(API_ROOT + '?' + urlencode(qs))

        # Check that ruaumoko was asked about launch altitude.
        ruaumoko_ds_mock().get.assert_called_with(
            qs['launch_latitude'], qs['launch_longitude']
        )

        # Response should always be JSON
        self.assertIsNotNone(response.json)
        body = response.json
        print('Response body:', json.dumps(body, indent=2))

        # Check response succeeded
        self.assertEqual(response.status_code, 200)

        # Check strftime mock
        self.assertEqual(body['request']['dataset'], 'strftime_mock')

        # Check legs
        for leg in body['prediction']:
            if leg['stage'] == 'ascent':
                expected = mock_prediction[0]
            elif leg['stage'] == 'descent':
                expected = mock_prediction[1]
            else:
                self.fail('Unexpected prediction stage: {0}'.format(leg['stage']))
            self.assertEqual(len(expected), len(leg['trajectory']))

            # TODO: Compare results for equality


def test_elevation_cache(tmp_path, monkeypatch):
    from tawhiri import api

    with patch.object(api, "ElevationDataset") as reader:
        reader.return_value.get.return_value = 59
        for name in ["first", "first", "second"]:
            monkeypatch.setitem(app.config, "ELEVATION_DATASET", tmp_path / name)
            response = app.test_client().get("/api/ruaumoko/?latitude=-34.93&longitude=138.6")
            assert response.json["altitude"] == 59
        assert reader.call_count == 2
    api._open_elevation.cache_clear()


def test_formats_and_utc_dataset(tmp_path, monkeypatch):
    from xml.etree import ElementTree
    from datetime import datetime
    from tawhiri.dataset import Dataset

    Dataset(datetime(2026, 1, 1), tmp_path, new=True).close()
    monkeypatch.setitem(app.config, "WIND_DATASET_DIR", tmp_path)
    client = app.test_client()
    params = dict(launch_latitude=52, launch_longitude=359, launch_altitude=0,
                  launch_datetime="2026-01-01T01:00:00Z", dataset="2026-01-01T10:30:00+10:30",
                  ascent_rate=5, descent_rate=5, burst_altitude=1000)
    with patch("tawhiri.api.ruaumoko_ds") as terrain:
        terrain.return_value.get.return_value = 0
        for fmt in ["json", "csv", "kml"]:
            response = client.get(API_ROOT, query_string=dict(params, format=fmt))
            assert response.status_code == 200, response.data
            if fmt == "json":
                assert response.json["request"]["dataset"] == "2026-01-01T00:00:00Z"
                continue
            assert response.headers["Content-Disposition"].endswith("." + fmt)
            if fmt == "csv":
                assert b"52.0000,-1.0000" in response.data
            else:
                assert ElementTree.fromstring(response.data).tag.endswith("kml")
