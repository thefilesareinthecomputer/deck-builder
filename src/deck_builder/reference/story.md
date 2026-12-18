# Storytelling: the arc, the pacing and the visual form of a deck

How a set of points becomes a deck an audience follows and remembers: the order, the one point per slide,
the visual form each slide takes, and the pacing between slides. The `deck-storyteller-agent` applies these
rules and writes them down as a storyboard; the builder writes the deck from that storyboard, and the
validator checks the deck against it. `docs design` has the layout rules these build on.

## The storyboard

`storyboard.md` sits in the deck folder. A header names the audience, the goal, the arc, the tone and the
slide count; then one frame per slide, in order:

```markdown
## 4. Capping each week at three times the median removed the spike
beat: resolution
part: 2 of 3, The fix
layout: code
focus: lines 4-5
emphasis: "three times the median"
visual: none
after: a close-up on the cause, after the establishing chart of weekly sales
notes: Lines 4 and 5 cap each week at three times the median, which removes the week-12 spike in the weekly sales chart. Source: forecast/clean.py.
```

| Key | What it holds |
|---|---|
| heading | The slide's number and title: one sentence that states the point |
| `beat` | The slide's job in the arc: setup, complication, turn, evidence, resolution or call to action |
| `part` | For a deck in parts: which part, and its name (see "Map and parts") |
| `layout` | A layout from `brand show` |
| `focus` | The one thing the eye lands on first: a number, a phrase, an image, a chart's key bar, highlighted lines |
| `emphasis` | The phrase to bold, at most one per field, or `none` |
| `visual` | `none`, `icon brand:icon/<id>`, `chart <type>: <the comparison>`, or `image: <what it must show, and why>` |
| `motion` | `none`, or `fade <field>` or `fade slots`: the parts appear one click at a time (`build:` in deck.md) |
| `after` | How the slide follows the previous one (the transitions below) |
| `notes` | What the presenter says, and the source of every number on the slide |

A title over its budget may become a shorter full sentence, or move to a layout with a bigger title budget;
the builder never drops its verb or changes its claim. The `notes` are the presenter's script and end with a
`Source:` line naming a document the audience could open, never `outline.md` or a storyboard, since the notes
ship inside the .pptx (`docs voice`). An image cue names a picture the user supplies; nothing is downloaded
or generated.

## The title spine

Before writing body copy, state the audience, the decision and what evidence could change it.
Draft the Markdown headings together with their `layout:` lines. For each, name the evidence,
what it means and why the next slide follows. Keep these planning notes out of slide text.

Read the headings aloud without the body. Lead with the answer when it is known. If removing a
slide leaves the reasoning intact, combine it or move its detail to notes. If two titles need
a spoken explanation to connect them, supply the missing premise from the sources or narrow the claim.
Compare the final order with `check <deck> --spine` when useful. This view reports source-note
presence only. The author checks what the source actually supports.

## Which numbers earn space

Ask what action, comparison or risk changes if the number changes. A count without stakes belongs
in notes. Name the period, baseline, units and denominator where needed. For rates, check whether
the difference is in percent or percentage points. Keep the original population and time window.
Use a chart for a pattern, a table for lookup, a single large number for a decision threshold.

Fictional example. A dispatch team must decide whether to extend a pilot. Its goal is 95% on time.
The pilot delivered 92 of 100 orders on time in May, up from 84 of 100 in April.

| Slide heading | Layout | What earns its place |
|---|---|---|
| May deliveries improved but missed the 95% goal | chart | Compare both months with the target. |
| Three more on-time orders would have met the goal | big-number | Use `## 3` with the denominator and implication in the caption. Keep this slide only if staffing depends on the gap. |
| We need the reasons for the eight late orders before expanding | statement | The data supports an investigation. It cannot establish a cause. |

Do not copy the example's numbers into a real deck.

## Choosing the arc

| Goal | Arc |
|---|---|
| Recommend a decision | Situation, complication, resolution: what is true, what changed or broke, what to do |
| Win support for a change | What is, then what could be, alternating, ending on the call to action |
| Report results | The headline result first, then the evidence by section, then what's next |
| Explain how something works | An establishing view, then each part close up, then the whole again |
| Teach | One idea per slide, each built on the last, with a worked example before the rule |

## Map and parts

A deck past about 15 slides works best as a map and its parts. An overview slide (an `agenda`, cards or a
process) names three to five parts; each part is a short series of three to six sub-slides; and each series
opens by returning to the map with its own part marked. The audience always knows where they are and how
much is left.

- Every sub-slide of a part shares one kicker, the part's name, so the section label does the wayfinding.
- On the returning map slide, `current: n` marks the part: on an `agenda` (or any list) every other item
  takes the muted color, on `cards-N` every other card's label loses its color, and on `process-N` every
  other chevron takes the muted surface color, so the active part is the one thing in full color.
- Each part ends on its own conclusion, in a takeaway or a `big-number` or `quote` slide, and the closing
  slide states each part as its conclusion.
- A part that needs more than six sub-slides is two parts.

## Pacing from slide to slide

Make each transition do a job. Show the overall result before a breakdown. Keep the same scale and
order across comparable charts. Follow an exception with its consequence and the proposed response.
Use a section break only when the audience needs to change questions. Leave out suspense, invented
conflict, slogans and forced analogies. A repeated layout can help a comparison. Review `LAYOUT_RUN`
for unnecessary repetition.

## One idea per slide

A kicker locates the topic. The title states the claim. The visual supplies evidence. A takeaway
can name the implication when the audience needs it. Omit optional fields that repeat the title.
The most important evidence should remain legible in the contact sheet as a pattern, even when the
individual labels need a full-size view.

## Emphasis and type

Type size is a property of the layout, so emphasis by size goes through the layout:

| To make this stand out | Use |
|---|---|
| One number | `big-number` |
| One sentence: the turn, the conclusion of a part, the ask | `statement`, with its one bold phrase in the primary color |
| A voice from outside the team | `quote` |
| A short phrase inside a field | `**bold**`, one phrase per field, in the primary color on cards and bands |
| The lines of code the slide is about | `{3,5-7}` on the code block |
| Where the slide sits in the deck | `kicker:`, the small label above the title |
| The so-what under the title | `subtitle:` |
| The conclusion of a chart or table | `takeaway:` |

One focal point per slide; every other element is quieter than it. Scale contrast, alignment and white space
do the work that boxes, rules and color would otherwise be added for.

## Picture, icon, chart or nothing

- **A photo** for a place, a product, a person or a moment the audience should see: one per slide, at its
  real aspect ratio, never as decoration.
- **An icon** for parallel ideas (`icon-row`, process steps): one icon set and one color per deck.
- **A chart** for a comparison of values: bars for amounts and shares, a line for change over time. State
  the comparison in the title.
- **Nothing** when one sentence says it: a `big-number` or a short `content` slide.

## Tension from the facts

A deck holds attention by setting up a real question with the data and answering it, in that order. It never
withholds a fact to manufacture suspense or teases what comes next ("the surprising part is", "here's the
catch"): the title states the point, and the order of the slides creates the pull.

## Tone

The storyboard header sets the tone, always within the brand's `voice` rules:

- **`plain`** (the default): professional, direct, no motif.
- **`warm`**: the same rules, with one human example (a customer, a site, a day in the work) that recurs
  across the deck.
- **`bold`**: the same rules, with one recurring visual motif (an image, an icon or a phrase used at the
  start, the turn and the close) and stronger contrast between sparse and dense slides.

No tone changes the writing rules: titles still state the point in plain words, and every number still has a
source.
