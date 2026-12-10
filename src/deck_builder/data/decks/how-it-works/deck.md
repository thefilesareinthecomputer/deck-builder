---
spec_version: 1
brand: neutral
title: How deck-builder works
author: deck-builder
date: 2026-12-10
---

## How deck-builder works
layout: title
subtitle: Write slides in markdown or Excel, and get back an editable PowerPoint deck on your brand.

Notes:
This is the example deck that `deck-builder init` puts in every new workspace. It explains the tool, and its source file, `deck.md` in this deck's folder, shows how each of its slides is written. Open the two side by side to learn the format.

## We'll cover three parts
layout: agenda

- You write the content, and the engine does the rest
- Check catches problems before anyone sees them
- Brand kits set the design, and Claude Code builds the deck

## You write the content, and the engine does the rest
layout: section

## Every slide starts as a few lines of text
layout: code
kicker: Writing
subtitle: This is the whole big-number slide in this deck, notes and all.
takeaway: Each heading starts a slide, and the lines under it fill its fields.

```markdown
## 0
layout: big-number
caption: Network calls the engine makes. The same deck builds the same file.

Notes:
The engine never goes online, so a build is the same every time.
Source: the README.
```

Notes:
A `##` heading starts a slide, and its `layout:` line picks one of the brand's layouts. Lines such as `caption:` fill that layout's fields, bullets under the heading go into its body, and everything under `Notes:` becomes the speaker notes. Run `deck-builder docs deck-md` for the full format.
Source: `deck-builder docs deck-md`.

## Four steps take a deck from text to file
layout: process-4
kicker: Writing
step1: Write
text1: You write deck.md, or deck.xlsx in Excel.
step2: Check
text2: Check compares each field with its budget and names every problem.
step3: Build
text3: Build writes an editable PowerPoint file.
step4: Render
text4: Render measures each slide and flags the ones to look at.
takeaway: Running `check --render` does the last three steps.

Notes:
deck.md and deck.xlsx convert back and forth without losing anything. The check names each problem with an issue code, the build writes real text, charts, tables and speaker notes, and the render measures where every word landed. The render needs LibreOffice and poppler, and `deck-builder doctor` says whether they're installed. Flagged slides get a red border on the contact sheet.
Source: the README and `deck-builder check --help`.

## You write words, and the kit sets the look
layout: cards-3
kicker: Writing
label1: Your deck.md
label2: The brand kit
label3: The engine
takeaway: The same deck.md builds in any brand.

### body1
- Titles and bullets
- Chart data and tables
- Image choices
- Speaker notes

### body2
- Fonts and colors
- Layouts and positions
- Field budgets
- Logos and icons

### body3
- Validates each field
- Builds the .pptx
- Renders and measures
- Never goes online

Notes:
The deck names its images and holds no styling at all. The brand kit lives in its own folder under `brands/`, and the engine never goes online. This split is the first principle in the README: content in, design out. Layout, type and color come only from the brand kit, and budgets are never loosened to make content fit.
Source: the Principles section of the README.

## Each layout has its own text budget
layout: chart
kicker: Writing
subtitle: These are the largest text fields of six layouts, in characters.
takeaway: We pick the layout by how much the point needs to say.

```chart
type: bar
number_format: '#,##0'
labels: true
categories: [Big number caption, Icon row text, Comparison column, Two-column list, Image caption, Content list]
series:
  - name: Characters
    values: [97, 166, 184, 288, 360, 441]
```

Notes:
A budget is the most text that fits a field's box at the brand's type size. When a point needs more room than its layout has, we move it to a layout with a bigger budget or split the slide, and we never shrink the type to make it fit. Run `deck-builder brand show neutral` to see every budget.
Source: `deck-builder brand show neutral`.

## Check catches problems before anyone sees them
layout: section

## Five commands cover most of the work
layout: table
kicker: Checking
takeaway: Each of these takes `--json`, and exit code 1 means issues to fix.

| Command | What it does |
|---|---|
| `check <deck> --render` | Checks, then builds, renders and measures the deck |
| `explain <CODE>` | Gives the cause and the fix for an issue code |
| `convert <in> <out>` | Converts between `.md`, `.xlsx` and `.csv` |
| `import <pptx> <out> --brand <slug>` | Turns an existing deck back into `deck.md` |
| `brand show <slug>` | Lists a brand's layouts, fields and budgets |

Notes:
When a slide goes over budget or names a missing layout or image, `check` reports an issue code, and `explain` says how to fix it. Exit code 0 is success, 1 means issues to fix in the content, and 2 is a usage or setup problem. `deck-builder --help` lists every command.
Source: `deck-builder --help` and the Commands section of the README.

## 0
layout: big-number
caption: Network calls the engine makes. The same deck builds the same file.

Notes:
The engine never goes online, so a build is the same every time.
Source: the README.

## Brand kits set the design, and Claude Code builds the deck
layout: section

## One line changes the whole design
layout: image
kicker: Brands
fit: contain

### image
![The same chart slide built in three dark brand kits and fanned out on a dark panel: white and gray at the back, teal in the middle and blue in front, each with its own title, column chart and takeaway band.](assets/brands.png)

### caption
Change the deck's `brand:` line, and the same content builds in a different kit.

Notes:
These are three of the demo brands in deck-builder's tests, each built from the same chart slide. Passing `--brand <slug>` to `check` or `build` does the same without editing the deck. Make your own kit from your colors, fonts and logo with `deck-builder brand init`, or adopt your team's template with `deck-builder brand adopt`.
Source: the Brands section of the README.

## Claude Code builds the deck with you
layout: icon-row
kicker: Claude Code
icon1: brand:icon/people
text1: On a larger deck, the agents agree the storyline with you before writing slides.
icon2: brand:icon/check
text2: A builder agent writes, checks and fixes the deck through the engine.
icon3: brand:icon/star
text3: A validator agent proofreads the rendered deck before you see it.

Notes:
The agents can't run shell commands. They reach the engine only through its MCP server, whose tools stay inside the workspace. To start, ask Claude Code something like "make a deck from these notes".
Source: the Claude Code section of the README.

## The deck holds the content, and the brand kit holds the design.
layout: statement
caption: The README calls this content in, design out. Layout, type and color come only from the kit.

Notes:
Decks hold text, data and image references, and the brand kit holds everything about how they look.
Source: the Principles section of the README.

## Now write your own deck
layout: closing
subtitle: Copy this folder, edit its `deck.md`, then run `check --render` on it.

Notes:
`deck-builder docs` lists the reference topics, and `deck-builder docs workflow` walks through the build step by step. With Claude Code, ask for a deck from your notes and the agents take it from there.
Source: `deck-builder docs`.
