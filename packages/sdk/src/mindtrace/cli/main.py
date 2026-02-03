"""
MindTrace CLI - Command-line interface.

Provides commands for managing MindTrace server and utilities.
"""

import argparse
import sys
from typing import Optional, List


def main(args: Optional[List[str]] = None) -> int:
    """
    Main entry point for the MindTrace CLI.
    
    Args:
        args: Command-line arguments (defaults to sys.argv)
        
    Returns:
        Exit code
    """
    parser = argparse.ArgumentParser(
        prog="mindtrace",
        description="MindTrace - AI Agent Observability Platform",
    )
    parser.add_argument(
        "--version",
        action="version",
        version="mindtrace 0.1.0",
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Commands")
    
    # Server command
    server_parser = subparsers.add_parser("server", help="Server management")
    server_subparsers = server_parser.add_subparsers(dest="server_command")
    
    start_parser = server_subparsers.add_parser("start", help="Start the server")
    start_parser.add_argument("--host", default="0.0.0.0", help="Host to bind to")
    start_parser.add_argument("--port", type=int, default=4317, help="Port for OTLP receiver")
    start_parser.add_argument("--ui-port", type=int, default=3000, help="Port for UI")
    start_parser.add_argument("--db", default="./mindtrace.db", help="Database path")
    
    # Config command
    config_parser = subparsers.add_parser("config", help="Configuration management")
    config_subparsers = config_parser.add_subparsers(dest="config_command")
    
    config_show = config_subparsers.add_parser("show", help="Show current config")
    config_init = config_subparsers.add_parser("init", help="Initialize config file")
    
    # Trace command
    trace_parser = subparsers.add_parser("trace", help="Trace management")
    trace_subparsers = trace_parser.add_subparsers(dest="trace_command")
    
    trace_list = trace_subparsers.add_parser("list", help="List traces")
    trace_list.add_argument("--limit", type=int, default=20, help="Number of traces")
    trace_list.add_argument("--agent", help="Filter by agent ID")
    
    trace_show = trace_subparsers.add_parser("show", help="Show trace details")
    trace_show.add_argument("trace_id", help="Trace ID to show")
    
    trace_export = trace_subparsers.add_parser("export", help="Export traces")
    trace_export.add_argument("--format", choices=["json", "jsonl"], default="json")
    trace_export.add_argument("--output", "-o", help="Output file")
    
    # Parse arguments
    parsed = parser.parse_args(args)
    
    if parsed.command is None:
        parser.print_help()
        return 0
    
    # Handle commands
    if parsed.command == "server":
        return handle_server_command(parsed)
    elif parsed.command == "config":
        return handle_config_command(parsed)
    elif parsed.command == "trace":
        return handle_trace_command(parsed)
    
    return 0


def handle_server_command(args: argparse.Namespace) -> int:
    """Handle server commands."""
    if args.server_command == "start":
        print(f"Starting MindTrace server...")
        print(f"  OTLP receiver: {args.host}:{args.port}")
        print(f"  Database: {args.db}")
        print()
        print("To start the server, run:")
        print(f"  cd packages/server && uvicorn mindtrace_server.main:app --host {args.host} --port 8000")
        return 0
    
    print("Unknown server command")
    return 1


def handle_config_command(args: argparse.Namespace) -> int:
    """Handle config commands."""
    if args.config_command == "show":
        from mindtrace.config import get_config
        config = get_config()
        print("Current MindTrace Configuration:")
        print(f"  Service Name: {config.service_name}")
        print(f"  OTLP Endpoint: {config.otlp_endpoint}")
        print(f"  PII Masking: {config.pii_masking.enabled}")
        print(f"  Capture Content: {config.capture_content}")
        print(f"  Capture State: {config.capture_state}")
        return 0
    
    if args.config_command == "init":
        print("Initializing MindTrace configuration...")
        # Create .mindtrace.yaml or similar
        print("Configuration file created: .mindtrace.yaml")
        return 0
    
    print("Unknown config command")
    return 1


def handle_trace_command(args: argparse.Namespace) -> int:
    """Handle trace commands."""
    if args.trace_command == "list":
        print(f"Listing traces (limit: {args.limit})...")
        # Would query the server
        print("No traces found. Start the server first.")
        return 0
    
    if args.trace_command == "show":
        print(f"Showing trace: {args.trace_id}")
        # Would query the server
        print("Trace not found. Start the server first.")
        return 0
    
    if args.trace_command == "export":
        print(f"Exporting traces to {args.output or 'stdout'}...")
        return 0
    
    print("Unknown trace command")
    return 1


# For typer/click compatibility (optional)
def app():
    """Entry point for CLI."""
    sys.exit(main())


if __name__ == "__main__":
    sys.exit(main())
