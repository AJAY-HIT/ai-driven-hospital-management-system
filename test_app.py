import tempfile
import unittest
from fastapi.testclient import TestClient
from app import create_app


class Schedule(unittest.TestCase):
    def setUp(self):
        tmp = self.enterContext(tempfile.TemporaryDirectory())
        self.c = self.enterContext(TestClient(create_app(tmp + '/test.sqlite')))
        self.data = dict(day='2027-01-04', patient='Demo-01', team='General', slot='09:00')

    def test_conflicts_and_cancel(self):
        def book(**overrides):
            return self.c.post('/api/visits', json=self.data | overrides)
        r = book()
        self.assertEqual(r.status_code, 201)
        self.assertEqual(book(patient='Demo-02').status_code, 409)
        self.assertEqual(book(team='Dental').status_code, 409)
        self.assertEqual(book(patient='Real Name').status_code, 422)
        path = '/api/visits/' + str(r.json()['id'])
        self.assertEqual(self.c.delete(path).status_code, 200)
        self.assertEqual(self.c.delete(path).status_code, 404)
        self.assertEqual(book().status_code, 201)

    def test_week(self):
        self.assertEqual(self.c.get('/').status_code, 200)
        r = self.c.get('/api/schedule?day=2027-01-04&team=Vision').json()
        self.assertEqual(len(r['forecast']), 7)
        self.assertGreaterEqual(r['mae'], 0)
        self.assertEqual(r['visits'], [])
