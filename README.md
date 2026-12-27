# Smali Patcher Web

A small local web tool for previewing a single `key=value` configuration change. It is built with Python's standard library and plain HTML, CSS, and JavaScript.

## Run locally

```bash
python3 app.py
```

Open <http://127.0.0.1:8000> in your browser. No third-party Python packages are required.

## Behavior

Paste configuration text, enter an exact key and its new one-line value, then generate a preview. The tool requires exactly one matching key and preserves the other lines and their line endings. It does not read or write device files, modify Smali, build packages, or install anything; apply changes manually and only to systems you are authorized to modify.

Run the focused tests with:

```bash
python3 -m unittest discover -s tests
```
