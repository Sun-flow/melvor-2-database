# Front-end design tenets

Rules for growing the explorer's web pages. Change one when a real page shows it is
wrong, and record the change here.

## Where these come from

The base is the front-end work in your 4Geeks projects, read on 30 November 2026:

| Short name | Repository | Main files read |
|---|---|---|
| **TrackFlow** | TrackFlow-Company-Overhaul | `uis/AGENTS.md`, `docs/decisions.md`, milestone 1 plan and definition of done, website source |
| **Dashboard** | tailwind-dashboard | `resources/design-spec.md`, `resources/decisions.md`, `.agents/rules/` |
| **Finance** | ai-eng-financial-dashboard-context-project | `.agents/rules/` |
| **AgentHub** | AgentHub-Dashboard | `context/decisions/`, definition of done |
| **Cinema** | Cinema-Seat-Manager | `memory-bank/decisions.md` |

Only four areas were taken: design, coding practices, accessibility and responsive
design. Rules about workflow, required tools, test kits and how documents are kept were
left out on purpose, as were rules that only make sense with Tailwind, React or
TypeScript.

Each tenet is marked:

- **Yours**: a rule or recorded decision from one of those projects. Text in quotation
  marks is your wording.
- **Adapted**: yours, restated because the original names a framework or a different
  kind of page.
- **Mine**: a proposal with no counterpart in your work. There are few of these, and they
  are the first to question.

**Status** says how the explorer stands today: *met*, *partly*, *not yet* or *not
checked*.

## Who the pages are for

Players looking for information about the game.

## 1. Design

### Hierarchy

1. **Summary first, then detail.** The most important thing is at the top left, and a
   reader is oriented in about ten seconds. *Yours (Dashboard spec; "10-second
   orientation" is from its archived design notes). Status: met on item pages; partly on
   skill and monster pages.*
2. **One structure, repeated.** "Every card, every section follows the same structural
   pattern. Once you learn one, you've learned all of them." *Yours (Dashboard, archived
   notes). Status: met for Acquisition and Uses; not yet for bonuses.*
3. **Group by what the player does.** Sections are activities (Recipes, Combat, Shop),
   each with the columns that suit it. *Mine, from your requests on this project. Status:
   met.*
4. **No wall of widgets.** Collapse what is rarely needed. *Yours (Dashboard, archived
   notes). Status: met.*
5. **Only the page scrolls.** No component scrolls on its own, except a table that is too
   wide (tenet 34). *Yours (Dashboard). Status: met.*

### Navigation

6. **Text links, not icons.** *Yours (Dashboard). Status: met.*
7. **The current place is marked** in navigation, with `aria-current`. *Yours
   (Dashboard, TrackFlow). Status: partly; the contents list marks the current section by
   style only.*
8. **Same header on every page.** *Yours (TrackFlow). Status: met.*
9. **After a jump, the target is properly in view on every display.** Nothing fixed
   covers its heading, and it sits at the top of what the reader sees. *Yours, as you
   reframed it on 30 November 2026; the Dashboard spec's fixed scroll margin is one way
   to do it. Status: not checked.*
10. **Everything named is a link.** A skill, item, monster, zone, quest, purchase or
    currency shown anywhere links to its page. *Mine, from your request on this project.
    Status: met, except names inside the game's own description text.*

### Colour

11. **Colour is functional first.** One table says which colour pair serves which role
    (page, surface, heading, body, muted, divider, table header, hover row, focus ring,
    active link): "Use these pairs and nothing else for these roles." *Yours (Dashboard
    spec). Status: partly; the tokens exist, the role table does not.*
12. **Colours have assigned meanings.** "Green and red are reserved for direction";
    amber is for medium severity; ordered steps share one hue, darkest for the furthest
    step. *Yours (Dashboard spec). Status: not checked against the explorer's use of
    green, red and amber.*
13. **State is never shown by colour alone.** A direction has an arrow and a label; a
    warning has a marker and a text name. *Yours (Dashboard trend badge and alert marker;
    TrackFlow error styling). Status: partly.*
14. **The saved theme wins.** A toggle switches light and dark, the choice is saved, and
    it is applied before the first paint. With no saved choice the page is dark. Contrast
    holds in both. *Yours (Dashboard decision). Status: not yet. The explorer follows the
    system setting and has no toggle.*

### Type and numbers

15. **A short, named set of text styles.** Every piece of text uses one of them; nobody
    invents a size or weight for one element. The Dashboard spec calls this a type scale
    and has five (page title, section heading, card label, key value, body). The
    explorer's own set is still to be chosen. *Adapted (Dashboard spec, section 4).
    Status: not yet; the explorer's sizes were never counted or named.*
16. **Numbers are formatted for people.** Thousands separators; percentages to a fixed
    precision; "A value that doesn't apply... shows a muted `—`". *Yours (Dashboard
    spec). Status: met, except the dash is not used consistently.*
17. **Small values keep enough precision not to read as zero.** *Yours (Dashboard spec).
    Status: met; chances below 10% keep two significant figures.*
18. **Small, recombinable pieces instead of repeated code.** A function does one
    discrete thing, components are built from those pieces, and anything a shared
    function could serve is never written twice. *Yours, as you reframed it on 30
    November 2026 (TrackFlow's shared rounding helper is one case). Status: partly; the
    rounding rule is shared in wording but written once in Python and once in
    JavaScript.*
19. **Numeric columns are right-aligned with tabular figures.** *Yours (Dashboard spec).
    Status: not checked.*

### Tables and charts

20. **Show it as a picture where one helps, with the exact number on the label.**
    *Yours (Dashboard notes). Status: partly; the relationship graph only.*
21. **Bars are linear, never log-scaled,** and a non-zero value is always visible. *Yours
    (Dashboard spec). Status: met for chances and levels (95 to 97).*
22. **A chosen scale or threshold carries a note saying so.** *Yours (Dashboard spec).
    Status: met for chance estimates, which state how they were worked out, and level bars,
    whose cap note names the cap and its source.*
23. **A problem is flagged beside the row it concerns** as well as in any list of
    problems. *Yours (Dashboard spec). Status: partly; Data quality lists them, rows
    mostly do not.*
24. **A table that would be mostly empty is the wrong form.** Use a list or a chart
    instead. *Yours (Dashboard decision). Status: not checked.*

### States

25. **Every state is designed: loading, error, empty and success.** "Error messages must
    be user-friendly and actionable, not technical. Empty states should explain *why*
    there's no data when possible." *Yours (Finance rule 3). Status: partly; unknown
    acquisition says so, loading and error states are bare.*
26. **Bad data never crashes a page.** It is shown with a warning beside it, or refused
    with a clear reason. *Yours (TrackFlow notes). Status: partly.*
27. **A finished or unavailable thing keeps its place.** It dims where it is and says
    why. *Yours (AgentHub decisions). Status: met for things not reachable in the game.*

## 2. Responsive design

28. **Mobile first.** "Everything must be readable and usable on a 375px-wide viewport
    before adding wider breakpoints." Unprefixed styles are the phone layout; wider
    layouts add to it with `min-width` queries, never `max-width`. *Yours (Dashboard,
    TrackFlow). Status: not yet. The CSS is desktop-first.*
29. **Three steps only: base, 768px and 1024px.** In script, the same values in rem.
    *Yours (Dashboard spec). Status: not yet; 600, 1000, 1149 and 1150 are in use.*
30. **No sideways page scroll at any width from 375px up.** *Yours (Dashboard spec).
    Status: met at 450px and 900px; 375px not checked.*
31. **The same component at every width.** Only the number of columns and the spacing
    change. *Yours (Dashboard, archived layout rule). Status: met.*
32. **Grid for the page, flex inside components.** A card left alone on the last row
    spans the full width. *Yours (Dashboard spec). Status: not checked.*
33. **Spacing from a short scale in rem:** 1rem and 1.5rem for padding and gaps, 2rem
    between blocks, stepping up at the wider breakpoints. No pixel sizes. *Adapted
    (Dashboard spec). Status: mostly rem; two px font sizes remain.*
34. **A wide table gets the form that reads best on a small screen.** Sideways scroll
    is one option, not the rule: fewer columns, stacked rows or a list may serve better,
    and the choice is made per table. Where a region does scroll sideways, it can take
    keyboard focus, is named by its caption, and shows a "Scroll sideways" hint. *Yours,
    as you widened it on 30 November 2026; the scrolling region is the Dashboard and
    TrackFlow pattern. Status: partly; tables scroll in their own box, which is not
    focusable or named and has no hint. Other forms not tried.*
35. **Navigation survives every width.** Below 768px a 44px menu button opens it: the
    button says whether it is open, Escape closes it, following a link closes it, and
    growing past the breakpoint resets it. *Yours (TrackFlow). Status: not yet. The
    contents list disappears below 1150px.*
36. **Interactive elements are at least 44 × 44px.** *Yours (Dashboard spec). Status: not
    yet; the "?" and "▸" buttons are small.*
37. **Anything hidden on small screens is written down** as an open item. *Yours
    (TrackFlow future-work log). Status: see "Open items" below.*

## 3. Accessibility

Target: WCAG AA. *Yours (TrackFlow, Dashboard). TrackFlow's check runs the WCAG 2.1 A
and AA rules.*

### Semantic HTML

Your list from TrackFlow's `uis/AGENTS.md`, word for word:

38. "Use semantic elements: `<header>`, `<nav>`, `<main>`, `<section>`, `<article>`,
    `<aside>`, `<footer>` over generic `<div>`/`<span>`."
39. "Use `<h1>`–`<h6>` for headings in logical hierarchy (one `<h1>` per page)."
40. "Use `<ul>` / `<ol>` for lists, `<button>` for actions, `<a>` for navigation links."
41. "Use `<figure>` + `<figcaption>` for images with captions."
42. "No `<div>`-only page structure."

*Status for 38 to 42: mostly met; not audited element by element.*

These are not dated. Semantic elements are the current HTML standard, they are what
screen readers and browsers rely on, and they apply unchanged whatever builds the page:
a component framework still ends up writing `<nav>`, `<button>` and headings. They stay.

### Accessibility rules

Also word for word from the same file:

43. "Use `aria-label` on interactive elements that have no visible text."
44. "Every `<img>` has descriptive `alt` text; use `alt=\"\"` for decorative images."
45. "Decorative SVGs, icons and emoji get `aria-hidden=\"true\"`."
46. "Every form field has a `<label>`; error messages are tied to their field with
    `aria-describedby` and announced (for example with `aria-live`)."
47. "Keep the natural focus order; use `tabindex` only when necessary."
48. "Every interactive element has a visible focus indicator. Never use `outline-none`
    on its own." Yours is a 2px outline with a 2px offset.
49. "Respect reduced motion" on anything that animates, including scrolling that script
    starts.
50. "Text meets WCAG AA contrast (4.5:1) in every theme the UI ships."

*Status: 43 partly (names exist, some are vague); 44 and 45 not checked; 46 partly (the
search box); 47 met; 48 met; 49 partly (the contents list's smooth scroll ignores the
setting); 50 not measured.*

### From your specs and decisions

51. **A skip link to the main content** is the first thing on the page. *Yours
    (Dashboard spec, TrackFlow). Status: met.*
52. **Landmarks and sections are named**: `nav` with a label, each `section` labelled by
    its heading, each table with a caption and `th scope`. *Yours (Dashboard spec,
    TrackFlow). Status: partly.*
53. **Focus goes somewhere sensible.** When something closes, focus returns to the
    control that opened it. After an action, focus moves to its result. *Yours (TrackFlow
    plan). Status: partly.*
54. **Escape closes the innermost open thing.** *Yours (TrackFlow menu and dialog,
    Cinema). Status: met for the search dropdown; not yet for expanded rows.*
55. **Changes are announced.** A result that appears after an action is in a polite
    live region. *Yours (TrackFlow, Cinema). Status: partly.*
56. **An accessible name says what the visible text does not,** and changes with state
    ("Open main menu", "Close main menu"). No two controls on a page share a name.
    *Yours (TrackFlow, Dashboard); the last sentence is mine. Status: partly.*
57. **A link that opens a new tab says so in its text.** *Yours (TrackFlow plan). Status:
    not checked.*
58. **Say what was not checked.** "Checked in the DOM; not tried with a real screen
    reader." *Yours (TrackFlow definition of done). Status: met in reports so far.*

## 4. Coding practices

59. **Components are built by functions, never hand-copied.** The point is that a
    component can be reproduced reliably and development stays quick. It does not limit
    variety: a component can have variants, and different things can be different
    components. *Yours (Dashboard spec), as you clarified it on 30 November 2026. Status:
    mostly met.*
60. **Renderers render; the data side computes.** Totals, estimates and wording are worked
    out before the page gets them, so there is one place to keep right. *Yours (Dashboard
    core rules). Status: met; categories, columns and labels come from `m2db/labels.py`.*
61. **Nothing derivable is hardcoded.** "Values that are derivable from data must not be
    hardcoded." Where one must be, a comment says why. *Yours (Finance rule 20). Status:
    mostly met.*
62. **One source of truth.** "When a value would be written in two places, derive one
    from the other." *Yours (TrackFlow notes). Status: partly; the rounding rule is
    written once in Python and once in JavaScript.*
63. **Logic is pure functions with no DOM; a separate file wires it to the page.** One
    script per concern. *Yours (TrackFlow website, Finance rules 4 and 7). Status: not
    yet. `web/app.js` is one file of about 1,900 lines.*
64. **Each function has a single responsibility;** a repeated task gets a function.
    *Yours (TrackFlow guidelines). Status: partly.*
65. **Empty cases are handled:** empty lists, things not found, missing values. *Yours
    (TrackFlow guidelines). Status: mostly met.*
66. **No dead code.** *Yours (Finance rule 19). Status: not audited; `labels.WAYS` is a
    leftover alias.*
67. **Names say exactly what they identify.** "Accuracy wins over a familiar term."
    Files are lowercase kebab-case. *Yours (TrackFlow notes, Finance rule 5). Status:
    partly; the helper `h()` and a few one-letter names remain.*
68. **Text is set as text, never as HTML.** *Yours (TrackFlow). Status: met.*
69. **Colours and spacing are named custom properties on `:root`,** grouped by purpose.
    No raw values outside that block. *Yours (TrackFlow, html-tailwindcss-project).
    Status: mostly met.*
70. **A hand-written exception carries a comment saying why.** Inline styles only for
    values that come from data. *Yours (TrackFlow plan, Dashboard spec). Status: not
    audited.*
71. **Hidden elements use the `hidden` attribute.** *Yours (TrackFlow plan). Status: not
    audited.*
72. **One natural language for all user-facing text, and a real page title.** *Yours
    (Finance rules 18 and 20). Status: met.*
73. **Comments only where the logic needs explaining.** *Yours (TrackFlow guidelines).
    Status: met.*

## 5. Done for any visual change

Your list from the Dashboard spec, with TrackFlow's additions:

74. The page loads with no console errors.
75. It looks right at **375, 768, 1024 and 1440px, in both themes**.
76. No sideways page scroll at those widths.
77. Contrast meets AA in both themes, and keyboard focus is visible.
78. Every page is tabbed through with the keyboard.
79. Every number shown comes from the data.

*Status: not yet as a routine. Checks so far were at other widths, in dark only, and
mostly by reading page text.*

80. **Real clicks, not scripted ones.** A scripted click hid the contents-list bug.
    *Mine, learned on this project. Status: met from now on.*

## 6. Specific to this explorer

These have no counterpart in your other work. All are mine unless marked.

81. **Technical detail is one switch away, never in the way.** Ids, file paths and raw
    data live in Data view. *Status: met.*
82. **Say what is known, derived or unknown.** A derived value says how; a missing one
    says so. No guesses. *Yours (the sourcing rule; TrackFlow's "Invent no facts").
    Status: met.*
83. **What the explorer writes is marked as the explorer's** wherever it could pass for
    the game's own text. *Status: met.*
84. **One term per thing.** *Category* for a group of sources, *source* for one row,
    *monster* not enemy. A skill's name is never reused: the category is "Recipes"
    because "Crafting" is a skill. *Yours in principle (Dashboard: "Revenue" means one
    thing). Status: met.*
85. **Labels, not sentences.** Headings and column headers are short nouns. *From your
    request on this project. Status: met.*
86. **Quantities are "× N" in labels and tables,** with "× 1" left out. *Status: met.*
87. **A chance states its unit:** per kill, per completion, per open, per action.
    *Status: met.*
88. **Task names follow three patterns:** "Verb object × n", "Noun phrase: n", or a state
    with no count. *Status: met.*
89. **Player text has no database words.** *Status: met.*
90. **The site has a voice.** Informal, American, in the dialect of online gaming.
    Running text is mostly lower case, with capitals used for Emphasis. Personal voice
    and quirks are welcome; the writing does not need to be perfect. Names from the game
    keep the game's own spelling and capitals. *Yours (your comment of 30 November 2026).
    Status: not yet. The pages are written in formal British English in sentence case.*
91. **Docs that quote numbers or page text are rechecked after every build.** *Status:
    met at the last build.*

## 7. Drawing requirements and other conditions

How a requirement, a goal or another condition is drawn (`docs/display-methods.md` lists each
kind's drawing). Those marked *Yours (display methods)* are the owner's guidelines of 3 and 4
December 2026; those marked *Mine* are candidates for the owner to confirm.

92. **Say the requirement, not how to meet it.** A requirement is a compact pill that names what
    is needed; no explanation of how to unlock it. *Yours (display methods). Status: met.*
93. **From the data, never from words.** Every pill is built from a structured field. Where the
    data only has words, the line is listed in `backend-notes.md` for the backend to give it
    structure. *Yours (display methods). Status: met.*
94. **A pill is `[ lead : chips ]`.** The lead is a symbol for the kind of condition, or a word
    where an action says it better (equip, kill, find), then any picture that qualifies it; the
    chips are the things it names, each a picture and name linking to its page. A symbol has a
    word for screen readers; a picture is decoration. *Yours (display methods). Status: met.*
95. **Bars only where the scale is real:** chances (0 to 100%) and levels (0 to the cap). Never
    against "the largest in this table". *Yours (display methods). Status: met.*
96. **A level pill is the picture, a bar from 0 to the level's cap and the level, with no visible
    name; the name is the link's title and is read by screen readers ("Smithing level 55 of 99"),
    and shows only where there is no picture. A note names the cap and its source.** *Yours
    (display methods, 4 December 2026) for the pill.* The
    skill level cap is the owner's figure, not the game's data, and the note says so. *Mine.
    Status: met.*
97. **A bar's fill is never under 2px above zero, and the exact figure sits beside it.** Builds
    on 21. *Mine. Status: met.*
98. **Several conditions stack, one pill per line;** "and" is left unsaid. *Yours (display
    methods). Status: met.*
99. **A count is `× N` on the thing it counts,** left out when it is 1. *Yours (display methods),
    with 86. Status: met.*
100. **Alternatives of one kind share a pill:** `[ equip : A or B ]`; a thing every alternative
    names is said once. *Yours (display methods). Status: met.*
101. **An "or" is always written as a word, and always with its partner.** A row whose partner
    the table leaves out draws the partner from the data; a row the data flags "or" with nothing
    before it gets no "or", and Data view shows the flag. *Mine. Status: met.*
102. **A kind with no drawing shows its words; nothing is dropped.** *Mine. Status: met.*
103. **One component draws requirements everywhere.** Tables, lists, quest steps and guild tasks
    all draw through `Req.astro`; member lists, the shop, comparisons and Global unlocks get each
    level as requirement data (`req`), and so does an item's source table. *Mine. Status: met.*
104. **The frontend draws from relation metadata and holds no per-type rules.** A kind's shape is
    its relation's `display` in the backend, and so are the words around it ("or", "through",
    the icons' words). *Mine. Status: met.*
105. **A new look redefines colour roles, never individual components.** *Mine. Status: met: the
    site has one design and one stylesheet.*
106. **Keep the data's own labels** for columns and headings; pills replace sentences inside
    cells, not the table's structure. *Yours (display methods). Status: met.*
107. **An empty cell is left blank or shows a muted dash; a thing with no requirement shows a muted
    dash, with "No requirement" for screen readers.** *Yours (display methods, 4 December 2026).
    Status: met.*
108. **Tables use pills; a thing's own page may explain in sentences.** Pills matter most where a
    table repeats a kind of fact row after row. On a guild task's, quest's or item's own page, a
    plain sentence built by the backend from the same data can sit beside or in place of the
    pill. *Yours (4 December 2026). Status: met for a guild task's goals (sentences on its own
    page, pills in the skill page's task table).*

## Open items

The statuses beside each tenet above describe the old pages in `web/`. The new site in
`site/` (Astro, TypeScript, Tailwind) was built to these tenets and replaces them. What is
settled there, and what is still open:

Settled on the new site:

- One design: the near-black, monospace one first built as the "frontend overhaul" test. Its
  colour roles are the only ones; each states its contrast in `site/src/styles/global.css` (11,
  50, 105). Figures, pills and labels are monospace, running text (sentences) in the
  proportional face at 1rem on a phone; tables keep their row numbers except nested tables; a
  heading's count reads "Title. Count". Approved by the owner, 5 December 2026; set in one place
  at the top of that file.

- Mobile-first CSS on the 768 and 1024 breakpoints (28, 29).
- Tables are stacked cards on a phone and ordinary tables from 768px (34).
- The contents list is a tap-open box on narrow screens and a sidebar from 1024px (35).
- A theme toggle with a saved choice, dark by default (14).
- Contrast measured in both themes: the weakest text pair is 4.8 to 1, the light theme's missing-or-unknown colour on its own tint over a raised row (50).
- Scripts split by concern: rules in `table-tools.ts`, `search-rank.ts` and
  `graph-layout.ts`; wiring in `page.ts`, `search-box.ts`, `graph-view.ts` and
  `skill-graph.ts` (63).
- The header's links fold behind a Menu button on a phone (37).

Still open:

- 44px targets (36) hold on phones and for touch. With a mouse on a wide screen controls
  drop to the old compact size. That bends the letter of 36; your call whether to keep it.
- The graph picture takes over touch inside its box (drag to pan), so a finger that lands
  on it does not scroll the page. Zoom is by the + and − buttons on touch; there is no
  pinch zoom.
- A keyboard walk-through and a screen-reader pass have not been done (38 to 58).
- The per-thing connection graph was not moved over. Data view's "Points to" and "Pointed
  to by" lists carry the same information as text.
- Search looks through names only, not descriptions.
- The voice (90) is not applied. A first pass on 30 November 2026 was undone: it read as
  forced and unprofessional. The pages stay in their original wording until you take it up.
