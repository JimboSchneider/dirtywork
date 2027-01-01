# One look for the whole website: design

Date: 2026-12-31. Status: built, merged and live since 2026-12-31 (PR #295). The owner looked at four mockups on this day, selected the calm one ("D, the house style, carried through") and said to carry on with it. `design/BRAND.md` records the selection, its rules and its tokens (PR #296). Claude wrote the change first as a reference copy. Claude agents reviewed it in a browser in two rounds, each followed by repairs, and eight more Claude agents checked the final copy. dirtywork 0.16.1 then built it from three briefs, and each result is the reference copy byte for byte. Six more Claude agents then checked the built pages and these texts. Three faults they found in the look went to the worker as a fourth brief, built the same way (see "Repairs after the build"). The briefs are in `docs/superpowers/plans/2026-12-31-site-house-style.md`, the runs in `docs/superpowers/bench/2026-12-31-site-house-style-ledger.md`.

## Why

The home page got a new design on 2026-12-31. The 13 article pages kept the old one: a serif text face, other colours, one narrow column, and since the same day one line at the top that leads home. With the names removed, a reader would not have placed the home page and an article in the same product. A reader who came from a search or a shared link landed on an article, and never saw the look the home page had. How many readers that was, is not known: the site has no analytics.

The owner chose to carry the home page's look through the articles, and not a new look.

## What a reader sees

**On every article**

- The home page's header: the `dw_` mark, the name, the menu (How it works, Observatory, Safety, Receipts, Writing, Setup guide) and the release. "Writing" is marked as the current place; on the setup guide "Setup guide" is. The first five menu words lead to the home page's sections, the sixth to the setup guide.
- The home page's typeface, colours, cards and footer, dark unless the reader asks for light. No serif any more.
- The text in one column of 40rem in the middle of the home page's grid. Evidence that needs room gets it: a diagram, and on a wide screen a table with five or more columns, a row of figures and a row of more than two role cards use the whole grid, up to 72rem.
- A link "All posts" at the end, and where a post names the one before or after it, that link is a card.
- On a phone only two things scroll sideways, each inside itself: the menu in the header and a diagram in its frame. A table row becomes a few short lines, and a number carries the word of its column ("58 turns"); in four tables every value does. A table with two columns keeps its headings. A command wraps, and what wraps goes on set in, so that it is not read as the next command.
- On paper a table stays a table, typed text is dark on white, and a card is not cut in two.

**On "Every Failure Was the Harness"** the run log under the title is a run record: a bar that says "Run record" and "Receipt for Task 6", the log, and two lines, "Worker" and "Review", whose words come from the scoreboard row of that run further down the page.

**On the home page**

1. The dashboard picture shows one run and its review, and not the top of the dashboard.
2. The bar of that window says that the picture shows sample data. On a phone the bar has no room for it, and the line under the window says it, as before.
3. The note under the three figures keeps to 48rem, and its figures do not break in two.
4. Under the figures stands a run record from the post "There Was Nothing to Format", with a short text beside it (above it on a narrow screen).
5. The label "Receipts, not testimonials" and the figure "$0" are no longer amber. Amber stands for the frontier model, which plans and reviews, and green for the local model, which does the work. Apart from the `dw_` mark, amber is used for nothing else.
6. The three agents in the install card at the top are plain words in amber, not pills that look like buttons.
7. The name in the footer is a link home.

The text beside the run record reads: "Every run leaves a transcript. The review adds the verdict." and "`dirtywork runs list` shows every run. In this one Codex CLI wrote the brief, checked the result on the host and recorded the verdict." Two places in it differ from the mockup, which said "Every run leaves a transcript and a verdict" and "`dirtywork runs list` shows them all". That is not what dirtywork does: a run has a verdict only after a reviewer records one, and `runs list` has no verdict column. The owner was told of the two changed places before the merge (question 9 below).

## What changes in the files

- **`docs/assets/site.css` is new** (457 lines, 29,546 bytes, about 8 KB compressed). It holds the tokens, the header, the footer and every form that more than one page uses, then the forms that only articles have. It is plain ASCII, asks no other site for anything, and takes every visible colour from its tokens, but for the system colour of the chart bars in forced colours.
- **`docs/index.html`** links the stylesheet and keeps in its own `<style>` block only what no other page has (13,466 bytes, before 19,308). Its script, the Copy button, is unchanged.
- **The 13 article pages** lose their `<style>` blocks (about 70 KB in all) and get the stylesheet link, a `color-scheme` line against a white flash in dark, a skip link, the header, `<main id="main">`, `<article class="wrap">`, "All posts" and the footer. The words of the articles do not change, but for the run record below. Their markup gets small marks that say what may break at the end of a line and what may not: a flag, a date, a range and a number with the sign of its unit stay in one piece; a long path may break behind a slash; a command of more than 25 characters may wrap on a phone.
- **Five articles get eight more edits**: the run record on "Every Failure Was the Harness", and on six tables the words that stand beside each value on a phone, written once in the table's own `style` attribute.
- **The fourth brief** adds two small rules to the stylesheet, limits a third, the order of the menu, to phones, and puts four marks into two table rows of "Nothing Changed" that keep a number with its word.
- **`docs/sitemap.xml`**: "Every Failure Was the Harness" gets the day of the build, because its run record has new words. The home page has that date already. The other 12 articles keep their dates: a new look alone is not a change of content.
- **`tools/site_check.py pages`** also asks for `https://dirtywork.run/assets/site.css`. The sitemap does not list the stylesheet, so without this the `Website` workflow would call a deploy good while every page is unstyled.
- **`tests/test_site_check.py`**: eleven tests are new (one of them takes the place of `test_every_article_leads_home`), and two are changed. They are listed under "Tests".

All 14 pages together are 261,711 bytes of HTML, before 311,926.

## Decisions

- **One shared stylesheet, not CSS in each page.** Until now each page carried its own CSS, and that is how the home page and the articles drifted apart. One file makes the next change one edit. The price is one more request per visit, and one risk: GitHub Pages lets a browser keep a file for ten minutes (`cache-control: max-age=600`), so for up to ten minutes after a later deploy a reader can get a new page with the old stylesheet. No version is put into the file name; a deploy that changes both is rare, and a wrong look for ten minutes is better than a build step.
- **The header and the footer are copied into each page**, and a test compares all 14. The site has no build step and no script that a page needs, so there is nothing that could put a shared header in. The copies cannot drift: `test_every_article_has_the_home_pages_header_and_footer` fails for a page whose header or footer differs from the home page's in anything but the current place and the `/` in front of the section links.
- **The release number is in the header of every page.** A release changes it in 14 files with one command, which is in the plan, and the same test finds a forgotten page.
- **The words of the articles do not change.** The mockup had curly quotes, a date on the "Previous" card and bold names in the closing note; none of that is taken over. Where the card hides a colon and a dash from the eye, they stay in the page for a screen reader.
- **A script converts the 13 articles in one go**, inside the worker's sandbox. The worker's standing rule is to change files only with its file tools. For this task the brief names one exception: the worker writes the script with its file tool, checks its sum, runs it and removes it. The briefs allow two small repairs through the shell as well: a missing last newline is added with `printf`, which the first run needed for the stylesheet, and the script is removed with `rm` if it fails. The same change by hand would be 13 deletions of 65 to 256 lines each. The script writes nothing unless all 13 pages pass, and a second run changes nothing. It is not kept in the repository; its text is in the plan, inside brief 3.
- **A quote and the bars of a chart are neutral.** Until now four pages had an amber rule beside a quote and one had a green one; the bar chart was green. A quote and a count of review findings belong to neither the frontier nor the local side.
- **A table says its phone labels once, in its own `style` attribute.** CSS cannot read a column's heading. Labels picked by position in the stylesheet would print "turns" in a later table with another order, which would be a false figure. A test compares the labels with the headings.
- **`:has()` is used only where a browser without it still shows all text**, narrower or plainer.
- **The dashboard is not touched.** The site and the dashboard still look like two products. Whether the dashboard follows is a later decision of the owner's.

## Built in, and the owner's to change

| # | Question | Built in |
|---|---|---|
| 1 | The dashboard picture: one run and its review, or the top with "Mission control."? With the new crop the first note under it, "Know what needs you", describes a line that is no longer in the picture: only the small filters "Active 0" and "Needs review 2" are left of it, and on a phone not even those. At 1440 by 900 the window is taller than the screen, and the changed lines of the diff are what falls below its edge. A small option that changes no word: put the note "Time your review" first and "Know what needs you" third. | one run and its review; the notes in their old order |
| 2 | The run record under the home page's figures | yes |
| 3 | The release number in the header of every article | yes |
| 4 | Should the run logs on "Building localagent" and "The Tool Renamed Itself" get the bar "Run record" too? It needs words for whose receipt it is. | no, the log alone |
| 5 | Should the "Previous" card show the date of that post? | no, nothing is added |
| 6 | The closing note of "Every Failure Was the Harness" says "the same ledger linked above", and there is no link above. | unchanged |
| 7 | Dark versions of the two diagrams? They are light pictures, in dark too, and on a wide screen they are now larger than before (1,152 pixels wide, before 808), so in dark they stand out more. | no, as before |
| 8 | Green is also on six small things of the home page that `design/BRAND.md` records as observed, not as chosen uses of the accent: the rule over a figure, the flags in the safety grid, the release number, the full stop of the name, the focus ring and the "New" tag. On the articles it is on two more: the number of a section, as before, and the line under the current menu word, which is new. | the six stay; the new line is green |
| 9 | The words beside the home page's run record (see above). The setup guide has the sentence they correct, "Every run leaves a transcript and a verdict; `dirtywork runs list` shows them all." | the home page has the corrected words; the guide is unchanged, so the two pages now disagree one click apart. This is the first thing to follow up. |
| 10 | "The Tool Renamed Itself" names no next post, so the series stops there. A card needs a new sentence. | no card, as before |
| 11 | Three points about the mark are open in `design/BRAND.md`: clear space, smallest size, and how dirtywork relates to Dirt Simple Solutions. | the build uses the mark as the home page did before |

## Not in this change

- **The dashboard**, as said above.
- **Row headings in the tables.** The name of a run is a plain cell, as before, so a screen reader does not say it with each value. It would take a change in every row of nine tables.
- **A last card on "The Tool Renamed Itself"**, and a correction of the setup guide's sentence: both need the owner's words.
- **Comments behind commands in the setup guide and two posts.** A reader who copies a whole line such as `dirtywork init --repo .   # Claude Code (the default)` into zsh, the default shell of a Mac, gets an error, because zsh does not take `#` for a comment in a typed line. The pages had these lines before this change. Taking the comments out of the command lines changes the words of the guide and of its Markdown copy, so it is a change of its own.
- **Dark diagrams**, and diagrams redrawn for a phone.
- **The Markdown copies of eleven posts and of the setup guide**, the pictures, the icon, `CNAME`, `.nojekyll`.

## Rules the change keeps

- No font, script, picture or stylesheet from another site, and no analytics.
- An article runs no script.
- Text has a contrast of at least 4.5:1 against its ground, in dark and in light.
- A link or a button that stands alone is at least 44 pixels high.
- Nothing public says what the dashboard's hidden theme is or how to open it.
- `site_check.py version` still reads the release from the home page, and finds one.

## Tests

New in `tests/test_site_check.py`:

- `test_every_article_has_the_home_pages_header_and_footer`: every page in `docs/` but the home page has the home page's header and footer, its menu leads to places that exist, one menu word is marked as current, and the page closes its `<article>`.
- `test_every_page_gets_its_look_from_one_file`: all 14 pages link `assets/site.css`, no article has a `<style>` block, and the tool asks for the same file.
- `test_the_house_style_knows_every_class_of_an_article`: a class that an article uses has a rule in the stylesheet, but for three that need none (`amber`, `human`, `k`). A word in a comment of the stylesheet does not count as a rule.
- `test_a_long_command_can_wrap_on_a_phone`: a command of more than 25 characters in running text carries the class that lets it wrap.
- `test_a_page_loads_nothing_from_another_site`.
- `test_an_article_runs_no_script`.
- `test_a_table_carries_its_headings_for_phones`: the labels in a table's `style` attribute are the words of its headings, the stylesheet prints every label that a table names, and a table whose rows become lines names a label for each column but the first.
- `test_the_link_to_another_post_is_a_card_with_one_link`.
- `test_the_home_page_repeats_nothing_of_the_house_style`: the home page's own block holds no declaration that the stylesheet has for the same selector.
- `test_the_house_style_is_written_right`: braces and semicolons.
- `test_the_house_style_asks_no_other_site_and_uses_only_its_tokens`: neither the stylesheet nor the home page's own block asks another site for anything, and every token in use is defined.

Changed: `test_pages_names_the_page_that_never_loads` is now `test_pages_names_the_address_that_never_loads` and also runs for a stylesheet that never loads. `test_pages_asks_again_only_for_what_did_not_load` expects the stylesheet among the addresses.

Among the things the tests do not see: a misspelled token in the `style` attribute of an article, a `<link rel="preload">` to another site, a `style` attribute on `<body>`, a script in an attribute such as `onload`, and a colour written without a token. Contrast and the height of links are measured by hand.

The fourth brief adds no test. What it changes is how a page looks at certain widths, which these tests do not see; it was measured in a browser.

## Repairs after the build

Two Claude critics looked at the built pages in a browser, in pictures of their own, one at the home page and the setup guide, one at the articles. They reported 20 points: 4 to repair and 16 notes.

Repaired, by the fourth brief:

- **The menu changed its order between pages where the whole row fits.** On an article the current place came first up to 62rem, so on a tablet "Setup guide" stood first on the guide and last on the home page. The current place now comes first only under 40rem, where the row is longer than the screen. Between 557 and 639 pixels the row fits as well and the current place still comes first; that margin is for a font that sets the row wider.
- **The run log under the title of "Building localagent" and of "The Tool Renamed Itself" wrapped one word** of a command of 78 or 79 characters, on a wide screen too. Before this change the logs did not wrap there. A log that stands alone now has 0.75rem at its sides from 48rem up, and each line is whole: the longest is 608.8 pixels wide in 614. A font with wider letters wraps the line again, and nothing is lost then.
- **Two rows of the scoreboard on "Nothing Changed" parted a number from its word** ("6 / lenses", "66 / agents"). They did so before this change too, but the change means to keep such pairs whole in every table. Two are left, see "Known, and left".
- One of the notes: the text after a command box stood closer to it (18 pixels) than the line that leads to it (24). Both gaps are 24 pixels now.

Not repaired: the fourth point, that the first note under the dashboard picture describes a line the new crop cut away. It is the owner's question 1, which now names a small option. The 15 other notes are under "Known, and left", in the owner's questions above, or led to corrections of `design/BRAND.md`.

## Checked in a browser

On the built branch, in Chrome over a local web server. Widths are widths of the page. The rows of the first table were measured after the third brief. The fourth brief changes nothing that they measure but the first row, which was measured again; the second table is what was measured after the fourth brief.

| Check | Result |
|---|---|
| Sideways scrolling: 14 pages at 19 widths from 320 to 1440 pixels, dark and light (532 loads) | None. Before this change the setup guide scrolled sideways at 320 and at 360 pixels, by 45 and by 5 pixels. |
| Errors in a page, requests that failed, requests to another host, in those loads | None |
| Lowest contrast of text against its ground: every page at 1440 and at 390 pixels, dark and light (56 measurements) | 4.57:1, the small label over a role card in light. Text on a gradient and the text inside the two diagrams are not in this measurement. |
| The Tab key on an article at 1440 pixels | First the skip link, then the name, the six menu words and the GitHub link, each at least 44 pixels high. Enter on the skip link leads to the text. |
| The header | Stays at the top while the page scrolls at 1440 pixels (61 pixels high). At 390 pixels it is part of the page (105 pixels), and the menu scrolls inside itself. |
| A menu word on an article | Leads to its section on the home page, and the section stands at the top. |
| The Copy button of the home page | The clipboard holds `pipx install dirtywork`. |
| A reader who asks for less motion | The page jumps and does not glide. |
| Forced colours | Text and the frame of a run record keep their lines. |
| Browser text at 200 percent, at 320, 360 and 390 pixels | At 360 and 390 nothing scrolls sideways. At 320 seven pages do, by 4 to 39 pixels. Before this change twelve pages did at 320, by 26 to 409 pixels, and nine still did at 390. A reviewer who imitated large text in another way found two more pages at 320, by one pixel each. |

After the fourth brief:

| Check | Result |
|---|---|
| Sideways scrolling again: 14 pages at 19 widths from 320 to 1920 pixels, dark and light (532 loads) | None |
| The run logs under the titles of "Building localagent" and "The Tool Renamed Itself", at 768 and 1440 pixels | 7 of 7 and 8 of 8 lines are whole. Below 768 pixels they wrap, as every command does on a phone. |
| The menu on the setup guide | The current place comes first at 390 and at 639 pixels. At 640 and at 768 pixels the row has its written order, as on the home page. |
| The gap above and below a command box, on "How Do I Get Your Setup?" at 1440 pixels | 24 pixels each |
| The two rows on "Nothing Changed" at 1440 pixels | "Spec red-team / (6 lenses, / 66 agents)" and "Plan review / (3 lenses, / 27 agents)". The table is as high as before. |

Pictures of the built pages were taken at 1440 by 900 and at 390 by 844, in dark and in light: the top of the home page and its receipts, the top of "Every Failure Was the Harness" and its scoreboard, the commands of the setup guide, the chart of "Building localagent", a quote of "You Don't Need a Chainsaw for Every Cut" and the card at the end of "What the Meter Said". The plan lists the ones that were looked at. The two critics of the built pages took their own pictures, at 768 and 1024 pixels too.

Paper was checked on the reference copy, on Letter, before three last small repairs to the stylesheet, and not printed again after the build or after the fourth brief.

Not checked: Safari, Firefox, a real phone, a screen reader, and the fonts of Linux and Windows.

### Known, and left

- With browser text at 200 percent on the home page, `firewall_denial` in the safety grid is cut by 22 pixels at 390 pixels wide, and the link "Tell me what breaks." runs 17 pixels out of its card. Both were so before.
- With browser text at 200 percent and 320 pixels, "Ollama Puts a Local Model Behind Claude Desktop" scrolls sideways by 4 pixels. Before it did not. The six other pages that scroll there scrolled further before.
- The setup guide on paper ends with a sheet that holds only the footer.
- On "Building localagent", `{"choices":[{"message":null}]}` breaks behind its first colon up to 520 pixels, the number 1.8e-15 breaks at its minus sign at 320 and 325 pixels, and in the log at the top a wrapped key starts at the indent of the keys around it.
- Long names in the log of "The Tool Renamed Itself" can break at a hyphen on a phone. Below 768 pixels a command in that log and in the one on "Building localagent" wraps.
- The 90-character YAML line on "How Do I Get Your Setup?" wraps below 792 pixels. On a wider screen it is whole.
- On "What the Meter Said" at 360 pixels, `context_exhausted` runs 5 pixels into the padding of its card. The four links to files in the repository break at hyphens of the file name, at some widths (320 and 390 pixels, for example) inside its date.
- The range "12k–23k" on "Ollama Puts a Local Model Behind Claude Desktop" can break behind its dash. Ranges of plain numbers stay whole.
- On a tablet the text inside a diagram is smaller than on a phone, where the diagram scrolls in its frame.
- On the setup guide at 393 to 402 pixels the menu does not show that it goes on to the right.
- The dashboard picture is the dark one on paper too.
- On a phone the dashboard picture ends before the last stage of the run, "Review", and its "Needs review" mark, so the run looks finished there. It was cut at the same place before.
- On the home page between 689 and 1023 pixels the run record keeps to 40rem and ends before the cards around it: by 24 pixels at 712, by 80 at 768, by 335 at 1023.
- The small label keeps its wide letter spacing on the home page on a phone (0.14em) and is tighter above an article's title (0.1em).
- `pipx install dirtywork` has four looks on the home page and the setup guide: four sizes, and a light ground in the install card in light. `design/BRAND.md` names them.
- The new heading beside the home page's run record is set tighter than the card headings of the same size.
- The legend in the totals row of the scoreboard on "Every Failure Was the Harness" starts under no column heading.
- A table with two columns keeps its two headings on a phone, one above the other, before its rows.
- On "How Do I Get Your Setup?" on a phone, the label "Prompt / completion tokens" takes three lines in each row.
- Keeping a command whole leaves a few short lines in running text: at 1440 pixels 16 of 1,291 lines of the posts are less than three quarters full, before 7 of 1,098.
- Where the small label above a title takes two lines on a phone, the first ends with the dot that parts its entries.
- Two numbers still part from their word: "2 / tests failing" in the scoreboard of "Every Failure Was the Harness" at 768 to 784 pixels, where it was whole before this change, and "780 / made-up runs" under a figure of the home page at several widths. One mark in each page keeps them whole.
- Three posts open with a run, in two forms: a full run record on "Every Failure Was the Harness", a log alone on the other two (question 4).
- Six posts end with a card that leads to another post, six with "All posts" alone (question 10).
- The role card of the home page and the role card of an article have the same form under two names, and so have the post card and the closing card. One name for each is a good next change.
