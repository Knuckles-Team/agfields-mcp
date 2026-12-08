"""Console entry: serve the agfields-mcp connector through the SDK CLI.

The fleet console script mirrors the template (``scion_sdk.cli:serve``);
this module makes ``python -m agfields_mcp`` equivalent.
"""

from scion_sdk.cli import serve

if __name__ == "__main__":
    serve()
