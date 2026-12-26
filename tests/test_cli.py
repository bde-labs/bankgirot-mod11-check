import hashlib
import os
import random
import subprocess
import sys
import unittest

from bankgirot_mod11_check import cli


class Capture:
    def __init__(self):
        self.text = ""

    def write(self, text):
        self.text += text


class CliTests(unittest.TestCase):
    def run_cli(self, data=b"241350", argv=None, reader=None):
        out, err = Capture(), Capture()
        old_out, old_err = sys.stdout, sys.stderr
        sys.stdout, sys.stderr = out, err
        try:
            code = cli.main(["file"] if argv is None else argv,
                            reader if reader is not None else lambda path: data)
        finally:
            sys.stdout, sys.stderr = old_out, old_err
        return code, out.text, err.text

    def assert_error(self, data, error):
        self.assertEqual(self.run_cli(data), (1, "", "error " + error + "\n"))

    def assert_ok(self, data):
        self.assertEqual(self.run_cli(data), (0, "bankgirot-mod11-check " + data.rstrip(b"\n").decode("ascii") + "\n", ""))

    def run_module_entry(self, path):
        with open(path, "rb") as source:
            code = compile(source.read(), path, "exec")
        out, err = Capture(), Capture()
        old_out, old_err, old_argv = sys.stdout, sys.stderr, sys.argv
        old_open, old_read, old_close = cli.os.open, cli.os.read, cli.os.close
        calls = []
        try:
            sys.stdout, sys.stderr, sys.argv = out, err, [path, "file"]
            cli.os.open = lambda path, flags: 123
            cli.os.read = lambda fd, size: calls.append((fd, size)) or b"00"
            cli.os.close = lambda fd: None
            with self.assertRaises(SystemExit) as exit_code:
                exec(code, {"__name__": "__main__", "__package__": "bankgirot_mod11_check"})
        finally:
            sys.stdout, sys.stderr, sys.argv = old_out, old_err, old_argv
            cli.os.open, cli.os.read, cli.os.close = old_open, old_read, old_close
        self.assertEqual(calls, [(123, 65)])
        return exit_code.exception.code, out.text, err.text

    def test_no_args_usage(self):
        self.assertEqual(self.run_cli(argv=[]), (2, "", cli.USAGE))

    def test_help_h(self):
        self.assertEqual(self.run_cli(argv=["-h"]), (0, cli.HELP, ""))

    def test_help_help(self):
        self.assertEqual(self.run_cli(argv=["--help"]), (0, cli.HELP, ""))

    def test_help_bytes_stable_at_columns_40_80_120(self):
        expected = b"bankgirot-mod11-check checks one saved Swedish bank-account modulus-11 digit string.\n\nusage: bankgirot-mod11-check <file>\n"
        try:
            for columns in (40, 80, 120):
                os.putenv("COLUMNS", str(columns))
                with self.subTest(columns=columns):
                    self.assertEqual(self.run_cli(argv=["--help"])[1].encode(), expected)
        finally:
            os.unsetenv("COLUMNS")
        self.assertEqual(hashlib.md5(expected).hexdigest(), "aea581908cd752c8f0bbb063917a6f54")

    def test_help_joined_whitespace(self):
        self.assertEqual(" ".join(self.run_cli(argv=["-h"])[1].split()), "bankgirot-mod11-check checks one saved Swedish bank-account modulus-11 digit string. usage: bankgirot-mod11-check <file>")

    def test_help_with_extra_arg_is_usage(self):
        self.assertEqual(self.run_cli(argv=["-h", "file"]), (2, "", cli.USAGE))

    def test_dash_filename_reaches_reader(self):
        paths = []
        self.assertEqual(self.run_cli(argv=["-"], reader=lambda path: paths.append(path) or b"00"), (0, "bankgirot-mod11-check 00\n", ""))
        self.assertEqual(paths, ["-"])

    def test_unknown_option_usage(self):
        self.assertEqual(self.run_cli(argv=["--unknown"]), (2, "", cli.USAGE))

    def test_option_with_newline_is_one_usage_line(self):
        self.assertEqual(self.run_cli(argv=["-x\nsecret"]), (2, "", cli.USAGE))

    def test_usage_does_not_contain_the_argument(self):
        self.assertNotIn("private", self.run_cli(argv=["-private"])[2])

    def test_two_paths_usage(self):
        self.assertEqual(self.run_cli(argv=["one", "two"]), (2, "", cli.USAGE))

    def test_usage_does_not_call_read_file(self):
        def fail(path):
            self.fail("reader called")
        for args in ([], ["-x"], ["a", "b"]):
            self.assertEqual(self.run_cli(argv=args, reader=fail)[0], 2)

    def test_missing_file_unreadable(self):
        def missing(path):
            raise FileNotFoundError(path)
        self.assertEqual(self.run_cli(reader=missing), (1, "", "error unreadable\n"))

    def test_directory_unreadable(self):
        def directory(path):
            raise IsADirectoryError(path)
        self.assertEqual(self.run_cli(reader=directory)[2], "error unreadable\n")

    def test_oserror_unreadable(self):
        def broken(path):
            raise OSError()
        self.assertEqual(self.run_cli(reader=broken), (1, "", "error unreadable\n"))

    def test_permission_error_unreadable(self):
        def denied(path):
            raise PermissionError()
        self.assertEqual(self.run_cli(reader=denied)[2], "error unreadable\n")

    def test_recursion_error_unreadable(self):
        def recursive(path):
            raise RecursionError()
        self.assertEqual(self.run_cli(reader=recursive), (1, "", "error unreadable\n"))

    def test_read_is_one_call_of_65(self):
        calls = []
        old_open, old_read, old_close = cli.os.open, cli.os.read, cli.os.close
        try:
            cli.os.open = lambda path, flags: 123
            cli.os.read = lambda fd, size: calls.append((fd, size)) or b"00"
            cli.os.close = lambda fd: calls.append(("close", fd))
            self.assertEqual(cli.read_file("file"), b"00")
        finally:
            cli.os.open, cli.os.read, cli.os.close = old_open, old_read, old_close
        self.assertEqual(calls, [(123, 65), ("close", 123)])
        paths = []
        self.run_cli(reader=lambda path: paths.append(path) or b"00")
        self.assertEqual(paths, ["file"])

    def test_65_bytes_too_large(self): self.assert_error(b"0" * 65, "too-large")
    def test_65_bytes_with_letter_still_too_large(self): self.assert_error(b"x" + b"0" * 64, "too-large")
    def test_64_digits_bad_length(self): self.assert_error(b"0" * 64, "bad-length")
    def test_empty_bad_length(self): self.assert_error(b"", "bad-length")
    def test_lone_lf_bad_length(self): self.assert_error(b"\n", "bad-length")
    def test_one_digit_bad_length(self): self.assert_error(b"1", "bad-length")
    def test_one_digit_plus_lf_bad_length(self): self.assert_error(b"1\n", "bad-length")
    def test_twelve_digits_bad_length(self): self.assert_error(b"0" * 12, "bad-length")
    def test_trailing_lf_stripped_on_241350(self): self.assert_ok(b"241350\n")
    def test_second_lf_bad_char(self): self.assert_error(b"241350\n\n", "bad-char")
    def test_crlf_bad_char(self): self.assert_error(b"241350\r\n", "bad-char")
    def test_bare_cr_bad_char(self): self.assert_error(b"241350\r", "bad-char")
    def test_letter_bad_char(self): self.assert_error(b"24135a", "bad-char")
    def test_hyphen_bad_char(self): self.assert_error(b"24-1350", "bad-char")
    def test_space_bad_char(self): self.assert_error(b"24 1350", "bad-char")
    def test_fullwidth_digit_bad_char(self): self.assert_error("１".encode(), "bad-char")
    def test_nul_bad_char(self): self.assert_error(b"00\x00", "bad-char")
    def test_bom_bad_char(self): self.assert_error(b"\xef\xbb\xbf00", "bad-char")
    def test_letter_beats_short_length(self): self.assert_error(b"x", "bad-char")
    def test_letter_beats_long_length(self): self.assert_error(b"0" * 63 + b"x", "bad-char")
    def test_example_241350(self): self.assert_ok(b"241350")
    def test_example_324558(self): self.assert_ok(b"324558")
    def test_241351_bad_check(self): self.assert_error(b"241351", "bad-check")
    def test_20000_every_ending_bad_check(self):
        for digit in b"0123456789": self.assert_error(b"20000" + bytes([digit]), "bad-check")
    def test_10000003_passes(self): self.assert_ok(b"10000003")
    def test_10000009_bad_check(self): self.assert_error(b"10000009", "bad-check")
    def test_two_digit_00(self): self.assert_ok(b"00")
    def test_two_digit_19(self): self.assert_ok(b"19")
    def test_two_digit_51(self): self.assert_ok(b"51")
    def test_body_6_every_ending_bad_check(self):
        for digit in b"0123456789": self.assert_error(b"6" + bytes([digit]), "bad-check")
    def test_eleven_digits_weight_11(self): self.assert_ok(b"10000000000")
    def test_eleven_digit_wrong_weight_fails(self): self.assert_error(b"10000000001", "bad-check")
    def test_whole_products_sum_55(self):
        products = [2 * 6, 4 * 5, 1 * 4, 3 * 3, 5 * 2]
        self.assertEqual(sum(products), 55)
        self.assertEqual(sum(int(d) for product in products for d in str(product)), 19)
        self.assert_ok(b"241350")
    def test_sum_11_remainder_0_digit_0(self):
        self.assertEqual(1 * 11 % 11, 0)
        self.assert_ok(b"10000000000")
    def test_success_stdout_only(self): self.assertEqual(self.run_cli(b"00"), (0, "bankgirot-mod11-check 00\n", ""))
    def test_error_stderr_only(self): self.assertEqual(self.run_cli(b"01"), (1, "", "error bad-check\n"))
    def test_program_name_under_package_module(self):
        self.assertEqual(self.run_module_entry("bankgirot_mod11_check/__main__.py"),
                         (0, "bankgirot-mod11-check 00\n", ""))
    def test_program_name_under_cli_module(self):
        self.assertEqual(self.run_module_entry("bankgirot_mod11_check/cli.py"),
                         (0, "bankgirot-mod11-check 00\n", ""))
    def test_clean_sample_subprocess(self):
        result = subprocess.run(["python3", "-B", "-m", "bankgirot_mod11_check", "samples/clean.txt"], capture_output=True)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, b"bankgirot-mod11-check 241350\n", b""))
    def test_failing_sample_subprocess(self):
        result = subprocess.run(["python3", "-B", "-m", "bankgirot_mod11_check.cli", "samples/failing.txt"], capture_output=True)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (1, b"", b"error bad-check\n"))
    def test_no_bytecode_or_symlink_in_package_tree(self):
        for root in ("bankgirot_mod11_check", "tests", "samples"):
            for directory, dirs, files in os.walk(root, followlinks=False):
                for name in dirs + files:
                    path = os.path.join(directory, name)
                    self.assertFalse(os.path.islink(path), path)
                    self.assertNotEqual(name, "__pycache__")
                    self.assertFalse(name.endswith((".pyc", ".pyo")), path)
    def test_seeded_fuzz_400(self):
        rng = random.Random(11)
        for _ in range(400):
            length = rng.randrange(66)
            alphabet = b"0123456789\nax\x00" if rng.randrange(2) else b"0123456789"
            data = bytes(rng.choice(alphabet) for _ in range(length))
            if len(data) >= 65:
                expected = (1, "", "error too-large\n")
            else:
                digits = data[:-1] if data.endswith(b"\n") else data
                if any(c < 48 or c > 57 for c in digits):
                    expected = (1, "", "error bad-char\n")
                elif not 2 <= len(digits) <= 11:
                    expected = (1, "", "error bad-length\n")
                else:
                    total = sum(int(chr(c)) * (len(digits) - i) for i, c in enumerate(digits[:-1]))
                    remainder = total % 11
                    if remainder != 1 and int(chr(digits[-1])) == (0 if remainder == 0 else 11 - remainder):
                        expected = (0, "bankgirot-mod11-check " + digits.decode("ascii") + "\n", "")
                    else:
                        expected = (1, "", "error bad-check\n")
            self.assertEqual(self.run_cli(data), expected, data)


if __name__ == "__main__":
    unittest.main()
