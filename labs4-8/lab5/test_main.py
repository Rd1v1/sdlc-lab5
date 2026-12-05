import tempfile
import unittest
from pathlib import Path

from main import LOOKUP_PATH, create_app


class LookupTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.client = create_app(Path(scratch.name) / "objects.sqlite3").test_client()

    def test_existing_object(self):
        response = self.client.get(LOOKUP_PATH, query_string={"id": "1", "Submit": "Submit"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json, {"id": 1, "name": "Архив"})

    def test_absent_object(self):
        self.assertEqual(self.client.get(LOOKUP_PATH, query_string={"id": "99"}).status_code, 404)

    def test_invalid_ids(self):
        for arguments in ({}, {"id": "abc"}, {"id": "9999999999"}, [("id", "1"), ("id", "2")]):
            with self.subTest(arguments=arguments):
                self.assertEqual(self.client.get(LOOKUP_PATH, query_string=arguments).status_code, 400)
