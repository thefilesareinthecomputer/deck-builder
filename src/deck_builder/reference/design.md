# Design rules for generated layouts and the decks written on them

The rules `brand init` builds into every generated kit, and the content rules that make a deck read well
on those layouts. The `deck-builder` and `deck-brand` skills read this topic before writing or styling.

## Decide what gets attention

Start with the decision the audience can make. Give the strongest evidence the most space.
Read the thumbnail. The title and the visual should point to the same conclusion. If a logo,
bright panel or unrelated picture wins attention, reduce it or remove it.

- On a cover, name the subject and the decision. Use a section only when the question changes.
- On text slides, keep the claim above its reasons. Move implementation details to notes.
- On a chart, name the comparison and units. Keep comparable scales, order bars deliberately
  and use a single accent for the relevant series. Put exact lookup values in a table.
- On a comparison, align both options against the same criteria in the same order.
- On a diagram, trace the one path that matters. Split branches across slides if the labels
  become a reading task. Include a meaningful description of the relationship in alt text.
- On a closing slide, ask for the action the evidence supports. Include a date only when supplied.

## What the layouts do

- **One title position.** Every content slide puts its title in the same box, top left, bold, so the eye
  finds it without searching.
- **Type sized for how the deck is used.** `generate.mode` picks one of two documents. A `projected`
  deck (the default) is presented to a room: 32 pt titles, 24 pt single-column body, 20 pt for two
  columns and 18 pt tables. Chart labels default to 14 pt and footer text to 10 pt. A `read` deck is sent ahead and read on a screen,
  like a consultancy's leave-behind: 28 pt titles, a 14 pt body set to a 9 in measure (about 90
  characters a line), 13 pt columns, 12 pt tables and chart labels, and text from the top of the body area.
  `generate.type` adjusts any single size.
- **Short content sits at the optical center.** A single-column body is centered in its area, a little
  above the middle of the slide, so three bullets don't hug the top and leave the lower half empty
  (`generate.body_anchor: top` turns this off).
- **Columns get structure.** Comparison columns sit on tinted panels with the heading inside; two-column
  slides get one thin divider. Nothing floats.
- **Tables are quiet.** A dark header row, thin rules between rows, no vertical lines, numeric columns
  right-aligned, and full content width directly under the title. Short tables spread spare height
  across rows after allowing for wrapped cells. Every column is at least as wide as
  its longest word, so no word breaks; the rest of the width follows content length. Five columns of
  short values fit a projected slide; more than that belongs in a read deck or an appendix.
- **Charts are native and quiet.** Bar and column value axes start at zero, and data labels sit on the
  data. Gridlines are hairlines in a faint tint, axis labels and the legend take the muted color, there
  are no tick marks, lines have no markers, and stacked segments are split by a hairline of the
  background. A bar or column chart with labels drops its value axis and gridlines, since each bar
  shows its own number. Horizontal bars list their categories top to bottom in the order written.
- **An optional takeaway.** Content, two-column, chart and table slides take a `takeaway:` field: one
  sentence in a band at the bottom (primary on light kits, surface on dark kits) for the conclusion the slide
  supports. Leave it out and nothing is drawn.
- **One accent.** A short rule in the accent color on title, section, closing and big-number slides, and
  bullets and agenda numbers in the primary color. No other decoration.
- **Brand color in proportion.** Light kits use the primary color for title, section and closing
  backgrounds. Dark kits keep the dark background and use ink for titles. Section labels and rules
  use the accent when it has at least 3:1 contrast, then try primary and finally ink.
- **Structure from shapes (designed set).** `layout_set: designed` adds layouts that draw their own
  structure: cards with colored label bands, process chevrons in a ramp of the primary color, and
  labeled bands. Every content slide gains a section label (`kicker:`) above the title and a
  one-line `subtitle:` under it, and comparison panels gain optional logo slots. **Bold** keywords
  on cards and bands take the primary color. `generate` options give icons a tile, process steps a
  white icon each, and the takeaway a quieter italic style (`docs brand-yaml`).

## Writing a deck that uses them well

- **One idea per slide, stated in the title.** Write the title as a sentence that states the conclusion
  ("Copy paper drove the growth"), not a label ("Volume"). One line is best, two at most. Read in
  order, the titles alone should tell the argument.
- **Vary the layout with the content.** A deck of table after table, or bullet list after bullet list,
  reads as a document. Match each point to the layout that shows it:

  | The point is | Use |
  |---|---|
  | One number that matters | `big-number` |
  | A trend or comparison of values | `chart` |
  | Two options, before and after, now and next | `comparison` or `two-col` |
  | Three parallel actions or ideas | `icon-row` |
  | A place, product or screen | `image` or `image-right` |
  | Two screens or images to compare, or a before and after (full and designed sets) | `image-2` |
  | The one moment, place or product the deck is about (once per deck; full and designed sets) | `image-full` |
  | A voice from outside the team | `quote` |
  | Rows a reader will look up | `table`, six rows or fewer |
  | A short argument | `content`, four bullets or fewer |
  | Two to five parallel options, each with a few points (designed set) | `cards-2` to `cards-5` |
  | Three to six steps in order (designed set) | `process-3` to `process-6` |
  | Two to four themes, each with its points (designed set) | `bands-2` to `bands-4` |
  | The tools or companies a slide is about (designed set) | `logos` |
  | A query, config, command or function (full and designed sets) | `code`, or `code-right` beside bullets |
  | The turn of a story or the ask, as one sentence (full and designed sets) | `statement` |

- **Digestible amounts.** Four bullets or fewer, each two lines at most, and about 40 words on a
  projected slide. Working memory holds about four chunks; the exact limits are convention. Move
  detail to speaker notes; the slide makes the point and the notes hold the evidence. `check` warns
  past these limits (`BULLETS_MANY`, `WORDS_MANY` at 60 words) and on more than three slides in a
  row on one layout (`LAYOUT_RUN`); a read deck skips the text limits. A deck's `density:` (`tight`,
  `standard` or `roomy`) moves the two warnings to 3 bullets and 45 words, or 5 and 80. What fits a
  box is set by its budgets: a field's wrapped lines against its height decide, and a character or
  bullet count past its budget only warns while the lines fit.
- **Notes add, not repeat.** When the deck is presented, don't read the slide aloud: notes that
  repeat the slide word for word make it harder to follow. Reworded points or extra detail help.
- **Read decks: lines of 45 to 90 characters, about 55 as the target.** A projected slide is limited
  by its word count instead.
- **Say what the data means.** On a chart or table slide, put the conclusion in `takeaway:` so the reader
  doesn't have to work it out; use it on the slides that need it, not every slide.
- **Tables earn their place.** Use a table when the reader compares across rows. Cut columns that don't
  serve the point, and turn a two-row table into a sentence or a comparison.
- **Sources in the notes.** Put where each number came from in the slide's `Notes:`, so the slide stays
  clean and the claim stays checkable.
- **Pasted content gets the same treatment.** Text pasted in from documents, chats or other decks still
  goes through the fields of a layout: rewrite it to fit the budget instead of shrinking it to fit.

## Motion

- Slides never transition with an effect. Inside a slide, `build:` fades parts in one click at a time,
  half a second each, so the presenter sets the pace: process steps in order, a list item by item, a
  chart after its question. Use it on a few slides where order is the point; most slides build nothing.

## Writing on slides

`docs voice` has the writing rules: the voice, full sentences, fitting text by choosing the layout first,
slides that stand alone, speaker notes, and the words and cadences that never go on a slide.

## Images, icons and logos

- Use icons for parallel ideas, one style and one color per deck, from the brand's icon set.
- Use vendor and product logos only where the slide is about that product, from the vendor's official
  artwork, unmodified and not recolored, with clear space around it.
- Only the image layouts show a photo or screenshot: `image`, `image-right`, `image-2` (two) and
  `image-full`. On any other layout an image stays in the speaker notes, so choose each slide's layout
  with its images in mind: `check` warns `IMAGE_NO_SLOT` for an image cue the layout can't show, and
  `deck-builder assets --images <deck>` lists where every image lands.
- Use screenshots and photos at their real aspect ratio. A photo is cropped to fill its box: a wide one
  loses its sides, and `check` warns `IMAGE_CROPPED` when a crop takes more than 15% of an image's
  height. Screenshots and diagrams are shown whole (`fit: contain`, the default for a `screenshots/`
  folder or an image cue), so a title or last line is never cut. `fit:` on a slide sets either way.
- Images with transparent pixels (logos, icons) fit inside their box, so a logo is never cut; in a large
  box a fitted logo takes at most 60% of it. Give a logo a transparent background to get the fit. Logo
  slots (comparison panels, the `logos` row) always fit, whatever the image.

## Charts

- Prefer bars and dots: position along a common scale is read most accurately. Show shares of a whole
  as a `bar` chart sorted largest first, not a pie or doughnut: lengths on one scale compare far more
  accurately than angles and areas. The engine still builds pie and doughnut charts, for imported decks.
- Keep a bar or column chart's value axis at zero; a cut axis makes small differences look large.
- Label the data directly where you can, rather than sending the eye to a legend.
- Eight colors at most in one chart. Color is never the only way to tell series apart: label them.
- Make the chart's title state what the data shows, and make sure the data shows it.

## Code

- Show only the lines that make the point: twelve or fewer on a projected slide (`check` warns past that
  with `CODE_LINES_MANY`), and put the full listing in the notes or an appendix.
- Mark the lines the slide is about with `{3,5-7}` and say what they do in the subtitle or takeaway; the
  highlight does the pointing, so the audience reads those lines first.
- Code never wraps, so break long lines where the language allows and keep names short; `check` reports a
  line wider than the panel as `CODE_LONG`. Use `code-right` when the code is short and the slide needs a
  few bullets of explanation; it holds about 40 characters a line on a projected slide.
- Add `lines` when you'll refer to lines by number, and `title=` when the file the code comes from matters.
- Code sits on a quiet panel that fits it, in the brand's code font at the code size (18 pt projected,
  12 pt read). Keywords are bold and comments italic, and every token color keeps 4.5:1 against the
  panel and the highlight band, so the code reads from the back of the room and in grayscale.

## Accessibility: contrast, color blindness and legibility

These rules come from a standard, WCAG 2.2 level AA, which is also what accessibility law points to
(US Section 508 cites WCAG 2.0 AA; the 2024 ADA Title II rule and the EU's European Accessibility
Act cite WCAG 2.1 AA). A deck that meets them reads for people with low vision, with color
blindness, or using a screen reader.

- **Contrast (SC 1.4.3, 1.4.11).** Text needs 4.5:1 against its background, or 3:1 at 18 pt and
  above or 14 pt bold; chart series, lines and icons need 3:1. Projectors lose contrast, so treat
  4.5:1 as the floor for body text. `brand check` reports `LOW_CONTRAST` for every pair a generated
  kit uses. `brand init` lightens the card, step and band ramp only as far as white labels keep
  4.5:1, writes a darker shade of the same hue into the chart palette for any brand color under 3:1,
  and gives chart labels white or ink, whichever reads on the bar or slice under them.
- **Color blindness (SC 1.4.1).** About 1 in 12 men can't tell some reds from greens. Color is never
  the only signal: chart series keep a legend or labels (`COLOR_ONLY`), status cells print their word
  beside the dot, and cards and steps have text labels. `brand check` simulates protanopia,
  deuteranopia and tritanopia on the chart colors and reports pairs that look alike
  (`CVD_CONFUSABLE`). The card, step and band ramp varies lightness, which every kind of color vision
  sees.
- **Size.** Nothing under 18 pt on a projected deck and nothing under 12 pt on a read deck; `brand
  check` reports a smaller `generate.type` size as `TYPE_SMALL`. Slide numbers and footers are the
  only smaller text.
- **Alt text (SC 1.1.1).** Every image says what it shows in `![alt](path)` (`MISSING_ALT`); charts
  and tables get alt text from their data, and brand icons are decorative.
- **Titles (SC 2.4.6).** Every slide has a title, and no two match (`TITLE_DUPLICATE`): a screen
  reader lists slides by title.

Everything else in this topic is convention or house style: good defaults, not laws.
