# Doc Runbook

Find copy-and-paste defects in the Bash and PowerShell examples you put in a README or runbook. Doc Runbook points at the original Markdown line and reads examples as text. It never runs their commands.

## Try it

Requires Python 3.10+ with no third-party runtime packages. From this repository:

```sh
python doc_runbook.py examples/
```

The examples include deliberately broken input. The terminal reports findings like:

```text
examples/broken.md:6: PROMPT Remove the shell prompt from commands readers should copy.
examples/broken.md:7: SMART_DASH Check whether a typographic dash should be an ASCII option prefix.
```

Run it on your own docs or ask for structured JSON:

```sh
python doc_runbook.py README.md docs/ --format json
```

Install the command locally with `python -m pip install .`, then run `doc-runbook README.md`.

## What it checks

| Finding | What to look for |
| --- | --- |
| `PROMPT` | A Bash or PowerShell prompt included with a copyable command. |
| `SMART_QUOTE`, `SMART_DASH`, `INVISIBLE` | Paste artifacts from a rich-text editor. |
| `CONTINUATION_SPACE`, `CONTINUATION_END` | Whitespace after a continuation marker or a marker at the end of a fence. |
| `PLACEHOLDER` | An uppercase angle-bracket placeholder such as `<PROJECT>`. Use `--allow-placeholders` when your docs already explain them. |
| `UNCLOSED_FENCE` | An open command fence at the end of a file. |

Use `bash`, `sh`, `shell`, `zsh`, `powershell`, or `pwsh` as fence labels. Use `console` or `shell-session` for tutorials that intentionally show prompts and output. `--lint-transcripts` flags those fences for review as well. When scanning directories, the tool reads UTF-8 Markdown files and skips nested dot directories.

These are text heuristics. Curly quotation marks can be intentional, for example in a string passed to a command. The checker does not parse the shell grammar, here-documents, or fences nested in Markdown blockquotes. It accepts both backtick and tilde fences.

Exit status is **0** for no findings, **1** for findings, and **2** for an input error.

## Development

```sh
python -m unittest discover -s tests -v
```
