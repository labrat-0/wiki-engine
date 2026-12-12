---
description: Ingest a document from raw/ into the wiki. Argument: the file, e.g. raw/HR/Leave.docx
mode: agent
---
Run: python3 wiki.py ingest "${input:args}" (no argument: python3 wiki.py ingest). Report what it printed.
Do not write or edit wiki pages yourself. If a file was refused, tell me the reason it gave.
