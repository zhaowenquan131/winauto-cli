from __future__ import annotations

import argparse
import json
import sys

from winauto_cli.automation import (
    capture_image,
    dump_identifiers,
    find_elements,
    inspect_element,
    list_windows,
    parse_path_query,
    perform_action,
    resolve_element,
    run_assertion,
    safe_summary,
)
from winauto_cli.errors import WinAutoCliError
from winauto_cli.models import RuntimeOptions, Selector


AGENT_COMMANDS = {"list-windows", "find", "inspect", "act", "assert", "screenshot"}


class HelpFormatter(argparse.RawDescriptionHelpFormatter):
    pass



def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="winauto-cli",
        description=(
            "Windows UI automation CLI powered by pywinauto.\n\n"
            "Recommended workflow:\n"
            "  1. list-windows   -> find the target top-level window\n"
            "  2. find           -> gather candidate elements\n"
            "  3. inspect        -> inspect one element and copy recommended selectors or paths\n"
            "  4. act            -> click, type, invoke, or set_text\n"
            "  5. assert         -> verify the expected result\n"
            "  6. screenshot     -> capture visual evidence for a window or element\n"
        ),
        epilog=(
            "Quick examples:\n"
            "  winauto-cli list-windows\n"
            "  winauto-cli find --window-title \"MyApp\" --control-type Button --max-results 10\n"
            "  winauto-cli inspect --window-title \"MyApp\" --path \"//Button[@name='Submit']\"\n"
            "  winauto-cli act --window-title \"MyApp\" --path \"//Button[@name='Submit']\" --action click\n"
            "  winauto-cli assert --window-title \"MyApp\" --path \"//Button[@name='Submit']\" --assertion exists\n"
            "  winauto-cli screenshot --window-title \"MyApp\" --out app-window.png\n"
        ),
        formatter_class=HelpFormatter,
    )
    subparsers = parser.add_subparsers(dest="command", required=True, metavar="command")

    list_windows_parser = subparsers.add_parser(
        "list-windows",
        help="List top-level windows",
        description="List the current desktop top-level windows. Use this first when you are not sure what window title to target.",
        epilog="Example:\n  winauto-cli list-windows --max-results 20",
        formatter_class=HelpFormatter,
    )
    list_windows_parser.add_argument("--max-results", type=int, default=50, help="Maximum number of windows to return")
    _add_runtime_arguments(list_windows_parser)

    find_parser = subparsers.add_parser(
        "find",
        help="Find matching elements and return candidate summaries",
        description=(
            "Search for candidate elements. This command is agent-oriented: it returns candidate sets instead of forcing a single match.\n\n"
            "Use either property selectors (--name, --auto-id, --control-type) or a path query (--path)."
        ),
        epilog=(
            "Examples:\n"
            "  winauto-cli find --window-title \"MyApp\" --control-type Button --max-results 10\n"
            "  winauto-cli find --window-title \"MyApp\" --name \"Submit\"\n"
            "  winauto-cli find --window-title \"MyApp\" --path \"//Button[@name='Submit']\"\n"
            "  winauto-cli find --window-title \"MyApp\" --path \"Pane/Edit[0]\"\n"
        ),
        formatter_class=HelpFormatter,
    )
    inspect_parser = subparsers.add_parser(
        "inspect",
        help="Inspect one resolved element in detail",
        description=(
            "Resolve one element and return detailed metadata, including child summaries, parent chain, supported patterns, recommended selectors, and recommended paths.\n\n"
            "Use this after find when you need to refine a selector or path."
        ),
        epilog=(
            "Examples:\n"
            "  winauto-cli inspect --window-title \"MyApp\" --name \"Submit\"\n"
            "  winauto-cli inspect --window-title \"MyApp\" --path \"//Button[@name='Submit']\"\n"
        ),
        formatter_class=HelpFormatter,
    )
    act_parser = subparsers.add_parser(
        "act",
        help="Run one action against a resolved element",
        description=(
            "Resolve one element and perform a single action.\n\n"
            "Supported actions:\n"
            "  click     -> perform a real mouse click via click_input()\n"
            "  type      -> type keyboard text, with fallback to edit assignment\n"
            "  invoke    -> call the control's invoke pattern\n"
            "  set_text  -> set edit text directly without simulated typing\n"
        ),
        epilog=(
            "Examples:\n"
            "  winauto-cli act --window-title \"MyApp\" --path \"//Button[@name='Submit']\" --action click\n"
            "  winauto-cli act --window-title \"MyApp\" --control-type Edit --action type --text \"hello\"\n"
            "  winauto-cli act --window-title \"MyApp\" --control-type Edit --action set_text --text \"hello\"\n"
        ),
        formatter_class=HelpFormatter,
    )
    assert_parser = subparsers.add_parser(
        "assert",
        help="Run one assertion against resolved elements",
        description=(
            "Resolve candidate elements and assert on existence, count, text, enabled state, or visibility.\n\n"
            "Assertion rules:\n"
            "  exists       -> succeeds when at least one match exists\n"
            "  count        -> requires --expected\n"
            "  text_equals  -> requires --expected\n"
            "  enabled      -> requires --expected-bool true|false\n"
            "  visible      -> requires --expected-bool true|false\n"
        ),
        epilog=(
            "Examples:\n"
            "  winauto-cli assert --window-title \"MyApp\" --path \"//Button[@name='Submit']\" --assertion exists\n"
            "  winauto-cli assert --window-title \"MyApp\" --name \"Submit\" --assertion enabled --expected-bool true\n"
            "  winauto-cli assert --window-title \"MyApp\" --control-type Button --assertion count --expected 3\n"
        ),
        formatter_class=HelpFormatter,
    )
    screenshot_parser = subparsers.add_parser(
        "screenshot",
        help="Capture a screenshot for a resolved window or element",
        description=(
            "Resolve one window or element and save a screenshot to disk.\n\n"
            "Use --highlight to draw a temporary outline before capture. This is useful for visual verification and failure evidence."
        ),
        epilog=(
            "Examples:\n"
            "  winauto-cli screenshot --window-title \"MyApp\" --out app-window.png\n"
            "  winauto-cli screenshot --window-title \"MyApp\" --path \"//Button[@name='Submit']\" --out submit-button.png\n"
            "  winauto-cli screenshot --window-title \"MyApp\" --path \"//Button[@name='Submit']\" --highlight --out submit-button-marked.png\n"
        ),
        formatter_class=HelpFormatter,
    )

    dump_parser = subparsers.add_parser(
        "dump",
        help="Print a recursive tree for the resolved element",
        description="Resolve one element and print a recursive tree view of its descendants. Useful for tree exploration when inspect is too narrow.",
        epilog="Example:\n  winauto-cli dump --window-title \"MyApp\"",
        formatter_class=HelpFormatter,
    )
    click_parser = subparsers.add_parser(
        "click",
        help="Compatibility alias for act --action click",
        description="Compatibility alias around 'act --action click'. Prefer 'act' for new automation flows.",
        epilog="Example:\n  winauto-cli click --window-title \"MyApp\" --name \"Submit\"",
        formatter_class=HelpFormatter,
    )
    type_parser = subparsers.add_parser(
        "type",
        help="Compatibility alias for act --action type",
        description="Compatibility alias around 'act --action type'. Prefer 'act' for new automation flows.",
        epilog="Example:\n  winauto-cli type --window-title \"MyApp\" --control-type Edit --text \"hello\"",
        formatter_class=HelpFormatter,
    )

    for command_parser in [find_parser, inspect_parser, act_parser, assert_parser, screenshot_parser, dump_parser, click_parser, type_parser]:
        _add_common_arguments(command_parser)

    find_parser.add_argument("--max-results", type=int, default=20, help="Maximum number of matches to return")

    inspect_parser.add_argument("--child-limit", type=int, default=20, help="Maximum number of direct children to include")
    inspect_parser.add_argument("--parent-limit", type=int, default=8, help="Maximum number of parents to include")

    act_parser.add_argument("--action", choices=["click", "type", "invoke", "set_text"], required=True, help="Action to perform")
    act_parser.add_argument("--text", help="Text payload for type or set_text")

    assert_parser.add_argument("--assertion", choices=["exists", "count", "text_equals", "enabled", "visible"], required=True, help="Assertion to run")
    assert_parser.add_argument("--expected", help="Expected value for count or text assertions")
    assert_parser.add_argument("--expected-bool", choices=["true", "false"], help="Expected boolean for enabled or visible assertions")
    assert_parser.add_argument("--max-results", type=int, default=20, help="Maximum number of matches to inspect for assertions")

    screenshot_parser.add_argument("--out", required=True, help="Output image path, for example app-window.png or D:\\tmp\\app-window.png")
    screenshot_parser.add_argument("--highlight", action="store_true", help="Draw a temporary outline before capture")
    screenshot_parser.add_argument("--highlight-duration-ms", type=int, default=800, help="How long the temporary outline stays visible before capture")
    screenshot_parser.add_argument("--highlight-colour", default="red", help="Outline colour passed to pywinauto draw_outline")
    screenshot_parser.add_argument("--highlight-thickness", type=int, default=3, help="Outline thickness in pixels")

    type_parser.add_argument("--text", required=True, help="Text to send to the resolved element")

    return parser



def _add_runtime_arguments(parser: argparse.ArgumentParser) -> None:
    runtime_group = parser.add_argument_group("runtime options")
    runtime_group.add_argument("--backend", choices=["uia", "win32"], default="uia", help="pywinauto backend")
    runtime_group.add_argument("--timeout", type=float, default=5.0, help="Maximum seconds to wait for element resolution")
    runtime_group.add_argument("--verbose", action="store_true", help="Print debug logs during element resolution")
    runtime_group.add_argument("--json", action="store_true", help="Force JSON output for compatibility commands")



def _add_common_arguments(parser: argparse.ArgumentParser) -> None:
    _add_runtime_arguments(parser)
    search_group = parser.add_argument_group("search scope")
    search_group.add_argument("--top-level-only", action="store_true", help="Resolve target selector against direct children only")

    window_group = parser.add_argument_group("window selector")
    window_group.add_argument("--window-title", help="Top-level window title")
    window_group.add_argument("--window-title-re", help="Top-level window title regex")
    window_group.add_argument("--window-class-name", help="Top-level window class name")
    window_group.add_argument("--window-auto-id", help="Top-level window automation id")

    target_group = parser.add_argument_group("target selector")
    target_group.add_argument("--name", help="Target element name or visible text")
    target_group.add_argument("--auto-id", help="Target element automation id")
    target_group.add_argument("--control-type", help="Target element control type, for example Button or Edit")
    target_group.add_argument("--class-name", help="Target element class name")
    target_group.add_argument("--index", type=int, help="Zero-based index when multiple elements match")
    target_group.add_argument(
        "--path",
        help="XPath-like desktop query, for example //Button[@name='OK'] or Pane/Edit[0]",
    )



def _window_selector(args: argparse.Namespace) -> Selector:
    return Selector(
        title=args.window_title,
        title_re=args.window_title_re,
        auto_id=args.window_auto_id,
        class_name=args.window_class_name,
    )



def _target_selector(args: argparse.Namespace) -> Selector:
    return Selector(
        name=args.name,
        auto_id=args.auto_id,
        control_type=args.control_type,
        class_name=args.class_name,
        index=args.index,
    )



def _runtime_options(args: argparse.Namespace) -> RuntimeOptions:
    return RuntimeOptions(
        backend=args.backend,
        timeout=args.timeout,
        top_level_only=args.top_level_only if hasattr(args, "top_level_only") else False,
        verbose=args.verbose,
    )



def _should_output_json(args: argparse.Namespace) -> bool:
    return args.command in AGENT_COMMANDS or getattr(args, "json", False)



def _emit(payload, as_json: bool) -> None:
    if as_json:
        print(json.dumps(payload, ensure_ascii=True, indent=2))
        return

    if isinstance(payload, str):
        print(payload)
        return

    if isinstance(payload, list):
        for item in payload:
            print(_format_summary(item))
            print()
        return

    print(_format_summary(payload))



def _format_summary(summary: dict[str, object]) -> str:
    lines = []
    for key, value in summary.items():
        if value is None:
            continue
        lines.append(f"{key}: {value}")
    return "\n".join(lines)



def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    as_json = _should_output_json(args)

    try:
        path_steps = None
        if getattr(args, "path", None):
            path_steps = [step.raw for step in parse_path_query(args.path)]

        if args.command == "list-windows":
            windows = list_windows(_runtime_options(args), max_results=args.max_results)
            _emit({"ok": True, "count": len(windows), "windows": windows}, as_json)
            return 0

        if args.command == "find":
            matches = find_elements(
                _window_selector(args),
                _target_selector(args),
                _runtime_options(args),
                max_results=args.max_results,
                path_query=args.path,
            )
            payload = {
                "ok": True,
                "count": len(matches),
                "matches": [safe_summary(match) for match in matches],
            }
            if args.path:
                payload["path"] = args.path
                payload["parsed_path"] = path_steps
            _emit(payload, as_json)
            return 0

        if args.command == "inspect":
            element = resolve_element(_window_selector(args), _target_selector(args), _runtime_options(args), path_query=args.path)
            payload = {"ok": True, **inspect_element(element, child_limit=args.child_limit, parent_limit=args.parent_limit)}
            if args.path:
                payload["path"] = args.path
                payload["parsed_path"] = path_steps
            _emit(payload, as_json)
            return 0

        if args.command == "act":
            element = resolve_element(_window_selector(args), _target_selector(args), _runtime_options(args), path_query=args.path)
            payload = perform_action(element, action=args.action, text=args.text)
            if args.path:
                payload["path"] = args.path
                payload["parsed_path"] = path_steps
            _emit({"ok": True, **payload}, as_json)
            return 0

        if args.command == "assert":
            expected_bool = None
            if args.expected_bool is not None:
                expected_bool = args.expected_bool == "true"
            matches = find_elements(
                _window_selector(args),
                _target_selector(args),
                _runtime_options(args),
                max_results=args.max_results,
                path_query=args.path,
            )
            payload = run_assertion(matches, assertion=args.assertion, expected=args.expected, expected_bool=expected_bool)
            if args.path:
                payload["path"] = args.path
                payload["parsed_path"] = path_steps
            _emit({"ok": True, **payload}, as_json)
            return 0

        if args.command == "screenshot":
            element = resolve_element(_window_selector(args), _target_selector(args), _runtime_options(args), path_query=args.path)
            payload = capture_image(
                element,
                out_path=args.out,
                highlight=args.highlight,
                highlight_duration_ms=args.highlight_duration_ms,
                highlight_colour=args.highlight_colour,
                highlight_thickness=args.highlight_thickness,
            )
            if args.path:
                payload["path"] = args.path
                payload["parsed_path"] = path_steps
            _emit({"ok": True, **payload}, as_json)
            return 0

        element = resolve_element(_window_selector(args), _target_selector(args), _runtime_options(args), path_query=args.path)

        if args.command == "dump":
            dump_text = dump_identifiers(element)
            payload = {"dump": dump_text, "element": safe_summary(element)} if as_json else dump_text
            _emit(payload, as_json)
            return 0

        if args.command == "click":
            payload = perform_action(element, action="click")
            _emit(payload, as_json)
            return 0

        if args.command == "type":
            payload = perform_action(element, action="type", text=args.text)
            _emit(payload, as_json)
            return 0

        parser.error(f"unsupported command: {args.command}")
        return 2
    except WinAutoCliError as exc:
        message = str(exc)
        if as_json:
            error_payload = {"ok": False, "error": message}
            if message.startswith("{") and message.endswith("}"):
                try:
                    error_payload = {"ok": False, **json.loads(message)}
                except json.JSONDecodeError:
                    pass
            print(json.dumps(error_payload, ensure_ascii=True, indent=2), file=sys.stderr)
        else:
            print(f"error: {message}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
