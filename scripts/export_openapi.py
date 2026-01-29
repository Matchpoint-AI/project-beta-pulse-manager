#!/usr/bin/env python3
"""Export OpenAPI schema from the FastAPI app.

Usage:
    python scripts/export_openapi.py > openapi.json
    python scripts/export_openapi.py --yaml > openapi.yaml
"""

import argparse
import json
import sys


def main():
    parser = argparse.ArgumentParser(description="Export OpenAPI schema")
    parser.add_argument("--yaml", action="store_true", help="Output as YAML")
    args = parser.parse_args()

    # Import app after parsing args to avoid slow startup for --help
    from src.main import app

    schema = app.openapi()

    if args.yaml:
        try:
            import yaml

            print(yaml.dump(schema, sort_keys=False, default_flow_style=False))
        except ImportError:
            print("PyYAML is required for YAML output. Install with: pip install pyyaml")
            sys.exit(1)
    else:
        print(json.dumps(schema, indent=2))


if __name__ == "__main__":
    main()
