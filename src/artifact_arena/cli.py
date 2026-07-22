from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from .application.dto import ClassifyArtifactsRequest
from .artifacts import ArtifactProfile, load_artifact_profile, profile_to_yaml
from .classifier import needs_to_dict
from .composition import build_provider_client_from_args, build_use_cases
from .core import (
    GeneratorFunc,
    JudgeFunc,
    make_llm_generator,
    make_llm_judge,
    optimize_prd,
    optimize_requirement,
)
from .domain.models import OptimizedPrd, RequirementResult
from .provider_errors import ProviderError
from .providers import get_registered_provider_names


def main(argv: list[str] | None = None) -> int:
    try:
        return _main(argv)
    except ProviderError as exc:
        print(f"Provider error: {exc}", file=sys.stderr)
    except (ValueError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
    return 1


def _main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="artifact-arena",
        description=("Optimize ideas and artifacts through candidate generation, pairwise evaluation, and Elo-style ranking."),
    )
    sub = parser.add_subparsers(dest="command", required=True)

    optimize = sub.add_parser(
        "optimize",
        help="Optimize a single idea/artifact using context and an artifact profile",
    )
    optimize.add_argument(
        "--input",
        "-i",
        required=True,
        help=("Idea, artifact text, requirement, lyric, copy, or other input to optimize"),
    )
    optimize.add_argument(
        "--context",
        "-c",
        required=True,
        help="Full context for the artifact",
    )
    optimize.add_argument("--variations", type=int, default=10)
    optimize.add_argument("--min-matches", type=int, default=20)
    optimize.add_argument("--seed", type=int, default=7, help="Tournament scheduling seed")
    optimize.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable JSON",
    )
    _add_provider_args(optimize)

    one = sub.add_parser(
        "requirement",
        help="Backward-compatible alias for optimizing a single PRD requirement",
    )
    one.add_argument("--requirement", "-r", required=True)
    one.add_argument(
        "--context",
        "-c",
        required=True,
        help="Full PRD or context text",
    )
    one.add_argument("--variations", type=int, default=10)
    one.add_argument("--min-matches", type=int, default=20)
    one.add_argument("--seed", type=int, default=7, help="Tournament scheduling seed")
    one.add_argument("--json", action="store_true", help="Emit machine-readable JSON")
    _add_provider_args(one)

    prd = sub.add_parser(
        "prd",
        help="Optimize each Markdown bullet requirement in a PRD",
    )
    prd.add_argument(
        "--file",
        "-f",
        help="Path to PRD markdown file. Reads stdin if omitted.",
    )
    prd.add_argument("--variations", type=int, default=10)
    prd.add_argument("--min-matches", type=int, default=20)
    prd.add_argument("--seed", type=int, default=7, help="Tournament scheduling seed")
    prd.add_argument("--output", "-o", help="Write updated PRD to this path")
    prd.add_argument(
        "--json",
        action="store_true",
        help="Emit report as machine-readable JSON",
    )
    _add_provider_args(prd)

    profiles = sub.add_parser(
        "profiles",
        help="List, inspect, and generate artifact profiles",
    )
    profile_sub = profiles.add_subparsers(dest="profile_command", required=True)

    profile_list = profile_sub.add_parser(
        "list",
        help="List built-in artifact profiles",
    )
    profile_list.add_argument("--json", action="store_true")

    profile_inspect = profile_sub.add_parser(
        "inspect",
        help="Print a built-in or custom artifact profile as YAML",
    )
    profile_inspect.add_argument("artifact", help="Built-in artifact profile id")
    profile_inspect.add_argument(
        "--artifact-file",
        default=None,
        help="Inspect a custom YAML profile instead",
    )

    profile_generate = profile_sub.add_parser(
        "generate",
        help="Generate a starter artifact profile YAML",
    )
    profile_generate.add_argument(
        "--id",
        required=True,
        help="Artifact profile id to create",
    )
    profile_generate.add_argument(
        "--description",
        required=True,
        help="What this artifact type is for",
    )
    profile_generate.add_argument(
        "--output",
        "-o",
        required=True,
        help="Where to write the generated YAML profile",
    )
    _add_provider_args(profile_generate)

    classify = sub.add_parser(
        "classify",
        help="Classify which artifact profiles a goal likely needs",
    )
    classify.add_argument(
        "--input",
        "-i",
        required=True,
        help="Raw goal, idea, task, or artifact",
    )
    classify.add_argument("--context", "-c", default="", help="Additional context")
    classify.add_argument("--json", action="store_true", help="Emit machine-readable JSON")
    _add_provider_args(classify, default_provider="lm-studio")

    args = parser.parse_args(argv)
    use_cases = _build_use_cases(args)

    if args.command == "profiles":
        return _handle_profiles(args, use_cases)

    if args.command == "classify":
        classifications = needs_to_dict(
            use_cases["classifier"].execute(
                ClassifyArtifactsRequest(
                    args.input,
                    args.context,
                    set(use_cases["profiles"].list()),
                )
            )
        )
        if args.json:
            print(json.dumps(classifications, indent=2))
        else:
            for item in classifications["needed_artifacts"]:
                status = "exists" if item["exists"] else "missing"
                print(f"{item['id']} ({status}): {item['reason']}")
        return 0

    if args.command == "optimize":
        generator, judge_func, artifact = _provider_functions(args)
        try:
            optimized_requirement_result: RequirementResult = optimize_requirement(
                args.input,
                args.context,
                args.variations,
                args.min_matches,
                artifact=artifact,
                generator=generator,
                judge_func=judge_func,
                seed=args.seed,
            )
        except ProviderError as exc:
            print(f"Provider error: {exc}", file=sys.stderr)
            return 1
        if args.json:
            print(json.dumps(_requirement_to_dict(optimized_requirement_result), indent=2))
        else:
            print(_format_requirement_result(optimized_requirement_result))
        return 0

    if args.command == "requirement":
        generator, judge_func, artifact = _provider_functions(args)
        try:
            requirement_result: RequirementResult = optimize_requirement(
                args.requirement,
                args.context,
                args.variations,
                args.min_matches,
                artifact=artifact,
                generator=generator,
                judge_func=judge_func,
                seed=args.seed,
            )
        except ProviderError as exc:
            print(f"Provider error: {exc}", file=sys.stderr)
            return 1
        if args.json:
            print(json.dumps(_requirement_to_dict(requirement_result), indent=2))
        else:
            print(_format_requirement_result(requirement_result))
        return 0

    if args.command == "prd":
        text = _read_text(args.file)
        generator, judge_func, artifact = _provider_functions(args)
        try:
            prd_result: OptimizedPrd = optimize_prd(
                text,
                args.variations,
                args.min_matches,
                artifact=artifact,
                generator=generator,
                judge_func=judge_func,
                seed=args.seed,
            )
        except ProviderError as exc:
            print(f"Provider error: {exc}", file=sys.stderr)
            return 1
        if args.output:
            with open(args.output, "w", encoding="utf-8") as handle:
                handle.write(prd_result.updated_prd)
        if args.json:
            print(
                json.dumps(
                    {
                        "requirements_processed": prd_result.requirements_processed,
                        "updated_prd": prd_result.updated_prd,
                        "results": [_requirement_to_dict(r) for r in prd_result.requirement_results],
                    },
                    indent=2,
                )
            )
        else:
            print(prd_result.updated_prd)
            print("\n---\n")
            print(f"Processed {prd_result.requirements_processed} requirement(s).")
            for requirement_result_item in prd_result.requirement_results:
                optimized_item: RequirementResult = requirement_result_item
                print(f"- {optimized_item.original} -> C{optimized_item.best.id} rating {optimized_item.best.rating}")
        return 0

    return 2


def _handle_profiles(args: argparse.Namespace, use_cases: dict[str, Any]) -> int:
    if args.profile_command == "list":
        profiles = use_cases["profiles"].list()
        if args.json:
            print(json.dumps({"profiles": profiles}, indent=2))
        else:
            for profile in profiles:
                print(profile)
        return 0

    if args.profile_command == "inspect":
        profile = use_cases["profiles"].inspect(args.artifact, artifact_file=args.artifact_file)
        print(profile_to_yaml(profile), end="")
        return 0

    if args.profile_command == "generate":
        try:
            profile = use_cases["profile_generator"].execute(args.id, args.description)
        except ProviderError as exc:
            print(f"Provider error: {exc}", file=sys.stderr)
            return 1
        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(profile_to_yaml(profile), encoding="utf-8")
        print(f"Wrote artifact profile: {output}")
        return 0

    return 2


def _add_provider_args(parser: argparse.ArgumentParser, default_provider: str = "heuristic") -> None:
    parser.add_argument(
        "--provider",
        choices=["heuristic", *get_registered_provider_names()],
        default=default_provider,
        help=("Model provider. 'heuristic' is offline; registered providers use an OpenAI-compatible client contract."),
    )
    parser.add_argument(
        "--base-url",
        default="http://localhost:1234/v1",
        help="OpenAI-compatible base URL",
    )
    parser.add_argument(
        "--model",
        default="gemma-4-e4b",
        help="Model id served by the provider",
    )
    parser.add_argument(
        "--api-key",
        default=None,
        help="API key used by the provider when required.",
    )
    parser.add_argument(
        "--temperature",
        type=float,
        default=0.7,
        help="Generation temperature",
    )
    parser.add_argument(
        "--judge-temperature",
        type=float,
        default=0.2,
        help="Pairwise judge temperature",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=120,
        help="Provider request timeout in seconds",
    )
    parser.add_argument(
        "--retries",
        type=int,
        default=2,
        help="Retry failed provider requests this many times",
    )
    parser.add_argument(
        "--artifact",
        default="prd",
        help="Built-in artifact profile id, e.g. prd",
    )
    parser.add_argument(
        "--artifact-file",
        default=None,
        help="Path to a custom YAML artifact profile",
    )


def _read_text(path: str | None) -> str:
    if path:
        with open(path, encoding="utf-8") as handle:
            return handle.read()
    return sys.stdin.read()


def _provider_functions(
    args: argparse.Namespace,
) -> tuple[GeneratorFunc | None, JudgeFunc | None, ArtifactProfile]:
    artifact = load_artifact_profile(
        getattr(args, "artifact", "prd"),
        artifact_file=getattr(args, "artifact_file", None),
    )
    if getattr(args, "provider", "heuristic") == "heuristic":
        return None, None, artifact
    client = build_provider_client_from_args(args)
    if client is None:
        raise ValueError(f"Unknown provider: {getattr(args, 'provider', 'heuristic')}")
    return (
        make_llm_generator(client, artifact=artifact, temperature=args.temperature),
        make_llm_judge(client, artifact=artifact, temperature=args.judge_temperature),
        artifact,
    )


def _build_use_cases(args: argparse.Namespace) -> dict[str, Any]:
    return build_use_cases(
        args,
        provider_client_builder=build_provider_client_from_args,
    )


def _format_requirement_result(result: Any) -> str:
    lines = [
        "Artifact Arena Result",
        "========================",
        f"Original: {result.original}",
        "",
        (f"Best version (C{result.best.id}, rating {result.best.rating}, generated_by={result.best.generated_by}):"),
        result.best.text,
        "",
        f"Matches played: {result.matches_played}",
        "",
        "Top candidates:",
    ]
    for candidate in result.candidates[:5]:
        lines.append(
            f"- C{candidate.id} rating={candidate.rating} W/L/D={candidate.wins}/{candidate.losses}/{candidate.draws} generated_by={candidate.generated_by}: {candidate.text}"
        )
    lines.extend(["", "Audit:"])
    lines.extend(f"- {entry}" for entry in result.audit[:12])
    if len(result.audit) > 12:
        lines.append(f"- ... {len(result.audit) - 12} more audit entries")
    return "\n".join(lines)


def _requirement_to_dict(result: Any) -> dict[str, Any]:
    return {
        "original": result.original,
        "best": {
            "id": result.best.id,
            "text": result.best.text,
            "rating": result.best.rating,
            "generated_by": result.best.generated_by,
            "wins": result.best.wins,
            "losses": result.best.losses,
            "draws": result.best.draws,
        },
        "matches_played": result.matches_played,
        "candidates": [
            {
                "id": c.id,
                "text": c.text,
                "rating": c.rating,
                "generated_by": c.generated_by,
                "wins": c.wins,
                "losses": c.losses,
                "draws": c.draws,
            }
            for c in result.candidates
        ],
        "audit": result.audit,
        "matches": [
            {
                "candidate_a": match.candidate_a,
                "candidate_b": match.candidate_b,
                "judge": match.judge,
                "winner": match.winner,
                "confidence": match.confidence,
                "rationale": match.rationale,
            }
            for match in result.matches
        ],
    }


if __name__ == "__main__":
    raise SystemExit(main())
