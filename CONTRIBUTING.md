# Contributing

## Checks

CI runs these commands, among others. Run them before you open a pull request:

```bash
go test -race -count=1 ./... -timeout 600s
go vet ./...
```

## Changes

- Keep a pull request to one change, and add a test for new behavior.
- Report only results you ran. Say which command produced a number, and mark anything that was not run.
- Do not commit secrets, customer data or real personal data.

## Diagrams

Edit the specs in `docs/diagrams/draw.py` and run `python docs/diagrams/draw.py`. Do not edit the generated `sketch-*.svg` files by hand.
