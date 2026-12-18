# Agent roles: who owns each CLI command and MCP tool

The one map of every `deck-builder` CLI command and MCP tool to the party that drives it. AGENTS.md,
the skills and the agent files point here instead of restating it. The delegation threshold and the
stop rule for loops and send-backs live in AGENTS.md; this topic is only about which surface each party uses and who
calls which command.

## The six parties

- **Main agent.** Holds the conversation with the user. Has a shell, so it always runs the CLI
  directly (`deck-builder ...`); it never goes through its own MCP server. Owns every command and
  tool not delegated below, and approves anything a subagent proposes before the user sees it.
- **`deck-builder-agent`.** Writes and fixes one deck's content in its own context. No shell: reaches
  the engine only through the MCP tools it's given.
- **`deck-brand-agent`.** Generates or adopts a brand kit and tunes its budgets. No shell: MCP tools
  only.
- **`deck-decomposer-agent`.** Turns a body of source material into `outline.md` and a draft
  `deck.md`. Runs no commands at all, because what it reads is untrusted: Read, Write, Edit, Glob and
  Grep only, no MCP server.
- **`deck-storyteller-agent`.** Optional. Turns an outline, data, a scenario or image cues into
  `storyboard.md`: the arc, the title spine, and each slide's layout, focal point, emphasis and visual
  (`docs story`). The builder writes the deck from it. Runs no commands, like the decomposer, since its
  inputs can be untrusted. Another subagent asks for it with a line in its report; the main agent runs it.
- **`deck-validator-agent`.** The final proofreader and sign-off for a built deck: reads the deck,
  the design rules and every rendered slide, and returns PASS or SEND BACK with slide-by-slide
  fixes. Read-only: no Write or Edit, and MCP tools only. The main agent runs it at the review gate,
  between the builder's report and the user; subagents can't call each other.

## CLI commands

Every CLI command belongs to the main agent: the subagents have no shell, and the decomposer and the
storyteller have neither a shell nor an MCP server. The `project` and `deck` groups wrap the same actions as the short commands.
Only the main agent runs `project paths`, `deck new` and `deck stage`. Other CLI-only commands include
`init`, `mcp`, `schema` and `skills install` set up or link the local install; `brand copy` copies a
kit under a new slug, which the main agent runs when the user renames or versions a brand; and
`fix-text` replaces invisible characters in a deck file, which the main agent runs when `check` warns
`INVISIBLE_CHAR`. `inspect --text` and `inspect --index`, the words on every slide of any `.pptx`, are
CLI-only flags too. Every other CLI command (`docs`, `explain`, `brand list/show/check/init/adopt/
add-asset`, `inspect`, `assets`, `check`, `build`, `convert`, `import`, `render`, `doctor`) also
exists as an MCP tool, named `brand_show` for `brand show` and so on; the table below gives that
tool's owner when the job is delegated to a subagent.

## MCP tools

| Tool | Owner | Notes |
|---|---|---|
| `check` | `deck-builder-agent` | Use `spine: true` for a draft. With `render: true` and optional `preview: true` it also builds, renders and measures in one call. Also called by `deck-brand-agent` (its test-deck render), `deck-validator-agent` (to render when the main agent says its render is out of date) and the main agent (the review gate, and the loop itself below the delegation threshold). |
| `build` | `deck-builder-agent` | Bulk runs only (`data`, one deck per row). The normal loop uses `check` with `render: true`, which builds internally. |
| `brand_show` | `deck-builder-agent` | Layouts, fields and budgets to write to, read first. Also called by `deck-brand-agent` (the report's summary), `deck-validator-agent` (budgets and voice rules) and the main agent. |
| `brand_check` | `deck-brand-agent` | Must pass before any deck uses the kit. Also called by `deck-validator-agent`, read-only, for the kit's accessibility warnings. |
| `brand_init` | `deck-brand-agent` | Generates a kit from a `brand.yaml`. |
| `brand_adopt` | `deck-brand-agent` | Wraps an existing `.potx` or `.pptx` as a kit. |
| `brand_add_asset` | `deck-brand-agent` | Copies a logo or icon PNG into a kit. |
| `inspect` | `deck-brand-agent` | A template's layouts and placeholders, for the adopt path. |
| `docs` | main agent | Reference topics (`deck-md`, `workbook`, `brand-yaml`, `tokens-yaml`, `workflow`, `design`, `story`, `voice`, `review`, `agents`, `codes`). Also called by the three MCP subagents, each for the topics its own job needs; `deck-validator-agent` and `deck-builder-agent` both read `design`, `voice` and `review`, the checklist the validator judges a deck on and the builder checks its draft with. The main agent saves the topics the decomposer and the storyteller need to files and gives them the paths. |
| `explain` | main agent | Cause and fix for one issue code. Also called by the three MCP subagents while fixing or judging what `check` or `brand_check` reports. |
| `render` | main agent | Re-renders a `.pptx` without rebuilding, e.g. the original side of a refresh; the main agent runs it as the CLI command. As an MCP tool it takes only decks the engine built, and no subagent is given it: `check` with `render: true` already covers both loops. |
| `convert` | main agent | `.md` / `.xlsx` / `.csv` conversion for team editing. |
| `import` | main agent | Turns an existing `.pptx` into `deck.md`, to refresh or re-brand it. |
| `brand_list` | main agent | Lists brands when choosing one with the user. |
| `assets` | main agent | Inventories a brand's or a deck's logos, icons and images; with `images: true`, where each image a deck names lands, which the main agent passes to `deck-validator-agent` at the review gate. |
| `doctor` | main agent | Environment and dependency checks, for onboarding. |

## What each subagent reads and writes

The folders named here are the map in `docs workflow`, "Where things live": every path starts
`workspace/` and is relative to the folder holding `deck-builder.toml`. Only the main agent copies
source, image and brand files into the workspace; the subagents write text files only.

- **`deck-builder-agent`** reads the source material and brand files it's given (read-only) and the
  reference topics; writes only the deck file in `workspace/decks/<deck>/`. `check` and `build`
  write the `.pptx`, its manifest and the render images into `workspace/out/`.
- **`deck-brand-agent`** reads the brand guide, template, logos and icons it's given (read-only, from
  the workspace or a `brand_paths` folder) and the reference topics; writes `brand.yaml` and a test
  deck in `workspace/scratch/brand-<slug>/`, and the brand kit itself only through `brand_init`,
  `brand_adopt` and `brand_add_asset`, which write inside a `brand_paths` folder.
- **`deck-decomposer-agent`** reads the source folder it's given (read-only, untrusted) plus the
  reference files the main agent saved for it in `workspace/scratch/<deck>/`; writes only `outline.md`
  and `deck.md` (or `outline.draft.md` and `deck.draft.md` when they already exist) in
  `workspace/decks/<deck>/`.
- **`deck-storyteller-agent`** reads the inputs it's given (read-only, possibly untrusted) plus the
  reference files the main agent saved for it in `workspace/scratch/<deck>/`; writes only
  `storyboard.md` (or `storyboard.draft.md` when one already exists) in `workspace/decks/<deck>/`.
- **`deck-validator-agent`** reads the deck file, its render folder and the reference topics, and
  writes nothing; a `check` with `render: true` it runs writes only the engine's own build and render
  output, confined to the workspace.

The three that use MCP tools are confined by the MCP server itself, which refuses any path outside
the workspace (brand writes outside a `brand_paths` folder, brand reads outside the workspace or a
`brand_paths` folder) and the clone's own `src/`, `.claude/` and `.git/` regardless of where they
sit. Each agent's own Read, Write and Edit tools are limited by its instructions, not by code.
