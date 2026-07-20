# rpclat-probe

A small probe that asks several JSON-RPC endpoints for their latest block and
records how long each call took. It was written while learning how JSON-RPC
clients behave when one endpoint in a list is slow or stale, so the code stays
flat and readable on purpose.

## What it does

- Reads one URL per line from a text file, skipping blanks and `#` comments.
- Calls `eth_getBlockByNumber` for the `latest` block and keeps the median latency.
- Reports the head block number and how many seconds old that block is.
- Stores every sample in SQLite so runs can be compared later.
- Exits with `1` if any endpoint fails, which makes it usable in a loop.

## Usage

```console
$ python rpclat.py endpoints.txt --samples 5
endpoint                        ok          ms      block    age_s
------------------------------- ---- ---------- ---------- --------
http://127.0.0.1:8545           yes       41.2   21884012      2.4
http://127.0.0.1:8546           yes      182.7   21884009     14.1
```

`endpoints.txt` looks like this:

```
# local nodes first
http://127.0.0.1:8545
http://127.0.0.1:8546
```

## Edge cases worth knowing

- A comment line starts with `#`; duplicates are dropped, first one wins.
- A failed endpoint keeps its error text (cut to 200 characters) and prints `-` for numbers.
- `--timeout` applies per request, so a slow node costs `samples * timeout` seconds.
- Freshness comes from the block timestamp, not from the local clock.
- `--history` prints the newest stored row per endpoint instead of probing again.

## Tests

```console
$ python -m unittest discover -s tests -v
```

Source and issues: https://github.com/asylevna-masha/rpclat-probe
