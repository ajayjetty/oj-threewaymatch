# Governance

- **Who sees what:** the tool reads only the folder it is given. Each business unit runs it on its own folder; nothing is shared across folders.
- **Audit trail:** each run folder keeps the readings returned by the model, every quote check, every mismatch with its source file and line, and the cost. Runs are never overwritten.
- **Retention:** raw files are never changed or deleted by the tool. Deleting run folders is the owner's decision.
- **Decisions:** the tool decides nothing. It pays, approves, posts and sends nothing. A person approves a clear invoice and reviews the rest.
- **Data leaving:** with the model on, the text of each text document goes to the model API. With the model off, nothing leaves the machine.
