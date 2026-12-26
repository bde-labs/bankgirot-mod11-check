import os
import sys

USAGE = "usage: bankgirot-mod11-check <file>\n"
HELP = ("bankgirot-mod11-check checks one saved Swedish bank-account modulus-11 digit string.\n\n"
        + USAGE)


def read_file(path):
    fd = os.open(path, os.O_RDONLY)
    try:
        return os.read(fd, 65)
    finally:
        os.close(fd)


def main(argv=None, read_file=read_file):
    if argv is None:
        argv = sys.argv[1:]
    if len(argv) == 1 and argv[0] in ("-h", "--help"):
        sys.stdout.write(HELP)
        return 0
    if len(argv) != 1 or (argv[0].startswith("-") and argv[0] != "-"):
        sys.stderr.write(USAGE)
        return 2
    try:
        data = read_file(argv[0])
    except (OSError, RecursionError):
        sys.stderr.write("error unreadable\n")
        return 1
    if len(data) >= 65:
        error = "too-large"
    else:
        if data.endswith(b"\n"):
            data = data[:-1]
        if any(byte < 48 or byte > 57 for byte in data):
            error = "bad-char"
        elif not 2 <= len(data) <= 11:
            error = "bad-length"
        else:
            remainder = sum((byte - 48) * weight for weight, byte in enumerate(reversed(data[:-1]), 2)) % 11
            if remainder != 1 and data[-1] - 48 == (11 - remainder) % 11:
                sys.stdout.write("bankgirot-mod11-check " + data.decode("ascii") + "\n")
                return 0
            error = "bad-check"
    sys.stderr.write("error " + error + "\n")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
