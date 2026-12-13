# goal-spec-lint

Blocks a coding-agent goal spec until every silent decision is answered, an outside reviewer has read it, and its rules pass.

A goal spec is the file you hand a coding agent to run on its own. The agent fills every gap you leave with a guess. `check_spec.py` reads the spec and a per-project rules file and fails the spec while anything is still open: a missing section, an empty silence map, a silence-map item still marked `OWNER QUESTION`, an em dash, a header without its owner line. Once a spec is sent, its hash is recorded, and an edited copy fails, so a correction goes in a new file.

## Install

Python 3.8 or newer; no dependencies.

```
curl -fsSLO https://raw.githubusercontent.com/jmdarre-v/goal-spec-lint/main/check_spec.py
chmod +x check_spec.py
```

Or clone the repo and run `python3 check_spec.py` from it.

## Usage

```
python3 check_spec.py specs/goal-3.md
python3 check_spec.py --sent specs/goal-3.md
python3 check_spec.py --sent-all specs
```

- `check_spec.py <spec.md>` checks one spec against `spec-rules.json` in the same folder. It prints `FAIL` lines (each one blocks), `NOTE` lines (read them, they do not block) and `RESULT`. On a pass it prints the goal line to paste into the agent, with the spec's SHA-256. Exit code 0 on pass, 1 on fail.
- `--sent <spec.md>` records the spec's hash in `sent-specs.txt` next to it. Run it when you hand the spec over.
- `--sent-all <dir>` records every `.md` file in the folder.

After a spec is recorded, any change to it fails the check and `--sent` refuses it: write a new file instead.

## Checks

| Check | Result |
| --- | --- |
| Em dash (U+2014) anywhere | FAIL |
| A `required_sections` heading missing | FAIL |
| A `header_must_contain` string missing from the first 1500 characters | FAIL |
| `## Silence map` required but has no list items | FAIL |
| A silence-map item containing `OWNER QUESTION` | FAIL |
| A test width outside `allowed_test_widths` with no `width_reason_words` word in `## Tests` | FAIL |
| Spec already recorded in `sent-specs.txt` with another hash | FAIL |
| `## Decisions not from the owner` lists anything other than `None` | NOTE |
| A `warn_words` word appears | NOTE |

## Rules file

`spec-rules.json` sits in the same folder as the specs. Every key is optional.

```json
{
  "project": "example",
  "specs_folder": "specs",
  "required_sections": ["## Purpose", "## Do", "## Silence map", "## Decisions not from the owner", "## Tests"],
  "header_must_contain": ["Owner:", "SHA-256"],
  "allowed_test_widths": ["375", "1440"],
  "width_reason_words": ["because"],
  "warn_words": { "later": "deferral", "TODO": "unfinished item" },
  "goal_line": "/goal Implement {path} exactly (sha256 {sha}). Read it in full before acting."
}
```

- `project`: name printed in the report.
- `specs_folder`: path used for `{path}` in the goal line (defaults to the spec's folder).
- `required_sections`: headings that must start a line.
- `header_must_contain`: strings that must appear in the first 1500 characters.
- `allowed_test_widths`: screen widths, as strings, that `## Tests` may name without a reason. Empty turns the check off.
- `width_reason_words`: words that count as a reason for an extra width.
- `warn_words`: word to note, mapped to why it is noted.
- `goal_line`: template printed on a pass; `{path}` and `{sha}` are filled in.

Other keys are ignored, so the file can also hold the project's hard rules for the people writing specs.

## Example run

`examples/` holds a rules file, a spec that passes and one that fails:

```
$ python3 check_spec.py examples/failing-spec.md
project example
spec  failing-spec.md
sha   1cd5e8bb43cb9377e89ccfac51c898a7dc6c2ff919d569ab67a829df5ef6be9c
FAIL  missing section: ## Constraints
FAIL  missing section: ## Out of scope
FAIL  header lacks: SHA-256
FAIL  test widths beyond ['1440', '375'] without a reason: ['1280']
FAIL  1 silence-map item(s) still OWNER QUESTION
NOTE  decisions not from the owner listed: ask the owner before sending
RESULT  FAIL (5)
```

## Tests

```
python3 -m pip install pytest
python3 -m pytest -q
```

## License

MIT
