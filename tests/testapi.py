from __future__ import print_function

import csv
import json
import time
from io import StringIO
from xml.etree import ElementTree

import strict_rfc3339

from flask_testing import TestCase
from mock import patch, MagicMock
from urllib.parse import urlencode

from tawhiri.api import app

# Root path for v1 API
API_ROOT = '/api/v1/'

class BasicApiTest(TestCase):
    def create_app(self):
        app.debug = True
        return app

    def test_root_get(self):
        """Check that simply GET-ing the API root with no parameters results in
        a 400 response and a descriptive JSON body.

        """
        # Make request
        response = self.client.get(API_ROOT)

        # Check request is right type with a JSON body
        self.assert400(response)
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
        self.assert200(response)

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


def _rfc3339(offset):
    return strict_rfc3339.timestamp_to_rfc3339_utcoffset(
        int(time.time()) + offset)


@patch('tawhiri.models.standard_profile')
@patch('tawhiri.solver.solve')
@patch('tawhiri.api.WindDataset')
@patch('tawhiri.api.ruaumoko_ds')
class BatchApiTest(TestCase):
    def create_app(self):
        app.debug = True
        return app

    def get(self, mocks, offset=3600, **extra):
        ruaumoko_ds, wind_ds, solve = mocks
        ruaumoko_ds().get = MagicMock(return_value=5)
        wind_ds.open_latest().ds_time.strftime = MagicMock(return_value='ds')
        if solve.side_effect is None:
            solve.return_value = [
                [(0, 52, 359, 0), (60, 52, 1, 600), (90, 52, 1, 900)],
                [(90, 52, 1, 900), (100, 52, 1, 0)],
            ]
        qs = dict(launch_latitude=52.1, launch_longitude=0.3,
                  launch_datetime=_rfc3339(offset), ascent_rate=5,
                  descent_rate=10, burst_altitude=30000)
        qs.update(extra)
        return self.client.get(API_ROOT + '?' + urlencode(qs))

    def test_single_unless_opted_in(self, ruaumoko, wind, solve, profile):
        for extra in ({}, {'pred_type': '1_hour'},
                      {'launch_window_size': 7200},
                      {'pred_type': 'single', 'launch_window_size': 7200,
                       'trajectory_interval': 'x'}):
            body = self.get((ruaumoko, wind, solve), **extra).json
            self.assertIn('prediction', body)
            self.assertNotIn('predictions', body)
            self.assertNotIn('pred_type', body['request'])

    def test_launch_times(self, ruaumoko, wind, solve, profile):
        response = self.get((ruaumoko, wind, solve), pred_type='1_hour',
                            launch_window_size=7200)
        self.assert200(response)
        self.assertEqual(3, len(response.json['predictions']))
        starts = [call[0][0] for call in solve.call_args_list]
        self.assertEqual([3600, 3600], [b - a for a, b in
                                        zip(starts, starts[1:])])

    def test_default_window(self, ruaumoko, wind, solve, profile):
        for offset in (10, 30 * 86400):
            body = self.get((ruaumoko, wind, solve), offset,
                            pred_type='daily', trajectory_interval=60).json
            self.assertEqual(8, len(body['predictions']))
            self.assertEqual(604800, body['request']['launch_window_size'])

    def test_trajectory_interval(self, ruaumoko, wind, solve, profile):
        body = self.get((ruaumoko, wind, solve), pred_type='daily',
                        launch_window_size=0, trajectory_interval=45).json
        self.assertEqual(45, solve.call_args[1]['dt'])
        body = self.get((ruaumoko, wind, solve), pred_type='daily',
                        launch_window_size=0, trajectory_interval=75).json
        self.assertEqual(60, solve.call_args[1]['dt'])
        ascent = body['predictions'][0]['prediction'][0]['trajectory']
        self.assertEqual([0, 750, 900], [p['altitude'] for p in ascent])
        self.assertEqual(1, ascent[1]['longitude'])

    def test_failed_launch(self, ruaumoko, wind, solve, profile):
        leg = [(0, 52, 0, 0), (60, 52, 0, 100)]
        solve.side_effect = [[leg, leg], ValueError('out of range')]
        response = self.get((ruaumoko, wind, solve), pred_type='1_hour',
                            launch_window_size=3600)
        self.assert200(response)
        first, second = response.json['predictions']
        self.assertIn('prediction', first)
        self.assertEqual('PredictionException', second['error']['type'])

    def get_batch_file(self, mocks, format):
        leg = [(0, 52, 359, 0), (60, 52, 359, 100)]
        ruaumoko_ds, wind_ds, solve = mocks
        solve.side_effect = [[leg, leg], ValueError('<out, of "range">')]
        ruaumoko_ds().get = MagicMock(return_value=5)
        wind_ds.open_latest().ds_time.strftime = MagicMock(
            return_value='2026-12-13T06:00:00Z')
        qs = dict(launch_latitude=52.1, launch_longitude=0.3,
                  launch_datetime=_rfc3339(3600), ascent_rate=5,
                  descent_rate=10, burst_altitude=30000, pred_type='1_hour',
                  launch_window_size=3600, format=format)
        response = self.client.get(API_ROOT + '?' + urlencode(qs))
        self.assert200(response)
        self.assertIn('_batch.' + format,
                      response.headers['Content-Disposition'])
        return response.get_data(as_text=True)

    def test_csv(self, ruaumoko, wind, solve, profile):
        data = self.get_batch_file((ruaumoko, wind, solve), 'csv')
        rows = list(csv.DictReader(StringIO(data)))
        self.assertEqual(5, len(rows))
        self.assertEqual(['-1.00000'] * 4, [r['longitude'] for r in rows[:4]])
        self.assertEqual(1, len({r['launch_datetime'] for r in rows[:4]}))
        self.assertEqual('', rows[4]['datetime'])
        self.assertIn('<out, of "range">', rows[4]['error'])

    def test_kml(self, ruaumoko, wind, solve, profile):
        data = self.get_batch_file((ruaumoko, wind, solve), 'kml')
        ns = '{http://www.opengis.net/kml/2.2}'
        root = ElementTree.fromstring(data.encode())
        flown, failed = root.iter(ns + 'Folder')
        self.assertEqual(
            ['Flight path', 'Balloon Launch', 'Balloon Burst',
             'Balloon Landing'],
            [p.findtext(ns + 'name') for p in flown.iter(ns + 'Placemark')])
        self.assertIn('-1.00000,52.00000,100.0',
                      flown.findtext('.//' + ns + 'coordinates'))
        self.assertEqual([], list(failed.iter(ns + 'Placemark')))
        self.assertIn('<out, of "range">',
                      failed.findtext(ns + 'description'))

    def test_invalid(self, ruaumoko, wind, solve, profile):
        ok = dict(pred_type='1_hour', launch_window_size=3600)
        for extra in (dict(launch_window_size=-1),
                      dict(launch_window_size='1.5'),
                      dict(trajectory_interval=29),
                      dict(trajectory_interval=3601),
                      dict(pred_type='2_hour'),
                      dict(format='xml'),
                      dict(profile='reverse_profile')):
            response = self.get((ruaumoko, wind, solve), **dict(ok, **extra))
            self.assert400(response, extra)
        self.assert400(self.get((ruaumoko, wind, solve), pred_type='1_hour',
                                launch_window_size=20 * 86400))
