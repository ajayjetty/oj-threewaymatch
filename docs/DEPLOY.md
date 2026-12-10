# Deploy on your own servers

1. Python 3.9 or later. `pip install .` (no dependencies) or `pip install ".[model]"` for the model reader.
2. Put your exports in a folder with the file names in docs/ARCHITECTURE.md; text documents in `invoices/` and `receipts/`.
3. Model off (no network at all): `python -m tri match FOLDER --reader off`. CSV invoices are fully checked; text documents are listed for a person.
4. Model on: put `ANTHROPIC_API_KEY=...` in a file readable only by you and set `TRI_KEY_FILE` to its path (the program reads it at startup, so the key is never on a command line or in the environment), then `python -m tri match FOLDER`. Only the text of each text document is sent, to the model API.
5. Your own model: replace `Model.call` in `tri/llm.py` with one that returns the same JSON. The quote check applies unchanged; run `python -m tri eval --set dev --reader model` to measure it before use.
6. Free tests: `python -m unittest discover tests`.
