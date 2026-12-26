# bankgirot-mod11-check

Check one saved Swedish bank-account number whose last digit is a modulus-11 check digit.

![Checks](https://github.com/bde-labs/bankgirot-mod11-check/actions/workflows/checks.yml/badge.svg)
![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue)
![Dependencies](https://img.shields.io/badge/dependencies-zero-green)
![License](https://img.shields.io/badge/license-MIT-blue)

## Quickstart

```bash
uvx --from git+https://github.com/bde-labs/bankgirot-mod11-check bankgirot-mod11-check samples/clean.txt
```

```bash
pipx install git+https://github.com/bde-labs/bankgirot-mod11-check
bankgirot-mod11-check samples/clean.txt
```

```bash
python3 -B -m bankgirot_mod11_check samples/clean.txt
```

## Example

```bash
bankgirot-mod11-check samples/clean.txt
```

```text
bankgirot-mod11-check 241350
```

`samples/clean.txt` is the manual's first example, `241350`, plus a trailing LF. `samples/failing.txt` is the same body with the last digit changed to `1`.

## What it checks

The file holds one digit string. A single trailing LF is optional. Every other byte must be an ASCII digit. The last digit is the check digit. The digits before it are the body.

Weights start at 2 on the rightmost body digit and climb by one toward the left: a five-digit body is weighted 6, 5, 4, 3, 2. Each product is added whole. The remainder is the sum modulo 11.

- Remainder 0 means check digit 0.
- Remainder 2 through 10 means the check digit is 11 minus the remainder.
- Remainder 1 would need a check digit of 10. No one-digit ending passes.

A two-digit string is the shortest (one body digit). An 11-digit string is the longest (ten body digits, weights 11 down to 2). The manual's restart after more than ten weighted digits is not used, because a longer string is rejected.

## Scope and non-goals

This checks one saved digit string. It does not look up a bank, move money, or accept spaces or hyphens. It is not the modulus-10 method used for a Bankgiro number, and it does not repeat weights 2 through 7 the way a Norwegian KID modulus-11 number does. On a seven-digit body those two weight series disagree: `10000003` passes here and `10000009` does not.

## Contributing

Issues, extra sample fixtures, and pull requests are welcome. Please keep new fixtures synthetic and offline.
