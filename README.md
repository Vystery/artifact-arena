# Artifact Arena

Artifact Arena turns a rough idea into several alternatives, runs a transparent
pairwise tournament, and promotes the strongest candidate. It is designed to
run with local, OpenAI-compatible models such as [LM Studio](https://lmstudio.ai/),
so your prompts and artifacts can stay on your machine.

It is useful for requirements, PRDs, policies, copy, lyrics, or any artifact
that can be described with a YAML profile.

## How it works

1. Generate candidate rewrites using profile-specific strategies.
2. Compare candidates pairwise with several evaluator personas.
3. Update Elo ratings after each comparison.
4. Return the top candidate, rankings, match decisions, and audit trail.

The arena improves clarity and fitness for the supplied context; it does not
replace human review. Always validate factual, legal, safety-critical, and
product decisions before using an output.

## Install

Requires Python 3.10 or newer.

```bash
pip install artifact-arena
artifact-arena --help
```

For development, use [uv](https://docs.astral.sh/uv/):

```bash
git clone <your-fork-url>
cd artifact-arena
uv sync --group dev
uv run artifact-arena --help
```

## Quick start

The offline heuristic provider needs no model and is useful for trying the
workflow or testing integrations:

```bash
artifact-arena optimize \
  --input "The game should check who wins." \
  --context "Browser tic-tac-toe for two local players with a 3x3 board, turns, win/draw detection, and reset." \
  --variations 8 --min-matches 12 --json
```

JSON output includes the ranked candidates, every tournament match, and a
human-readable audit trail.

## Use a local model

Start an OpenAI-compatible server in LM Studio, load a model, then run:

```bash
artifact-arena optimize \
  --provider lm-studio \
  --base-url http://localhost:1234/v1 \
  --model your-loaded-model-id \
  --input "People need an easy way to recover their account." \
  --context "Consumer web application. Recovery must be secure and understandable." \
  --variations 6 --min-matches 12 --seed 7
```

`openai-compatible` uses the same API contract for other local servers. An API
key can be passed with `--api-key`; otherwise `OPENAI_API_KEY` is used (LM Studio
defaults to a harmless local placeholder). Failed provider requests are retried
twice by default; tune this with `--retries` and `--timeout`.

## Commands

```text
artifact-arena optimize      Optimize one idea or artifact (recommended)
artifact-arena requirement  Backward-compatible PRD-requirement alias
artifact-arena prd          Rewrite Markdown bullet requirements
artifact-arena classify     Suggest built-in artifact profiles for a goal
artifact-arena profiles     List, inspect, or generate YAML profiles
```

PRD mode reads `--file` or standard input and writes a transformed document with
`--output`. It currently recognizes Markdown `- bullet` requirements.

## Artifact profiles

Profiles define the artifact’s purpose, audiences, generation strategies, and
judge personas. Inspect the built-in PRD profile:

```bash
artifact-arena profiles inspect prd
```

Create a starter profile or supply your own:

```bash
artifact-arena profiles generate --id policy --description "Internal policy statements" --output policy.yaml
artifact-arena optimize --artifact-file policy.yaml --input "..." --context "..."
```

Custom profiles are validated before use. Keep profiles in version control when
their criteria are part of a repeatable workflow.

## Reproducibility and privacy

`--seed` controls only deterministic match scheduling. Local-model generation
can still vary with model settings and server behavior. Save JSON output,
profile YAML, model identifier, and command arguments for a reproducible audit.

Artifact Arena does not include telemetry. With a local provider, request data
is sent only to the server address you configure. Review the privacy policy of
any non-local OpenAI-compatible endpoint before using sensitive content.

## Development

```bash
uv run pytest -q
uv run ruff check .
uv run ruff format --check .
uv run mypy src
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for contribution guidance. The project is
licensed under the [MIT License](LICENSE).
