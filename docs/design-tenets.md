# Front-end design tenets

Rules for growing the explorer's web pages. They are a first draft to workshop: change
one when a real page shows it is wrong, and record the change here.

Each tenet says where it comes from:

- **Yours** means it is already written down or practised in one of your other projects.
  The source is named.
- **New** means none of your projects has a standard for it, so this is a proposal.

A survey of your other projects found very little to carry over for accessibility or
responsive design: one hand-written web page (the sxs screen labeler), the UI rules in
mech-game, and the shared `coding-standards.md`. Most of the accessibility and
mobile tenets below are therefore new.

**Status** says how the explorer stands today: *met*, *partly*, or *not yet*.

## Who the pages are for

A player looking something up, often on a phone beside the game, often in a hurry. Every
tenet serves that: the answer first, readable at any width, usable without a mouse.

## 1. Content

1. **Answer first.** A page opens with the answer in one or two lines; detail follows in
   sections. *New. Status: met on item pages; partly on skill and monster pages.*
2. **Everything named is a link.** A skill, item, monster, zone, quest, purchase or
   currency shown anywhere links to its page. *Yours (your request for this project).
   Status: met, except names inside the game's own description text.*
3. **Group by what the player does.** Sections are activities (Crafting, Combat, Shop),
   each with the columns that suit it, not one generic table. *Yours (this project).
   Status: met for Acquisition and Uses; not yet for bonuses.*
4. **Labels, not sentences.** Short and descriptive. A sentence only where a label
   cannot carry the meaning. *Yours (this project). Status: partly; under review.*
5. **Technical detail is one switch away, never in the way.** Ids, file paths and raw
   data live in Data view. *Yours (this project). Status: met.*
6. **Say what is known, derived or unknown.** A derived value says how; a missing one
   says so. No guesses. *Yours (the sourcing rule). Status: met.*

## 2. Layout and responsive design

7. **Mobile first.** Write the narrow layout as the default and add width with
   `min-width` queries. *New. Status: not yet. The CSS is desktop-first, with
   `max-width` queries added as problems appeared.*
8. **Three breakpoints, named once.** Narrow below 600px, medium from 600px, wide from
   1150px (where the contents list fits beside the page). Defined as custom properties or
   one comment block, and used everywhere. *New. Status: partly; 600, 1000, 1149 and 1150
   are all in use.*
9. **No sideways scrolling of the page, at any width from 320px.** A wide table may
   scroll inside its own box. *New. Status: met at 450px and 900px; 320px not checked.*
10. **A table has a narrow form.** Below 600px a table with more than three columns
    becomes a list of cards: the first column is the title, the rest are labelled
    rows. *New. Status: not yet; tables scroll sideways instead.*
11. **Navigation survives every width.** What is in the header or a sidebar on a wide
    screen is reachable on a narrow one, behind a button if need be. *New. Status: not
    yet. The contents list disappears below 1150px.*
12. **Sizes in rem, spacing from a short scale.** Text respects the reader's browser
    font size. *New; your labeler uses fixed px, and mech-game scales everything from one
    function. Status: mostly rem; two px font sizes remain.*
13. **A text-size setting the reader controls.** Mech-game has one (0.75x to 2x) and
    its rule is that display settings are editable at any time. On the web the browser's
    zoom does this job, so the tenet is: nothing breaks at 200% zoom. *Yours, adapted.
    Status: not checked.*

## 3. Accessibility

Target: WCAG 2.2 level AA. *New; none of your projects names a target.*

14. **Keyboard reaches everything.** Every action works with Tab, Enter, Space, arrow
    keys and Escape. Anything clickable is a real `button` or `a`. *New. Your labeler has
    keyboard shortcuts but its clickable `div`s cannot take focus. Status: partly; not
    walked through by hand.*
15. **Focus is always visible, and goes somewhere sensible.** After a jump or a page
    change, focus lands on the new heading. *New. Status: met for styles; partly for
    focus placement.*
16. **Escape closes the innermost open thing.** A dropdown, then a panel, then nothing.
    *Yours: mech-game's escape-menu spec, and the labeler's review grid. Status: met for
    the search dropdown; not yet for expanded rows.*
17. **Shortcuts are ignored while typing, and listed on the page.** *Yours: the
    labeler. Status: partly; `/` focuses search but is only hinted in the placeholder.*
18. **State is never shown by colour alone.** Add a word, an icon with a text name, or
    a shape. *Yours: mech-game's tech-panel spec (checkmark plus tint) and the labeler
    (dashed outline plus label). Status: partly; the current contents entry and sorted
    column also change weight or carry an arrow.*
19. **Symbols have text.** A button showing only "?", "▸" or "×" has an accessible
    name that says what it does and to what. *New. Status: partly; names exist but some
    are vague.*
20. **Structure is real structure.** One `h1` per page, headings in order, `main`,
    `nav` and `header` landmarks, `th` with scope in tables, and a skip link. *New; the
    labeler has none of these. Status: mostly met.*
21. **Text contrast of at least 4.5 to 1**, 3 to 1 for large text and for the edges of
    controls, in both themes. *New. Status: not measured.*
22. **Touch targets of at least 44 by 44 CSS pixels**, or 24px with clear space around
    them. *New. Status: not yet; the "?" and "▸" buttons are small.*
23. **Motion is optional.** Honour `prefers-reduced-motion`, including scrolling that
    script starts. *New. Status: partly; the CSS rule exists, the contents list's smooth
    scroll ignores it.*
24. **Changes are announced.** Content that loads or changes after a click is in a live
    region or receives focus. *New; the labeler's status line has no live region.
    Status: partly.*
25. **Light and dark both work.** Follow the system setting. *New; your labeler and the
    mech-game mockups are dark only. Status: met in code; light theme not checked by eye.*

## 4. Code

26. **Colours and spacing come from named custom properties** on `:root`: short,
    semantic, one word (`--bg`, `--panel`, `--text`, `--muted`, `--accent`). No raw hex
    outside that block. *Yours: the labeler's token set, which this project's names
    already resemble. Status: mostly met.*
27. **Small files, small functions.** Your `coding-standards.md` asks for functions
    under 50 lines and files of about 300. *Yours. Status: not met. `web/app.js` is one
    file of about 1,900 lines; it should be split by page (items, skills, graph, contents
    list, shared helpers) as native ES modules, which need no build step.*
28. **Clear names, no private abbreviations.** *Yours: coding-standards.md. Status:
    partly; the helper `h()` and a few one-letter names remain.*
29. **Escape everything inserted into the page.** *Yours: the labeler's `esc()`, applied
    there unevenly. Status: met; text goes in through DOM text nodes.*
30. **No outside requests, no build step, no framework.** The explorer works offline
    from files on disk. *Yours (this project). Status: met.*
31. **The data decides the page.** Categories, columns and labels are defined once in
    `m2db/labels.py` and read by the API, the pages and the term map. *Yours (this
    project). Status: met for Acquisition and Uses.*

## 5. Checking

32. **Three widths, two themes, keyboard only.** Before a UI change is called done it is
    looked at by eye at 360px, 768px and 1440px, in light and dark, and walked through
    with the keyboard. *New. Status: not yet; checks so far were mostly by page text and
    measurements.*
33. **Real clicks, not scripted ones.** A scripted click hid the contents-list bug.
    *Learned on this project. Status: met from now on.*
34. **An automated accessibility pass** in the test suite, if one can be had without a
    build step or outside requests. *New. Status: not yet; none of your projects has UI
    tests beyond "the page is served".*

## 6. Writing

From the editorial review of 29 November 2026 and the naming decisions made after it.

35. **British spelling.** Centre, colour, catalogue, summarise.
36. **Sentence case** for headings and labels. Game names keep the game's case (Mastery
    Guild, Gold Pieces).
37. **Headings and column headers are nouns.** Requirements, Output, Costs, Drops. Never a
    question ("What you need") and never a verb.
38. **One term per thing.** *Category* for a group of sources and *source* for one row;
    *monster*, not enemy; *system* for a non-skill part of the game; *the game's data* in
    player text. A skill's name is never reused for something else: the category of
    recipes is "Recipes" because "Crafting" is a skill.
39. **Quantities are "× N" in labels and tables**, with "× 1" left out. Sentences use
    "N times" or "once". Never a plain "x".
40. **Numbers are formatted for people.** Thousands separators always. An en dash for a
    range in a table (25–100), "to" in a sentence.
41. **One rounding rule for chances**, shared by the server and the pages: "Always" from
    99.95%, whole percent from 10%, two significant figures below that, and "about 1 in
    N" under 10%.
42. **A chance states its unit**: per kill, per completion, per open, per action.
43. **Task names follow three patterns.** A counted action is "Verb object × n". A running
    total is "Noun phrase: n". A state to reach has no count.
44. **Player text has no database words.** No field names, type names, ids, "row",
    "entity" or "object". Those live in Data view.
45. **No claim about the game the data does not show.** Do not write each, every,
    permanent, better or optional unless a query confirms it. An inference says it is one
    ("assumed", "worked out") and is marked as derived in Data view.
46. **What the explorer writes is marked as the explorer's** wherever it could pass for
    the game's own text: names it composed, sentences, estimates.
47. **Docs that quote numbers or UI text are rechecked after every build or UI change.**
    Example tables are copied from the rendered page, not written from memory.
48. **Accessible names add what the visible text lacks.** No two controls on a page share
    a name; a symbol-only button names what it acts on.

## What to do first

In order of how much a phone user gains:

1. Mobile-first CSS with the three named breakpoints (7, 8).
2. Card layout for tables on narrow screens (10).
3. A "Contents" button for the contents list below 1150px (11).
4. Touch-target sizes and accessible names for the symbol buttons (19, 22).
5. Reduced motion for scripted scrolling, and Escape for expanded rows (16, 23).
6. Split `app.js` into modules (27), so the work above is done in small files.
7. Measure contrast in both themes and fix what fails (21).
