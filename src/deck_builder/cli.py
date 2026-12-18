"""The deck-builder command line. One surface for people and agents.

Human output is terse: one line per issue, then one summary line. `--json` prints one object.
Exit codes: 0 success, 1 validation issues, 2 usage or environment errors.
"""
from __future__ import annotations

import argparse
import json
import sys
import traceback
from collections.abc import Callable

from deck_builder import __version__, docs
from deck_builder.errors import EXIT_ENV, EnvError, Result

Handler = Callable[[argparse.Namespace], Result]

EPILOG = """\
start here:
  deck-builder project doctor        what this machine can do; building needs nothing
                                     more, rendering (--render) needs LibreOffice or
                                     PowerPoint for Mac, and poppler
  deck-builder project init          set up this folder: deck-builder.toml, a neutral
                                     brand and example decks under workspace/
  deck-builder project paths         find decks, input folders and output locations
  deck-builder deck check how-it-works --render
                                     check, build and render the example deck
  deck-builder docs deck-md          how to write a deck; `deck-builder docs` lists
                                     every topic
  deck-builder docs workflow         the steps, and where every input and output lives

The project and deck actions also work directly (deck check = check).
Run from the project folder or any subfolder. Paths you type are relative to
the current folder. Use project paths <name> to see a deck's configured paths.

--config goes before the command: deck-builder --config <file> <command>. Without
it, the config is $DECK_BUILDER_CONFIG, else the nearest deck-builder.toml at or
above the current folder.
Every command but mcp takes --json for one JSON object on stdout.
Exit codes: 0 success (warnings don't change it), 1 issues to fix in the content,
2 usage or setup problem: a missing file, an unknown brand, a missing renderer, or
an output someone edited by hand (OUTPUT_EDITED). Errors go to stderr, or into the
--json object. A code an error or issue names has its cause and fix in
`deck-builder explain <CODE>`.
"""

BRAND_ACTIONS = """\
actions, and what each takes (anything else is refused):
  list                                  the brands: slug, version, valid, path
  show SLUG [--compact]                 a kit's layouts, each field's budget, colors, logos, icons
  check SLUG                            check a kit: schemas, template, assets, contrast
  init SLUG --from BRAND_YAML [--out DIR] [--force]
                                        generate a kit from a brand.yaml whose slug: is SLUG
  init SLUG --force                     regenerate an existing kit from its own brand.yaml
                                        (the fix for KIT_STALE), backing it up first
  adopt SLUG --template FILE [--out DIR] [--force]
                                        wrap an existing .potx or .pptx as a kit
  add-asset SLUG FILE.png --as logo/<id> [--force]
  add-asset SLUG FILE.png --as icon/<id> [--force]
                                        copy a PNG in; an icon needs icons: dir: in brand.yaml
  copy SLUG NEW_SLUG                    copy a kit to a new slug, beside the original
"""


def build_parser() -> tuple[argparse.ArgumentParser, dict[str, Handler]]:
    """Every subcommand and its handler. The MCP server parses tool calls with this same parser."""
    from deck_builder import commands  # here, so a dependency missing from the install reaches main's message

    ap = argparse.ArgumentParser(
        prog="deck-builder",
        description="Build branded, editable PowerPoint decks from markdown or spreadsheets.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=EPILOG,
    )
    ap.add_argument("--version", action="version", version=f"deck-builder {__version__}")
    ap.add_argument("--config", help="config file (default: nearest deck-builder.toml)")
    sub = ap.add_subparsers(dest="command", metavar="<command>")
    handlers: dict[str, Handler] = {}
    groups = {
        "project": ("init", "paths", "doctor"),
        "deck": ("new", "stage", "check", "build", "render", "convert", "import", "fix-text"),
    }
    # Both spellings share the same parser and handler, including JSON command names.
    grouped = {}
    for group, verbs in groups.items():
        parent = sub.add_parser(group, help=", ".join(verbs))
        grouped[group] = parent.add_subparsers(dest="command", required=True, metavar="<action>",
                                                help=f"choose a {group} action")

    def add(name: str, help_: str, handler: Handler) -> argparse.ArgumentParser:
        group = next((g for g, verbs in groups.items() if name in verbs), None)
        if group:
            p = grouped[group].add_parser(name, help=help_, description=help_)
            sub.choices[name] = p
        else:
            p = sub.add_parser(name, help=help_, description=help_)
        p.add_argument("--json", action="store_true", help="print one JSON object")
        handlers[name] = handler
        return p

    p = add("docs", "print a reference topic; no topic lists them", commands.docs_cmd)
    p.add_argument("topic", nargs="?", help=f"one of: {', '.join(docs.topics())}")
    p = add("explain", "print the cause and fix for an issue code", commands.explain)
    p.add_argument("code", help="an issue code from a check or build, e.g. BUDGET_CHARS")

    p = add("init", "create the workspace, config, neutral example brand and example decks", commands.init_cmd)
    p.add_argument("--workspace", help="dedicated workspace folder relative to the new config or absolute")
    p.add_argument("--dir", help="the folder to set up, created if missing: deck-builder.toml and workspace/ "
                                 "(brands, decks, out) go in it (default: the current directory)")
    p = add("doctor", "check dependencies, render backends, the config and the agents' tools; exits 2 when decks "
            "can't be built, and 0 when only rendering is unavailable", commands.doctor_cmd)
    p.add_argument("--powerpoint", action="store_true",
                   help="also test PowerPoint automation (launches PowerPoint; the first run shows a macOS prompt)")
    p = add("brand", "list, show, check, init or adopt brand kits, or add a logo or icon", commands.brand_cmd)
    p.formatter_class = argparse.RawDescriptionHelpFormatter
    p.epilog = BRAND_ACTIONS
    p.add_argument("action", choices=list(commands.BRAND_INPUTS),
                   help="what to do; each action and what it takes is listed below")
    p.add_argument("slug", nargs="?", help="the brand's slug, e.g. neutral")
    p.add_argument("file", nargs="?", help="add-asset: the PNG; copy: the new slug")
    p.add_argument("--as", dest="as_", metavar="KIND/ID", help="add-asset: logo/<id> or icon/<id>")
    p.add_argument("--from", dest="from_", metavar="BRAND_YAML", help="init: the brand.yaml to generate from")
    p.add_argument("--template", help="adopt: the .potx or .pptx to wrap")
    p.add_argument("--out", help="folder to create the kit in (default: the first brand_paths entry in "
                                 "deck-builder.toml, workspace/brands)")
    p.add_argument("--force", action="store_true",
                   help="replace the generated files of an existing kit, or an existing asset; the whole kit is "
                        "copied to <kit>/backups/<time>/ first")
    p.add_argument("--compact", action="store_true",
                   help="show: print a dense one-line-per-layout cheat sheet for agents")
    p = add("paths", "print the resolved workspace and per-deck input, staging and output paths", commands.paths_cmd)
    p.add_argument("deck", nargs="?",
                   help="optional deck slug (under workspace/decks/), deck folder, or deck file")
    p = add("new", "scaffold a new deck folder with source/, assets/, screenshots/ and a starter deck.md",
            commands.new_cmd)
    p.add_argument("name", help="deck slug (lowercase letters, digits, hyphens, e.g. q4-plan)")
    p.add_argument("--brand", help="brand slug for front matter (default: config default_brand or neutral)")
    p.add_argument("--dir", help="create the deck in this folder instead of workspace/decks/<name>")
    p.add_argument("--title", help="title for the starter deck (default: derived from name)")
    p.add_argument("--force", action="store_true", help="replace an existing deck.md in the target folder")
    p = add("stage", "copy user input files into a deck's source/, assets/ or assets/screenshots/ folder",
            commands.stage_cmd)
    p.add_argument("deck", help="deck slug (under workspace/decks/), deck folder, or deck file")
    p.add_argument("files", nargs="+", help="one or more source files or images to copy in (originals stay untouched)")
    p.add_argument("--as", dest="as_", choices=["source", "asset", "screenshot"], default=None,
                   help="where to place the files (default: images -> assets/, everything else -> source/)")
    p.add_argument("--force", action="store_true", help="replace an existing staged file of the same name")
    p = add("inspect", "list a template's layouts and placeholders, or the words on every slide of any .pptx",
            commands.inspect_cmd)
    p.add_argument("template", help="a .potx or .pptx")
    what = p.add_mutually_exclusive_group()
    what.add_argument("--yaml", action="store_true", help="print a starter layouts block for tokens.yaml")
    what.add_argument("--text", action="store_true", help="each slide's words: title, text boxes, tables, alt "
                      "text and notes, with `code`, bold and links marked as in deck.md")
    what.add_argument("--index", action="store_true",
                      help="one line per slide: position, the number shown on it, section and title")
    p = add("assets", "inventory a brand's or a deck's assets", commands.assets_cmd)
    p.add_argument("target", help="a brand slug, or a deck file to list the assets its slides use")
    p.add_argument("--images", action="store_true", help="for a deck: each image its fields and notes name, and "
                   "whether it's shown, cropped, notes only, missing or unused")
    deck_help = "a deck name, a deck.md, deck.xlsx or deck.csv file, or the folder holding it"
    p = add("check", "validate a deck; with --render, also build, render and measure it", commands.check)
    p.add_argument("deck", help=deck_help)
    p.add_argument("--brand", help="brand slug (overrides the deck's brand:)")
    p.add_argument("--render", action="store_true", help="also build, render and measure: the .pptx goes to "
                   "workspace/out/<deck folder name>.pptx (or the front matter's output:), and the PDF, slide "
                   "PNGs and contact sheets into <name>.render/ beside it")
    p.add_argument("--spine", action="store_true", help="review titles, layouts and source notes before building")
    p.add_argument("--trim", action="store_true", help="list the text budget issues as one row per field, most "
                   "over first: trim (doesn't fit its box) or fits (over a rough count only)")
    p.add_argument("--backend", choices=["auto", "powerpoint", "libreoffice"], default=None,
                   help="only with --render: default from config: auto prefers PowerPoint for Mac, then LibreOffice")
    p.add_argument("-o", "--output",
                   help="only with --render: the .pptx to write, or an existing folder to write it in "
                        "(the .render/ folder goes beside it)")
    p.add_argument("--force", action="store_true",
                   help="only with --render: replace the output even if it was hand-edited after a previous build")
    p = add("build", "build a deck into a .pptx", commands.build)
    p.add_argument("deck", help=deck_help)
    p.add_argument("--brand", help="brand slug (overrides the deck's brand:)")
    p.add_argument("-o", "--output", help="the .pptx to write, or an existing folder to write it in; with --data, "
                                          "a folder "
                                          "(default: workspace/out/<deck>.pptx, named after the deck's folder, or its "
                                          "file name when that isn't deck.md, deck.xlsx or deck.csv; front matter "
                                          "output: changes it; with --data, workspace/out/<deck>/)")
    p.add_argument("--data", help="bulk mode: one deck per row of this csv or xlsx")
    p.add_argument("--name", help="with --data: the file name pattern, e.g. '{{client}}.pptx' (default "
                                  "'{{_row}}.pptx': 001.pptx, 002.pptx ...)")
    p.add_argument("--force", action="store_true",
                   help="replace the output even if it was hand-edited after a previous build")
    p = add("convert", "convert a deck between .md, .xlsx and .csv, losing nothing", commands.convert_cmd)
    p.add_argument("input", help="the deck to convert: .md, .xlsx or .csv")
    p.add_argument("output", help="the file to write; its extension (.md, .xlsx or .csv) picks the format")
    p.add_argument("--force", action="store_true", help="replace the output file if it exists")
    p = add("import", "turn an existing .pptx back into deck.md, its images and a report of what needs a decision",
            commands.import_cmd)
    p.add_argument("pptx", help="the .pptx to import; it's treated as untrusted")
    p.add_argument("out", help="the deck folder to write deck.md, assets/ and import-report.md into, usually a "
                               "new one such as workspace/decks/<deck>")
    which = p.add_mutually_exclusive_group(required=True)
    which.add_argument("--brand", help="map the slides onto this existing brand kit (also how a deck is re-branded)")
    which.add_argument("--adopt", metavar="SLUG",
                       help="make a new kit from the file's own masters and layouts, in the first brand_paths "
                            "folder, then map onto it")
    p.add_argument("--force", action="store_true", help="replace an existing deck.md, or an adopted kit's files")
    p = add("fix-text", "replace no-break spaces, zero-width and other invisible characters, and private-use "
            "glyphs in a text file, rewriting it in place (INVISIBLE_CHAR)", commands.fix_text_cmd)
    p.add_argument("file", help="a deck.md or deck.csv file, the folder holding it, or any UTF-8 text file such "
                                "as a draft")
    p = add("render", "render a .pptx to a PDF, slide PNGs and contact sheets in <name>.render/ beside it; flags "
            "slides to look at", commands.render_cmd)
    p.add_argument("pptx", help="a built .pptx (to build and render a deck in one step: check --render)")
    p.add_argument("--backend", choices=["auto", "powerpoint", "libreoffice"], default=None,
                   help="default from config: auto prefers PowerPoint for Mac, then LibreOffice")
    p.add_argument("--slides", help="only these slide numbers, comma-separated; the other slides' PNGs from an "
                                    "earlier run stay, deck.pdf holds the whole deck and the contact sheets only "
                                    "these slides")
    p.add_argument("--dpi", type=int, help="PNG resolution, 48 to 300 (default from config, 96)")
    sub.add_parser("mcp", help="serve the engine as MCP tools over stdio, confined to the workspace (for agents)",
                   description="serve the engine as MCP tools over stdio, confined to the workspace, for agents with "
                               "no shell. An agent client starts it and talks over stdin and stdout, so run by hand "
                               "it waits for input. Run it from the folder holding deck-builder.toml.")
    p = add("schema", "print a JSON Schema", commands.schema_cmd)
    p.add_argument("name", choices=["brand", "tokens", "manifest"],
                   help="brand.yaml, tokens.yaml, or a build's manifest.json")
    p = add("skills", "link the installed skills and agents into ~/.claude for other repos", commands.skills_cmd)
    p.add_argument("action", choices=["install"], help="install: link the skills and agents (needs --yes)")
    p.add_argument("--target", help="the Claude Code folder to link into (default: ~/.claude)")
    p.add_argument("--yes", action="store_true", help="create the links; without it, only show the plan")
    return ap, handlers


def emit(result: Result, as_json: bool) -> None:
    if as_json:
        print(json.dumps(result.as_dict(), default=str))
        return
    for issue in result.issues:
        print(issue.human(), file=sys.stderr if issue.severity == "error" else sys.stdout)
    codes = sorted({i.code for i in result.issues if i.severity == "error"})
    if codes:
        also = f" (also {', '.join(codes[1:])})" if codes[1:] else ""
        print(f"for the fix: deck-builder explain {codes[0]}{also}", file=sys.stderr)
    if result.summary:
        print(result.summary)


def run(handler: Handler, args: argparse.Namespace) -> Result:
    """Run one command; an environment problem becomes a Result with `error` (and `code`) and exit 2. So does
    an unexpected exception, with its traceback on stderr, so --json output stays one object and a crash
    never reads as exit 1 (issues to fix in the deck)."""
    try:
        return handler(args)
    except EnvError as e:
        result = Result(command=args.command, ok=False, exit_code=EXIT_ENV)
        result.data["error"] = str(e)
        if e.code:
            result.data["code"] = e.code
            result.data["next"] = f"deck-builder explain {e.code}"
        return result
    except Exception as e:
        traceback.print_exc()
        result = Result(command=args.command, ok=False, exit_code=EXIT_ENV)
        result.data["error"] = (f"internal error in deck-builder: {type(e).__name__}: {e}. This is a bug; "
                                "report it with the command and `deck-builder --version`.")
        return result


def unsupported_platform() -> str | None:
    """Why deck-builder can't run here, or None. It supports macOS and Linux: rendering drives LibreOffice or
    PowerPoint for Mac and poppler's command-line tools, and the skills link with symlinks. A remote install
    runs no install script, so the refusal is made here, at startup."""
    if sys.platform in ("darwin", "linux"):
        return None
    return (f"error: deck-builder supports macOS and Linux, not {sys.platform}: rendering needs LibreOffice or "
            "PowerPoint for Mac with poppler, and `skills install` links files with symlinks. On Windows, run it "
            "under WSL (Windows Subsystem for Linux).")


def main(argv: list[str] | None = None) -> int:
    refusal = unsupported_platform()
    if refusal:
        print(refusal, file=sys.stderr)
        return EXIT_ENV
    try:
        ap, handlers = build_parser()
    except ModuleNotFoundError as e:  # updated the code, but didn't reinstall the tool
        package = (e.name or "a required").split(".")[0]
        print(f"error: this install of deck-builder is missing the {package!r} package, which this version of the "
              "code needs. Reinstall the release with its constraints, as the README's Updating section shows "
              "(`uv tool install --reinstall git+<repo>@v<version> -c <that tag's constraints.txt>`), or run "
              "`uv sync` when you run it with `uv run` in a clone.",
              file=sys.stderr)
        return EXIT_ENV
    args = ap.parse_args(argv)
    if not args.command:
        ap.print_help()
        return EXIT_ENV
    if args.command == "mcp":
        from deck_builder import mcp

        return mcp.serve(args.config)
    as_json = bool(getattr(args, "json", False))
    result = run(handlers[args.command], args)
    if "error" in result.data and not as_json:
        code = result.data.get("code")
        print(f"error{' ' + code if code else ''}: {result.data['error']}", file=sys.stderr)
        if code:
            print(f"for the fix: deck-builder explain {code}", file=sys.stderr)
    emit(result, as_json)
    return result.exit_code
