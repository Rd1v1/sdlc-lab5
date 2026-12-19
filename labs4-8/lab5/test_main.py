import tempfile
import unittest
from pathlib import Path

from main import EXAMPLE_PATH, LOOKUP_PATH, create_app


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
        for arguments in ({}, *({"id": x} for x in ("", "abc", "9999999999", "0", "-1", "01", "１"))):
            with self.subTest(arguments=arguments):
                self.assertEqual(self.client.get(LOOKUP_PATH, query_string=arguments).status_code, 400)

    def test_repeated_fields(self):
        for args in ("id=1&id=2", "id=1&Submit=Submit&Submit=Submit"):
            self.assertEqual(self.client.get(LOOKUP_PATH + "?" + args).status_code, 400)

    def test_handout_alias(self):
        fields = {"username": "2", "password": "", "user_token": "", "Login": "Login"}
        response = self.client.get(EXAMPLE_PATH, query_string=fields)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json, {"id": 2, "name": "Отчёт"})
        self.assertEqual(response.headers["Cache-Control"], "no-store")
        for key in ("password", "user_token", "Login", "username", "id"):
            with self.subTest(key=key):
                args = {**fields, key: "invalid"}
                self.assertEqual(self.client.get(EXAMPLE_PATH, query_string=args).status_code, 400)

    def test_get_only_and_submit(self):
        self.assertEqual(self.client.post(LOOKUP_PATH).status_code, 405)
        self.assertEqual(self.client.get(EXAMPLE_PATH + "?id=1").status_code, 200)
        self.assertEqual(self.client.get(LOOKUP_PATH + "?id=1&Submit=no").status_code, 400)
        self.assertEqual(self.client.get(LOOKUP_PATH + "?id=1&extra=1").status_code, 400)
