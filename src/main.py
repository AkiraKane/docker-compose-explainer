#!/usr/bin/env python3
"""Docker Compose AI Explainer — explain docker-compose.yml in plain English."""

import argparse
import sys
import os

from parser import parse_compose_file, parse_compose, ComposeFile
from llm import explain_compose, check_ollama


def main():
    parser = argparse.ArgumentParser(
        description="Explain docker-compose.yml files in plain English using AI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s docker-compose.yml              # Explain a compose file
  %(prog)s docker-compose.yml --structure  # Show parsed structure only
  %(prog)s docker-compose.yml --json       # Output as JSON
  %(prog)s - < docker-compose.yml          # Read from stdin
        """,
    )
    parser.add_argument("file", help="Path to docker-compose.yml (use '-' for stdin)")
    parser.add_argument("--ollama-url", default="http://localhost:11434",
                        help="Ollama API URL")
    parser.add_argument("--model", default="llama3.2",
                        help="Ollama model to use")
    parser.add_argument("--structure", action="store_true",
                        help="Show parsed structure only (no AI)")
    parser.add_argument("--json", action="store_true",
                        help="Output parsed data as JSON")

    args = parser.parse_args()

    # Read input
    if args.file == "-":
        content = sys.stdin.read()
        compose = parse_compose(content)
    else:
        if not os.path.exists(args.file):
            print(f"Error: File not found: {args.file}", file=sys.stderr)
            sys.exit(1)
        compose = parse_compose_file(args.file)

    if not compose.services:
        print("Error: No services found in compose file.", file=sys.stderr)
        sys.exit(1)

    # Show summary
    print(f"Services: {compose.service_count}")
    for svc in compose.services:
        image = svc.image or svc.build or "custom"
        print(f"  - {svc.name}: {image}")
    print()

    # JSON output
    if args.json:
        import json
        data = {
            "version": compose.version,
            "services": [
                {
                    "name": s.name,
                    "image": s.image,
                    "build": s.build,
                    "ports": [str(p) for p in s.ports],
                    "volumes": s.volumes,
                    "environment": s.environment,
                    "depends_on": s.depends_on,
                    "command": s.command,
                    "restart": s.restart,
                    "networks": s.networks,
                }
                for s in compose.services
            ],
            "volumes": list(compose.volumes.keys()),
            "networks": list(compose.networks.keys()),
        }
        print(json.dumps(data, indent=2))
        return

    # Structure only
    if args.structure:
        print(compose.to_prompt())
        return

    # Check Ollama
    if not check_ollama(args.ollama_url):
        if not os.environ.get("OPENAI_API_KEY"):
            print("Error: Neither Ollama nor OPENAI_API_KEY available.",
                  file=sys.stderr)
            print("Use --structure to see parsed data without AI.", file=sys.stderr)
            sys.exit(1)

    # Generate explanation
    print("Generating explanation...")
    try:
        explanation = explain_compose(
            compose.to_prompt(),
            ollama_url=args.ollama_url,
            model=args.model,
        )
    except ConnectionError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    print(explanation)


if __name__ == "__main__":
    main()
