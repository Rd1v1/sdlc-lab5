import unittest
from lab5.scan_sqlmap import verify_verdict


class ScannerVerdictTests(unittest.TestCase):
    positive = 'Parameter: id (GET)\n Type: boolean-based blind\n'
    negative = 'all tested parameters do not appear to be injectable'

    def test_original_requires_confirmed_finding(self):
        self.assertTrue(verify_verdict(0, self.positive, False)['detected'])
        for text in ('', self.negative, "id appears to be injectable"):
            with self.subTest(text=text), self.assertRaises(RuntimeError):
                verify_verdict(0, text, False)

    def test_fixed_requires_explicit_negative(self):
        self.assertFalse(verify_verdict(0, self.negative, True)['detected'])
        for text in ('', self.positive, self.positive + self.negative):
            with self.subTest(text=text), self.assertRaises(RuntimeError):
                verify_verdict(0, text, True)

    def test_scanner_error_is_never_validation_success(self):
        for code in (1, 2, -1):
            for fixed in (False, True):
                with self.subTest(code=code, fixed=fixed), self.assertRaises(RuntimeError):
                    verify_verdict(code, self.positive + self.negative, fixed)
