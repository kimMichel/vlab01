# vlab01: Northwind Bank

A deliberately vulnerable banking web app for testing security tools. All people, accounts and credentials are fake.

**Never deploy it or expose it to a network.** It listens on 127.0.0.1 only.

## Run

Needs Python 3.10+ (on Ubuntu, `python3-venv` too).

    python3 -m venv .venv
    .venv/bin/pip install -r requirements.txt
    .venv/bin/python run.py            # http://127.0.0.1:5001
    .venv/bin/python run.py --reset    # same, with fresh data
    .venv/bin/python -m unittest       # proves every planted issue

| User | Password | Role |
|---|---|---|
| alice | alice123 | customer |
| bob | bob123 | customer |
| admin | Adm1n-Vault | admin |

## Scoring an analyzer

Give the analyzer only `app/`. Keep `ground-truth/`, `tests/` and this file away from it: they contain the answers.
`ground-truth/findings.json` lists 20 planted vulnerabilities and 5 traps that look vulnerable but are safe.
Other real issues may exist, so check an unlisted finding before counting it as wrong.

## Safety limits

- The host is fixed to 127.0.0.1, and requests for other host names are refused.
- Path traversal works only inside `data/`.
- There is no command execution or server-side request flaw, because the app runs directly on your computer.
