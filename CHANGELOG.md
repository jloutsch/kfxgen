# Changelog

## 5.26.0 — Equations, pictures, tables, code, contents labels, calibre 9.21.0

Eight fixes and three dependency updates since 5.25.0, most of them found by converting textbooks and magazines (#249). Each fix was reviewed and tested through real calibre; the ones that change what a book shows were compared with Kindle Previewer's output for the same book.
- Seven were checked on a Kindle Paperwhite (5.19.2).
- One was not checked on a Kindle or against Previewer: #865, which changes only which label a notes section gets in the contents.

### What readers will notice

**Equations and pictures**
- SVG equations sized in `ex` are drawn at that size. Before, each filled the page (#844, #847).
- A picture given only a height is sized by its shape, as Previewer sizes it. Before, it came out full width (#848, #849).
- A picture floated by a wrapper further up the page is floated, as in Euclid's diagrams (#845, #854).
- A `display: block` span holding a picture splits its paragraph around the picture, as Previewer splits it (#851, #853).

**Tables, code and borders**
- A table's `border-collapse` and cell spacing are written, as Previewer writes them (#850, #852).
- Code lines set as full-width inline blocks are written as boxes, as Previewer writes them, instead of running together into one paragraph (#855); a border on words inside a sentence is drawn around those words (#859, both #858).

**Contents**
- A chapter that opens with a bold or larger title paragraph no longer gets kfxgen's contents label printed above the book's own title (#856, #864).
- With calibre 9.21.0, a notes section at the end of a book with no contents list of its own is listed in the Kindle contents again (#860, #865). calibre 9.21.0 now lists a heading that is just "Chapter" as a chapter, which left the notes file where kfxgen keeps unlisted back matter. The section takes the book's own label when the book's contents list nests the notes under one entry ("Endnotes"), else its heading ("Notes").

### Under the hood
- fonttools 4.69.1 (#837, #843), lxml 6.2.1 (#835); pytest 9.2.0 for the tests (#836).

### Known differences from Previewer
- **A space after a floated first letter** is kept; Previewer drops it ("Iwas"). The Paperwhite shows no difference, so #857 was closed with no change.
- **A notes file in the middle of a book** that the contents names only at its notes still joins the chapter before it (#865).
- **A CSS background icon on an empty floated span** isn't drawn (#846), and **side-by-side inline boxes** stay separate paragraphs (#785). Both are open.
- Each PR lists its smaller differences under "Not covered".

## 5.25.0 — Fonts with calibre 9.20.0, lists, pictures, vertical books, cookbooks

Twenty-eight changes since 5.24.0. Each was reviewed and tested through real calibre; the ones that change what a book shows were compared with Kindle Previewer 4.0.3's output for the same book.
- Sixteen were checked on a Kindle Paperwhite (5.19.2); the vertical comic pages (#778) also on a Voyage (5.13.6) and an Oasis (5.18.2).
- The font fix (#841) writes the same fonts, byte for byte, as a build that passed on the Voyage (5.13.6) in #379.
- Nine change no book in the samples, or only very rare ones, and were not checked on a Kindle: #760, #791, #796, #797, #798, #799, #828, #831, #833.
- Two were not checked on a Kindle as merged: #766, and #753 (replaced by #778).

### Upgrade now if you use calibre 9.20.0

With calibre 9.20.0, kfxgen 5.24.0 embeds none of a book's own fonts and logs nothing about it: the book shows in the Kindle's fonts. 5.25.0 embeds them again (#840, #841). Convert such books again after upgrading. In QA's sample of 200 library books, 49 gain their fonts and the other 151 are unchanged. A font kfxgen can't embed is now logged once per book instead of once per chapter.

### What readers will notice

**Lists**
- Lists are written as Kindle list entries, so the Kindle draws the bullets and numbers, nested lists are indented, and the marker styles Previewer reads are kept (disc, square, circle, decimal, roman, alpha, greek, leading zero, armenian) (#768, #771). Before, the marker was typed into the text at the left margin.

**Pictures**
- A picture alone in its paragraph is placed as that paragraph places text (left, centred or right, with its indent and margins), as Previewer places it. Before, every such picture was centred (#769, #770).
- Pictures side by side are one paragraph (#762, #766), and words around a picture are one paragraph with the picture among them (#757, #758), as Previewer writes them. An inline picture whose width or height alone is given in em is sized against the paragraph's font size.
- A PNG with transparent areas is drawn onto white, as Previewer draws it. It stays a PNG (#783, #788).

**Chapters and contents**
- A TOC entry pointing at an id at the very end of a file, or at a rule that ends a file, starts the next file's chapter, so that chapter starts its own page (#772, #773, #774, #777). A heading above a TOC target, such as a Contents heading, opens that chapter instead of ending the one before (#776, #777).
- A contents chapter whose link tables sit under its own TOC entries is kept as the book has it, instead of printing the contents twice (#782, #787).
- A chapter that opens with a table printing its title shows the title once in three more cases: spacer rows of no-break spaces above the title row (#827, #828), a title with no letter or digit (#830, #831), and a table whose head rows come last or foot rows first (#832, #833).

**Text and spacing**
- A `<div>`, `<p>` or heading set `display: inline` runs into the words around it, as Project Gutenberg's books expect (#780, #784).
- A `<span>`'s own left and right margins are written, so indented lines (as in cookbook ingredient lists) are indented (#781, #786).

**Vertical Japanese books**
- Percentages are measured against Previewer's 480pt page (#754).
- Pictures in vertical text are sized by height, as Previewer sizes them (#761), and a picture in a horizontal block sits beside the vertical text instead of on a page of its own (#755).
- A vertical block inside a horizontal one is vertical (#763); a horizontal item in a vertical list keeps the list's margins (#764); a horizontal word inside a vertical line is set across it (#765).
- A fixed-layout book's (a comic's) pages set `vertical-rl` are written vertical (#752, #753, #778).

### Under the hood
- A run inside two links now links to the same target on every conversion (#759, #760).
- A CSS value kfxgen can't read no longer drops its chapter (#792, #797), and a file nested deeper than any real book keeps its text (#794, #798).
- An id after a rule at a table cell's end stays in its cell (#795, #796).
- Rebuilding a contents page takes time in proportion to its entries (#789, #790, #791), and a line of many tabs is no longer slow (#793, #799).
- A test now holds every new function in the plugin to 50 statements, and the 20 already over it at their current size (#838, #839).

### Known differences from Previewer
- **Opaque PNGs** stay PNG; Previewer writes every PNG as a JPEG (#783, by decision: its JPEGs are larger).
- **Side-by-side inline boxes** stay separate paragraphs; Previewer writes a table row or padded runs (#785).
- The vertical-book differences listed under 5.24.0 for percentages, horizontal spans, vertical text in horizontal blocks and list spacing are fixed above. The other differences listed under 5.24.0 are not addressed in this release.
- Each PR lists its smaller differences under "Not covered".

## 5.24.0 — Right-to-left books, vertical Japanese books, links, rules, colours

Twenty-three changes since 5.23.0. Each was reviewed, converted through real calibre and, where it changes what a book shows, compared with Kindle Previewer 4.0.3's output for the same book. Twenty-two were checked on a Kindle Paperwhite (5.19.2); the vertical-book change (#746) also on a Voyage (5.13.6). One was not checked on a Kindle: #719, which makes spacing the same from one conversion to the next and adds no new layout. The Oasis was not checked for this release.

### What readers will notice

**Right-to-left books (Arabic, Hebrew, Persian)**
- Pages turn right to left when the book's spine says so (#246, #711). Right-to-left comics page right to left too.
- Paragraphs carry the writing direction and language the book sets with `dir` or `direction`, so in right-to-left text `text-align: start` and list bullets sit on the right (#515, #711).
- Direction and language inside a paragraph (`<span dir>`, `<bdi>`, `<bdo>`, `<span lang>`) are kept, and `dir="auto"` follows the text (#710, #713).
- Tables, rows and cells take their direction as Previewer writes it (#605, #735).
- Arabic inside MathML equations is drawn as text instead of missing-glyph boxes, and `dir="rtl"` equations are laid out mirrored (#708, #730).

**Vertical Japanese books**
- A spine file set `writing-mode: vertical-rl` is written vertically, as Previewer writes it (#247, #746). A book whose spine turns pages right to left and whose `dc:language` is Japanese is marked vertical as a whole; its files that set no writing mode stay horizontal. A fixed-layout book (a comic) isn't marked vertical as a whole, and its pages still turn right to left (#711). Its pages that set `vertical-rl` are still marked vertical; that hasn't been checked on a Kindle.
- The space around paragraphs and headings goes between the columns, as Previewer places it (#747).
- Numbers set across the line (縦中横, `text-combine-upright: all`) and emphasis dots (`text-emphasis-style`) are kept (#748).
- A block set `writing-mode: horizontal-tb` inside vertical text (an English quotation, a URL, a table) is set across the page (#749).

**Links**
- A link is one run, its bold, italic or sized words layered on it, in every paragraph (#715, #726).
- A colour the book sets on a link, or with a `:link` or `:visited` rule, is written as Previewer's link colour (#728, #732, #733, #741).

**Rules, headings and pages**
- An `<hr>` keeps the book's width, alignment and border (#722, #724).
- A page holding only its title prints the book's heading and the rule under it (#717, #718, #720), and sized words in a heading keep their size (#721, #725).
- Only the book's own contents page is rebuilt; a play's or part's own "Contents" listing is kept (#714, #716).
- Font-size keywords (`small`, `x-large`) come out at Previewer's sizes (#729, #731).
- An inline `<svg>` drawn only with shapes (formulas set as glyph outlines) is drawn as a picture (#709, #727).

**Colours**
- A text colour that can't get light enough on a dark box is kept, as Previewer keeps it (#734, #739); in a one-paragraph table cell it is measured against the cell's fill only (#740, #742).

### Under the hood
- Spacing no longer changes between two conversions of the same book (#712, #719).
- The book lists only the symbols it uses, each section's pictures, and the right `max_id` (#456, #736, #737, #738). kfxlib's "unused symbols" warning is gone: 90 of the Gutenberg 90 had it before, 0 after.

### Known differences from Previewer
- **Search in Arabic books:** the Paperwhite finds nothing in a sideloaded book whose language is Arabic, in Previewer's file as in kfxgen's (#711).
- **Vertical books:**
  - percentages are measured against a narrower page than Previewer's (work in progress);
  - a horizontal span inside a line, and vertical text inside a horizontal block, are not yet written as Previewer writes them; after a horizontal item in a vertical list, the list's space after is on the wrong side; a TOC entry past a horizontal `<div>`'s first block leaves that block vertical (#749);
  - a `<p>`'s padding and an `<hr>`'s spacing (#747), and the colour and position of emphasis marks (#748), aren't written as Previewer writes them;
  - `vertical-lr` stays horizontal; Previewer wasn't checked on it (#746).
- **Right-to-left equations:** kfxgen doesn't mirror `<mroot>`, `<mmultiscripts>` or a `dir` set inside an equation; Previewer wasn't checked on them (#730).
- **Colours and links** (open: #743, #744, #745):
  - a fill on a `<tr>` or `<table>` isn't drawn, and its text is measured against the page (#743);
  - a table nested in a filled cell loses the fill, and its text is darkened for the page (#744);
  - a link coloured the same as its paragraph gets no link colour, where Previewer writes one (#745);
  - `!important` on a link colour, and a selector list with a bare `a:visited`, aren't read as Previewer reads them (#741).
- **Tables:** a table of two or more columns opens in the Kindle's table viewer (a zoom button), which Previewer's books don't have (#272, #735).

## 5.23.0 — Pictures in words and table cells, floats, content outside table cells

Five fixes since 5.22.0. Each was reviewed, converted through real calibre and compared with Kindle Previewer 4.0.3's output for the same book. The float and table-cell picture changes (#697, #701) were checked on a Kindle Paperwhite (5.19.2) and a Voyage (5.13.6). The other three (#695, #703, #705) were not checked on a Kindle: no book in the samples changes with #695 or #705, and #703 brings back tables in the native structure the devices already show. The Oasis was not checked for this release.

### What readers will notice

**Pictures in table cells**
- A sized picture alone in a table cell keeps its size (#698, #701). It used to show at its own pixels. kfxgen writes Previewer's cap at the markup's width; Previewer's share of the cell comes from its own table layout, so kfxgen writes 100%. The two show the same width while the cell is at least the cap divided by Previewer's share (about 6em to 19em in the library books checked); in a narrower cell kfxgen's picture is wider. In QA's comparison of 35 library books, 66 of 81 changed pictures that could be compared equal Previewer's exactly, and the other 15 have its cap.
- A table with a bare `<a/>` between its rows or cells stays a table (#702, #703). One library book lost two picture tables to it.
- Text or elements sitting in a table outside its cells go in front of the table, as Previewer moves them, and the table stays a table (#704, #706, #705). These tables used to be written as paragraphs.

**Floated pictures**
- A floated picture among a paragraph's words stays in them, with the words wrapping round it, inside a container that carries the paragraph's spacing (#565, #697). kfxgen used to cut the paragraph at the picture.
- A linked picture stays unfloated, its link kept, because the Voyage drops a floated picture's link (#378).
- In a table cell or a list item, Previewer floats nothing, and neither does kfxgen now (#699, #701). A box inside a box in a cell is no longer wrapped (#700).

**Pictures in a line of words**
- A `%` height and a `vertical-align` length (`-2px`, `0.3em`) on a picture inside words are kept, as Previewer writes them (#695).

### Known differences from Previewer
- A picture's `width` attribute next to a CSS height: calibre itself writes `width: auto` there, which can't be told apart from a book's own (#694, closed).
- A `%` width on a picture inside a table cell's words: Previewer sizes it against its own cell layout.
- A floated picture first in a one-paragraph list item stays after kfxgen's text bullet; Previewer makes it a picture entry.
- A table's caption is a paragraph before the table, as before this release; Previewer keeps it inside the table.
- A floated picture sized only by its height, first in a paragraph: 58.594% wide where Previewer writes 12.784%, through the block-float path, as before this release.

## 5.22.0 — Spacing from the book's CSS, boxes, spacer lines, table cells

Thirty-one changes since 5.21.0 (29 fixes, a test and a comment). Each fix
was reviewed, converted through real calibre and compared with Kindle
Previewer 4.0.3's output for the same book. Most layout changes were checked
on a Kindle Paperwhite (5.19.2), and several, including the table and cell
changes, also on the Voyage (5.13.6). Nine were not checked on a Kindle:
seven that only change the size of a space kfxgen already wrote (#672, #673,
#674, #677, #678, #688, #689), a heading in a boxed table cell no longer
printing twice (#661), and an invisible `<hr>` first in a file keeping its
space below (#662). The Oasis was not checked for this release.

**Most books will look different after this update.** kfxgen used to put
about a line of space above every paragraph without a first-line indent, and
drop the book's own margins. It now spaces paragraphs, headings, boxes and
table cells by the book's CSS, as Previewer does. For the first and largest
of these changes (#639, measured on aca6cb8, before its last review
fix), before and after on the Gutenberg 90 and 200 library books: the
spacing changed in 90 and 199 books, no book's words changed, and the number
of links didn't change. In the whole of The Adventures of Sherlock Holmes,
paragraph spacing matched Previewer's in 21 of 2,603 paragraphs before #639
and in 2,575 on that commit.

### What readers will notice

**Paragraph spacing**
- Paragraphs take their CSS margins above and below (#639). Gutenberg books
  mostly gain space; books that set `margin: 0` lose the extra line kfxgen
  used to add.
- A margin is measured in its own element's font size (#648); a % margin in
  a box is measured against the box's width (#684).
- A superscript or subscript inside another, and a baseline run inside one,
  are layered as Previewer writes them (#637, #641).

**Boxes and code listings**
- A bordered or filled `<pre>` or `<p>` is drawn as a box, as Previewer draws
  code listings (#644), also in a table cell (#650).
- A chapter's boxed title keeps its box (#651), and a boxed chapter opener's
  run-in title prints as written (#656).
- Padded wrappers and invisible `<hr>` rules are spaced as in Previewer
  (#642, #649, #657, #662).

**Headings**
- Headings take their CSS margins (#665). A chapter title takes the book
  heading's space above it (#686).
- A heading in a box in a table cell takes the label's place instead of
  printing twice (#661).

**Spacer lines**
- An empty paragraph used as a spacer keeps the space Previewer gives it,
  with its own line height (#667, #672), next to headings and margins
  (#673, #677, #688, #689), and last in a box, a file, a cell or after a
  table (#674, #678, #682, #691).

**Table cells**
- Paragraphs in a cell of several blocks are spaced by their margins (#679).
- Text before a `<p>` in a cell stays on its own line, a one-paragraph cell
  keeps its margins, and cell text keeps the main size (#683).
- A cell holding a table keeps its paragraphs apart, and a header cell's
  text stays bold (#692).

### Known differences from Previewer
- `!important` in CSS: kfxgen follows it, as calibre does; Previewer ignores
  it. In the samples checked this changed code listings in 3 of 26 library
  books, which share one stylesheet, and no Gutenberg book (#690, closed).
- A row split around a nested table lists its cells in their written order;
  Previewer puts a later cell before the nested table.
- Still open: right-to-left tables (#605), `start`/`end` alignment in
  right-to-left text (#515), background order (#501), files outside the
  spine (#483), smaller inline picture differences (#565).

## 5.21.0 — Page numbers, opening place, blank lines, Contents pages

Seventeen changes since 5.20.0. Each one was reviewed, converted through real
calibre and, where Previewer has an equivalent, compared with Kindle
Previewer 4.0.3's output for the same book. Estimated page numbers were
compared with kfxlib's instead.
Most were also checked against the Gutenberg 90 and a sample of library books
before and after. Page numbers, the opening place, blank lines in paragraphs and in table
cells were also checked on a Kindle Paperwhite (5.19.2); the Voyage and Oasis
were not checked for this release.

### What readers will notice

**Page numbers**
- A book's own page numbers (an EPUB 3 page list, or the NCX's) are written,
  so the Kindle can show "Page N" and Go To Page lands on the print page
  (#578). Labels such as "[Pg 12]", "{vii}" or "Page 3" are cleaned to their
  number; if any label still isn't a number or a roman numeral, the book's
  list is not used, as Previewer leaves it out (#612), and the book gets
  estimated pages instead (below).
- A book with no page numbers of its own gets estimated ones, about one page
  per 1,850 characters, placed exactly as kfxlib places them (#586). In the
  A/B, 70 of 90 Gutenberg books and 117 of 200 library books got them.
  Previewer writes none for these books; this is a deliberate difference.
  To turn it off, check "Don't add estimated page numbers" in the plugin's
  Customize dialog, or convert with `--kfxgen-disable-approximate-pages`.

**Where a new book opens**
- A new book opens where the book marks the start of its text, usually the
  first chapter, as Previewer's files do (#579, #609).
- To open at the cover instead, check "Open new books at the cover" in the
  Customize dialog, or convert with `--kfxgen-open-at-cover` (#623).
- Landmark and page targets spelled in other capitals than the file still
  land (#610).

**Blank lines**
- A blank line inside a paragraph (`<br/><br/>`) starts a new block, as
  Previewer writes it: stanzas, letters, captions, headings (#602). A
  "blank" line of no-break spaces keeps only its spaces (#626).
- The same inside a table cell (#624).

**Contents pages and the TOC**
- On a rebuilt Contents page, part headings print as headings (#595), a
  heading the page also links prints where it is (#614), two headings in a
  row ("Book One", "The Beginning") keep their order (#618), a heading before
  an unlisted link goes before the next chapter (#622), and a heading
  merges into the right one of two same-named entries (#622).
- Text before a book's first TOC entry, such as a title page, no longer
  gets a TOC entry of its own, as in Previewer's files (#558). In Gutenberg
  books that is usually "The Project Gutenberg eBook of …" (51 of 90).

**Header cells**
- A header cell keeps its own alignment, even when it equals its row's
  (#601). `inherit`, `initial` and `start` read as Previewer reads them
  (#616), `inherit` ignores an `align=` attribute above it, and `initial` and
  `end` follow a right-to-left table (#621).

### Tech debt paid down
- One reader for a book's own OPF, nav document and NCX, shared by the
  landmarks and the page list (#612).
- One cut path for paragraphs and table cells at blank lines (#629).
- The table-direction lookup is one function, used by data and header
  cells (#632).
- A rebuilt Contents page decides heading merges by counting the page's
  links per entry, not by matching words (#630).
- The before/after book comparisons now count words in mixed entries and
  links, after #625's comparison wrongly reported gained words.

### Known differences from Previewer, still open
- Right-to-left tables: Previewer records each table's, row's and cell's
  text direction; kfxgen doesn't yet (#605).
- The rarer cases found during the audit were closed with their counts
  (#560, #562, #570, #572, #573, #631, #633); others are parked until a book
  needs them (#456, #483, #501, #515, #536, #538, #553, #565).

## 5.20.0 — Pictures in text and tables, header cells, Contents pages

Ten fixes since 5.19.0. Each one was reviewed, converted through real
calibre and compared with Kindle Previewer 4.0.3's output for the same book.
Most were also checked against the Gutenberg 90 and a sample of library
books before and after. The plain table cell change was checked on a Kindle
Paperwhite (5.19.2); the others write the same kind of KFX structure that
5.19.0's device checks covered, and were not checked on a Kindle again.

### What readers will notice

**Pictures**
- A large picture saved as PNG is written as a JPEG when that is smaller,
  as Previewer does. In a 12-book library sample, 94 pictures went from
  36.4 MB to 11.5 MB in total, with only small colour differences. Pictures
  with transparency stay PNG (#557).
- A picture inside a table cell's words stays in the line, as it does in
  ordinary paragraphs (#565).
- A picture on a line of its own inside a paragraph sits where Previewer
  puts it. After a single line break it joins the text above. After a
  blank line it starts a new block, and so does a picture followed by words
  on its line (#565, #593).
- A link to an id placed just before such a picture lands on the picture
  (#592).

**Tables**
- Header cells (`<th>`) are centred, as Previewer centres them, unless the
  book sets the cell's own alignment (#589).
- A header cell the book sets to a normal weight is no longer bold (#597).
- A plain table cell is no longer forced to the left; it follows the
  reader's default, as in Previewer's books. On the Paperwhite that looks
  justified, the same as Amazon's file (#599).

**Navigation**
- When kfxgen rebuilds a Contents page, the page's own section headings
  (such as "Part One") are kept, in place and at heading size (#585).
- The list of heading stops follows the order in which each heading level
  first appears, as Previewer orders it (#584).

### Tech debt paid down
- **Previewer evidence re-checked in standards mode.** Several earlier
  table fixes were measured against Previewer files made from test pages
  with no DOCTYPE. Previewer reads such pages in an older compatibility
  ("quirks") mode, which aligns table cells differently from a normal book.
  The cell-alignment rule from #479 rested on that output, and is now
  corrected (#599). The test pages now carry a DOCTYPE, and the right-to-left
  cell rule from #570 is filed for the same correction (#605).

### Known differences from Previewer, still open
- Right-to-left tables: Previewer records each table's, row's and cell's
  text direction; kfxgen doesn't yet (#605).
- Previewer writes plain bold header cells as extra-bold (#597).
- A heading cell set to the same alignment as its row is centred (#601).
- Plain text with a blank line in the middle stays one block, where
  Previewer splits it (#602).
- The 5.19.0 list (#536, #570, #578, #579, #246, #247) still applies.

## 5.19.0 — Matching Kindle Previewer, checked on a Kindle

This release comes out of an audit of the code that had never had a QA
review (#452). Each part was compared with what Kindle Previewer 4.0.3,
Amazon's own converter, writes for the same book. Every difference found
became an issue, and each fix had a reviewed pull request. Each fix was
converted through real calibre and compared with Previewer's output; most
were also checked against the Gutenberg 90 and a sample of library books
before and after.

The fixes were then gathered into three test books (navigation, text
styling, and pictures and tables) and checked on a Kindle Paperwhite
(firmware 5.19.2) and a Kindle Voyage (5.13.6). Everything passed except
one known gap, listed at the end. Nothing was checked on the Oasis.

### What readers will notice

**Finding your way around the book**
- The contents pane lists chapters in the book's own order (#484).
- Chapter skipping stops at the book's real headings, as in Previewer's
  books, including the heading of a Contents page. A book whose headings
  are styled paragraphs gets no heading list, as in Previewer's books (#461, #575,
  #580).
- A table of contents whose file names differ from the book's in capital
  letters no longer loses chapters, and pages after a Contents page that
  the table of contents doesn't list are kept (#549, #556).
- Two table-of-contents entries that point at the same place both work.
  Entries with an empty label are kept as Previewer keeps them; the Kindle
  doesn't show those in the pane (#459).
- A heading set over two or three lines prints as the book wrote it,
  each line in its own style (#552).
- Web and email links stay links (#474). A link to the end of a paragraph
  or into a chapter's first heading lands on the right word (#487, #491).

**Pictures**
- Pictures are sized the way Previewer 4 sizes them, and very large
  pictures are scaled down to 1920 pixels (#467). Small and non-square
  pictures keep their shape (#462).
- A picture inside a line of text stays in the line, at the height and
  vertical position the book gives it (#529, #565).
- Pictures saved in print colours (CMYK) show their real colours (#466).
- A picture, cover or font that can't be read is left out, instead of
  stopping the conversion (#471).
- The cover shows where the book's text uses it, once. A first page that
  only repeats the cover is kept (#475, #524).
- Words beside a picture on an untitled first page print once, not twice
  (#525).

**Tables**
- Cell text is aligned as in Previewer: left, or right in a
  right-to-left table (#479, #570).
- Empty cells and a cell that spans past the table's edge are written as
  Previewer writes them, and cell background colours show (#480, #502).

**Text**
- Line spacing, hanging indents (bibliography style) and text set to the
  top or bottom of a line follow the book's styles (#463, #465, #485).
- A heading kfxgen prints keeps the book's own style for it (#490).
- Quotation marks for `<q>` follow the book's language and nesting
  (#469, #504).
- Fonts whose names contain commas work, and text a web browser wouldn't
  show is left out (#487, #477).

**Library and language**
- The book's own description and every author are carried over, and no
  publication date is invented (#454).
- The book's language is written as a real language code (`ja`, `es`,
  `pt`), so Japanese uses Japanese letter forms and dictionary look-up
  picks the right language (#453).

### Tech debt paid down

This is work a reader won't see, but that makes kfxgen easier to trust
and to change.

- **The unreviewed code was audited (#452).** The parts of the KFX writer
  that had never had a QA review were compared with Previewer's output,
  and every difference found was either fixed (above) or filed.
- **Code that could never run was removed (#457),** and so was the old
  table-of-contents fallback for chapter skipping, which Previewer never
  writes (#575).
- **No more dead data in the file.**
  - A paragraph holding a picture or an equation stored its words twice;
    they are now stored once. That also removed an error kfxlib reported
    in some books (#567).
  - Each part of the book is named once in its index (#520).
  - Optional KFX features are declared only when the book uses them (#455).
- **Failures are easier to diagnose.** When the KFX writer fails, the log
  now names the error and where it happened, and keeps that report even
  if the fallback converter fails too (#472).
- **Safer file handling.**
  - A failed save cleans up after itself, and an overwritten book keeps its
    file permissions (#458).
  - The fallback that uses Kindle Previewer checks for the KFX Input plugin
    first, allows big books more time, writes its file safely, and finds
    Previewer 4 (#498, #513).
- **Faster:** each picture is decoded once instead of twice (#514).
- **Tests that catch real breakage.** Each fix's tests were checked by
  breaking the code on purpose and confirming a test fails. Where none
  did, a test was added (for example #563 and #569).
- **Fewer device sessions.** Three themed test books replaced 18 separate
  device checks.

### Known differences from Previewer, still open
- A subscript inside a superscript is drawn raised (#536). This is the one
  device check that failed.
- In a table cell, an `align=` attribute still wins over CSS `text-align`
  (#570).
- Previewer adds a page list (print page numbers) and a table-of-contents
  landmark that kfxgen doesn't write yet (#578, #579).
- A full-colour PNG over 1920 pixels can grow when scaled (#557).
- Right-to-left page turning (#246) and vertical Japanese text (#247) are
  not supported.

## 5.18.0 — Pop-up footnotes, title pages and links into front matter

The changes since 5.17.0, each reviewed and converted through real calibre,
with the Gutenberg 90 and a library sample compared before and after each
change. Pop-up footnotes and title pages were checked on the Paperwhite
(5.19.2) and the Voyage (5.13.6), the contents-page links on the Paperwhite.
None was checked on the Oasis.

**Footnotes open as pop-ups (#445).** A link marked `epub:type="noteref"`
whose target is, or sits inside, an `epub:type="footnote"` element is now
marked the way Kindle Previewer 4.0.3 marks it. Tapping it shows the note in
a pop-up, and closing the pop-up leaves the reader where they were. As in
Previewer's output, endnotes, `role` notes, hidden footnotes and footnotes
in a table cell stay ordinary links, as does a plain link to a note no
noteref points at. In 200 library books, 9 gain 339 pop-up notes.

**Title pages are printed as the book has them (#448).** kfxgen replaced a
title page's text with the book's title and author, and a half-title's with
the title. When the page's chapter also took in what followed it with no
TOC entry of its own, that was deleted too: in two library books, the printed
contents listing. The page is now printed as written, with only its TOC
label ("Title Page") left off. In 200 library books, the 160 with a title
page lose only kfxgen's own title, "by" and author lines, and gain 18,668
characters of their own text and 152 links in it.

**Links into front matter land on it (#436, #447).** A contents page kfxgen
rebuilds, and a replaced title page, dropped the ids on the page, so a "back
to contents" link or a link to the title page went nowhere or landed on the
next part. They now land on the page. In 200 library books, 47 gain 3,174
links into the rebuilt contents page, and in the Gutenberg 90, 4 gain 68. In
another 200, 23 gain 145 links into a title page, which since #448 land on
the book's own page.

## 5.17.0 — SVG pictures, hidden pictures and lost content

The changes since 5.16.0, each reviewed and converted through real calibre,
with the Gutenberg 90 and a library sample compared before and after each
change. The SVG pictures were checked on the Paperwhite (5.19.2), and not on
the Oasis or the Voyage. The other changes write no new KFX structure and
were not checked on a Kindle.

**SVG pictures are shown (#438, #440).** calibre hands an SVG file to the
plugin already parsed, not as bytes, so every `<img>` of an SVG file was
dropped without a warning, its alt text with it. Kindle Previewer has no
KFX form to copy: it refuses Enhanced Typesetting for any book with one,
and its MOBI keeps the SVG. kfxgen now draws each one as a PNG with
calibre's own rasteriser, at twice the SVG's size and shown at its own
size, so small text in a drawing is clearer. A drawing is never more than
2048 px on a side: at its own size a 20000 x 20000 SVG took 44 to 67
seconds and over 1.2 GB of memory. An SVG in a table cell is drawn at its own size,
because a picture in a cell is shown at its pixel size. In a library of
1,397 EPUBs, 15 books hold SVG files, and 5 of them gain 70 pictures; one
of those had 37 of its 45 pictures missing.

**A picture the book hides stays hidden (#428).** A picture inside a
paragraph, or under a hidden box in a contents listing, was written even
when its CSS hid it, so books that give Kindle readers one picture and
other readers another showed both. In 504 library books with a picture
and some hidden content, 74 write 362 fewer pictures; in the largest
case kfxgen now writes 217 pictures, the same as Kindle Previewer, where
it wrote 335.

**A part after a contents listing is kept (#433).** When a TOC entry
pointed into a contents listing and the next part's heading followed it
in the same file, the next entry was skipped and the contents page was
rebuilt over the part: its heading and text were lost. The part is kept,
after the contents page. No book in the Gutenberg 90 or in 119 library
books with that shape changes.

**A box with nothing to show no longer stops the conversion (#434).** A
box whose only picture writes nothing, with an id waiting for it, made the
native writer fail with an empty error, and the Previewer fallback's
message was the one shown. The ids now go to the next block. One book in
a 504-book library sample failed this way and now converts.

**Chapters calibre adds to the spine keep TOC order (#253).** When a book's
spine leaves out files its pages link to, calibre adds them in a different
order on each conversion, and the chapters came out shuffled. Those files
now follow the TOC.

## 5.16.0 — MathML equations, book headings and media warnings

The changes since 5.15.0, each reviewed and converted through real calibre,
with the Gutenberg 90 and a library sample compared before and after each
change. The equations and headings were checked on the Oasis (5.18.2) and
the Paperwhite (5.19.2), and all but the last heading change on the Voyage
(5.13.6) too. #402's changes write only text shapes #401 checked on all
three, and were not checked on their own. The media warning changes no KFX
and was not checked on a Kindle.

**MathML equations are drawn (#235).** An equation's markup was walked as
plain text, so r² read "r2" and ½ read "12". Each equation is now drawn
from glyph outlines, as Kindle Previewer draws it: fractions stacked and
roots under their sign. The drawings are made with ziamath and its STIX Two
Math font, bundled in the plugin, whose download grows from 229 KB to
1.2 MB. The alt text and the MathML source are kept with each drawing, and
search finds the text around it. An equation ziamath can't draw, or one too
deeply nested to draw in about half a second, is written as text a reader
can follow (#401): scripts raised and lowered, `a/b`, `√(x + 1)`, matrices
row by row; `<mmultiscripts>` writes its prescripts first and `<ms>` its
quotation marks (#402). The Gutenberg 90 hold no MathML; in a library of
1,393 EPUBs, 5 books hold 24 equations.

**A chapter's heading prints as the book writes it (#409).** When a
chapter's TOC label repeated its heading, kfxgen printed the label in the
heading's place: line breaks, capitals and no-break spaces were lost, a
heading split over two blocks ran onto one line, and "CHAPTER I." under
the label "Chapter I" left a paragraph holding only its full stop. The
heading now prints once, as written; the TOC keeps the label. A part page
holding only a heading and a picture keeps its heading, which was lost
before: pg120's six part headings and pg1184's "VOLUME TWO" to "VOLUME
FIVE" are back. The same matching covers headings
with equations, under a label written from the equation's alt text, its
TeX or its text (#404), under a label of the heading's first words (#408),
and under any of a ruby heading's label forms (#410).

**Narration, audio and video (#248).** A read-aloud book converted with no
sign that its narration was gone. kfxgen writes no audio or video; it now
logs one warning naming what was left out: the narration, and how many
`<audio>` and `<video>` clips in how many files.

## 5.15.0 — Ruby, kept front matter and lists of illustrations

The changes since 5.14.0, each reviewed and converted through real calibre,
with the Gutenberg 90 and a library sample compared before and after each
change (for #394, the Gutenberg 90 only: no library book uses it). Ruby was
checked on the Voyage (5.13.6), the Paperwhite (5.19.2) and the Oasis
(5.18.2); the other three write only shapes kfxgen already writes, and were
not checked on a Kindle.

**Ruby (#236).** Ruby annotations, such as the furigana over kanji in
Japanese books, ran into their text: `<ruby>漢字<rt>かんじ</rt></ruby>` read
"漢字かんじ". They are now written as Kindle ruby, as Kindle Previewer writes
them, so the reading sits small above its base. `<rp>` fallback parentheses
are dropped, as in Previewer. Ruby in headings and table cells works too,
and a chapter heading with ruby prints once under a contents label that
runs the readings in. Ruby is in 18 of the 21 Japanese books on Project
Gutenberg and in none of the Gutenberg 90. On the Paperwhite, a book with
thousands of readings turns pages slowly and once crashed the reader on
opening the contents; Previewer's own file of the same book does the same,
and a version of the book without ruby is fast. Its speed on the Voyage and
Oasis wasn't recorded.

**A dedication or epigraph after a rebuilt contents listing (#393).** When
kfxgen rebuilt a book's printed contents listing as its Contents page, a
dedication or epigraph in the same file after the listing was lost with it
(pg64317's dedication and epigraph). A block the book marks as a
dedication, epigraph, copyright page or colophon is now kept, on a page of
its own after the Contents page. Unmarked text after a listing is still
replaced, as before.

**Lists of illustrations and tables (#392).** A book's list of
illustrations or list of tables (`epub:type` `loi`, `lot` or `lov`) was
dropped with its page list and landmarks. It is now printed, a heading and
one linked line per entry, as in Previewer. Page lists and landmarks are
still dropped. In a library of 1,373 EPUBs, 26 books have a visible list of
illustrations and 17 a list of tables.

**`rgb()` in percentages (#394).** A colour written in percentages, such as
`rgb(100%, 0%, 0%)`, was not read, and the text kept its parent's colour. It
is now read as Previewer reads it.

## 5.14.0 — Figure widths, clear, nested sidebars and colour

The changes since 5.13.0, each reviewed and converted through real calibre,
with the Gutenberg 90 and a library sample compared before and after each
change. All five were checked on a Kindle.

**Figure widths (#382).** A picture inside a wrapper with a width
(`<div style="width: 60%"><img style="width: 100%"/></div>`, Gutenberg's
usual figure markup) was drawn across the whole page: pg76 had 177
full-page figures. The wrapper is now a container at its width, centred
when both side margins are `auto`, and the picture is sized within it, as
Kindle Previewer writes it.

**CSS `clear` (#381).** An element set to `clear` started beside a floated
picture instead of below it. `clear` is now written as Previewer writes it,
on paragraphs, headings, pictures, rules, boxes and tables.

**Text on dark boxes (#383).** A text colour too light to read against
white was darkened even inside a box with a dark fill, so white text on a
dark box became grey on dark grey. A colour is now measured against the
fill behind it, as Previewer does, and changed only when it can't be read
there. A box filled black is now drawn.

**Nested sidebars and headers (#387).** An `<aside>`, `<header>`,
`<footer>`, `<nav>`, `<main>` or other browser block inside a `<div>` or a
`<section>` ran its headings and paragraphs into one paragraph, and a filled
sidebar in it wasn't drawn. They now keep their paragraphs, headings and
boxes, as in Previewer; about 480 of 1,375 library EPUBs nest one. A
contents listing nested this way is now recognised and replaced by kfxgen's
contents page, like one placed directly in the page. A book that keeps its
own contents listing, because it has no contents page to rebuild, now keeps
the title, copyright and dedication pages that follow the listing; they were
lost.

**Colour names, `hsl()` and transparency (#383).** 23 colour names were
read; all 148 CSS names now are, and `hsl()`. A partly transparent colour
such as `rgba(0, 0, 0, 0.1)` was written at full strength; it is now
blended onto the white page, as a browser shows it there. Previewer writes
the transparency instead. Whether a Kindle draws that isn't known, and the
blended colour looks the same either way.

Not changed: the Voyage doesn't follow a link on a picture wider than about
a third of the page, in Previewer's books too; the Paperwhite does (#385).

## 5.13.0 — Font sizes, drop caps, small caps, colour, floats and WOFF fonts

The changes since 5.12.1, each reviewed and converted through real calibre,
with the Gutenberg 90 and a library sample compared before and after each
change. All five were checked on the Voyage (5.13.6); drop caps were also
checked on the Paperwhite (5.19.2).

**Font sizes (#241).** A paragraph's or a span's CSS `font-size` was
dropped, so small print, large text, `<small>` and `<big>` all came out at
the main text size. Sizes are now written as Kindle Previewer writes them,
against the size most of the book's text has, so the main text still
follows the reader's chosen size. In-chapter headings get their sizes too
(h2 1.5, h3 1.17).

Calibre rescales font sizes to its own steps by default, which turned
pg3011's 0.9em verse into 0.75. **For KFX, sizes are now kept by default,
and `--disable-font-rescaling` turns calibre's rescaling back on** (the
flag's help text is calibre's and still reads the other way). A book whose
saved conversion settings include font rescaling keeps that setting.

**Drop caps (#240).** `p::first-letter { float: left; font-size: 3em }` and
a floated, sized first-letter span came out as a plain or merely larger
letter. They are now Kindle drop caps, dropping through the same number of
lines Kindle Previewer gives them. The Voyage draws at most 3 lines and the
Paperwhite 4, in Previewer's own books too.

**Small caps, capitals, letter-spacing and colour (#239).**
`font-variant: small-caps`, `text-transform`, `letter-spacing` and `color`
were dropped. They are now carried on paragraphs, spans, table cells and
chapter headings. A colour too light to read against white is darkened
until it can be read, keeping its hue, as Previewer does. A `<b>` or `<i>`
whose CSS swaps its emphasis for small caps, spacing or capitals now shows
that effect instead of the bold or italic kept since 5.12.1. A link's own
colour isn't written, as in Previewer; a link inside coloured text takes that
colour.

**Floated images (#243).** A picture floated left or right sat above its
text. The text now wraps beside it, for a floated `<img>` and for a floated
wrapper holding only the picture. Not floated: a floated figure with a
caption (the picture and caption stay one above the other), and a linked
picture, because the Voyage ignores the link on a floated picture, in
Previewer's books too. `clear` isn't read yet.

**WOFF and WOFF2 fonts (#245).** A font shipped only as WOFF or WOFF2 was
skipped, and the text fell back to the Kindle's own font. It is now unpacked
to TrueType/OpenType and embedded like any other; a TTF or OTF copy is still
preferred. 22 of 1,375 library EPUBs ship their fonts this way. Kindle
Previewer embeds no font for a WOFF source. Unpacking is capped, so a
damaged or hostile font is skipped rather than exhausting memory.

## 5.12.1 — Contents nesting, page breaks and emphasis fixes

The changes since 5.12.0, each reviewed and converted through real calibre,
with the Gutenberg 90 and a 50-book library sample compared before and after
each change. All six were checked on the Voyage (5.13.6); the Paperwhite was
not checked.

**Bold or italic tags set back to normal (#362).** `<b>` or `<strong>` with
`font-weight: normal`, and `<i>` or `<em>` with `font-style: normal`, still
came out bold or italic. The book's CSS now wins. A tag whose CSS swaps its
emphasis for small caps, wider letter-spacing or a text-transform keeps its
bold or italic, so its words still stand out until kfxgen can draw those
effects (#239).

**Contents entries no longer each start a page (#363).** Every contents
entry started a new page, so a book whose contents list each line of its
title page (pg3011) showed one line per page. An entry now starts a page
only at the start of its file or where the book's CSS breaks the page. Other
entries are places within the page, still listed in the contents pane and on
the Contents page, and they land on their own line. Scenes and sub-sections
that the book runs on now run on too: in pg100, a scene follows the one
before it within an act instead of starting a new page (1,171 sections
become 347).

**Nested contents (#313).** The contents pane and kfxgen's Contents page
listed every entry at one level. Sections now sit under their chapters in
the contents pane, as in Kindle Previewer's output, and the Contents page
indents each level. Of the Gutenberg 90, 49 books now have nested contents.

**Text above a printed contents list (#369).** When kfxgen rebuilt a book's
printed contents list as its Contents page, a line above the list was lost
with it: pg3011's date line, "1883". That line now keeps its own page and
contents entry.

**Paragraph bold and italic without embedded fonts (#367).** A paragraph
made bold or italic by its CSS, an in-chapter heading such as `<h3>`, and a
bold table cell came out regular in books without embedded fonts. They are
now bold and italic either way, as Kindle Previewer writes them. Text that
the CSS sets back to normal inside them stays normal: pg100's character
names inside italic stage directions are upright.

**Emphasis inside chapter headings (#366).** kfxgen prints each chapter's
heading from its contents label, so `<h1>The <i>Harbour</i></h1>` lost its
italic. The heading now keeps the book's own italic, bold and underline.

## 5.12.0 — Bold, italic, lines and code from the book's CSS

The changes since 5.11.1, each reviewed and converted through real calibre.
The text-style changes (#312, #237, #242) were compared before and after on
the Gutenberg 90 and a 50-book library sample, with body text identical in
all 140 books. All five were checked on the Voyage (5.13.6).

**Bold and italic set by CSS (#312).** A span made bold or italic by the
book's stylesheet (`span.Strong { font-weight: bold }`) came out regular, and
so did the only paragraph in a table cell, such as a styled column heading.
They are now bold and italic, with or without embedded fonts. CSS that sets
text back to normal inside bold or italic is followed too: pg100's character
names, set upright inside italic stage directions, are upright again (1,056
of them). A weight written as a number (`font-weight: 700`) was read as
normal everywhere, because calibre reports it converted (as 299.197); it now
counts as bold.

**Strike-through and underline (#237).** `<s>`, `<del>`, `<strike>` and CSS
`line-through` came out as plain text, so a deleted word read as if it
still stood; `<u>`, `<ins>` and CSS `underline` lost their line. Both are now drawn, as
Kindle Previewer writes them. A book's `text-decoration: none` is followed,
so Gutenberg's transcriber corrections (`<ins>` with no line in its CSS) stay
plain. Links that a book's CSS underlines, as Gutenberg's stylesheet does,
are now underlined, as in Previewer's output.

**Monospace for code (#242).** `<code>`, `<kbd>`, `<samp>`, `<tt>`, `<pre>`
and CSS `font-family: monospace` came out in the body font, so a command read
like an ordinary word. They now use the Kindle's fixed-width font, or the
book's own embedded code font when it has one. Gutenberg verse that its CSS
sets fixed-width (`.pgmonospaced`) is now fixed-width too, as in a browser.

**Pictures that are links (#355).** Tapping a picture wrapped in a link
turned the page; it now follows the link, so a thumbnail opens its full-size
picture, with Back returning to it. In pg12082, all 237 linked pictures now
land on their target.

**Books of pictures only (#357).** A book with no text declared a text
capability anyway, which KFX Input reported as a structure error. It now
declares none, as KFX Input's own conversion does. Books with text are
unchanged, as the capability is only left out when there is no text (the
Gutenberg 90 are byte-identical through the test shim).

## 5.11.1 — Long paragraphs, reading progress and chapter titles

The changes since 5.11.0, each reviewed and converted through real calibre,
with the Gutenberg 90 and a 200-book library sample compared before and
after each change. Long paragraphs (#226), a picture before a chapter's
title (#346) and long table cells (#348) were checked on the Voyage
(5.13.6), and reading progress (#227) on the Paperwhite (5.19.2).

**Long paragraphs stay whole (#226).** A paragraph over 2,000 characters was
cut every 2,000 characters, often inside a word, and the Kindle drew each
piece as a new paragraph ("some clot", then "hes, and all my shoes"). It is
now one paragraph, as Kindle Previewer writes it. In the Gutenberg 90, 4,096
cuts are gone, 2,515 of them inside a word. A link into a long paragraph
lands where it did, and one that crossed a cut is one link again.

**Reading progress follows the text (#227).** The progress percentage
followed the number of paragraphs passed, not the amount of text, so a
section of many short paragraphs (notes, tables, lists) read far too early
or too late: a notes section at 83% of the text showed 59%. Reading
locations now fall every 110 positions (about 110 characters of text; a
picture or a chapter start counts as one), as KFX Input builds them for a
Kindle Previewer book, and the percentage follows the text. Location
numbers in Go To change with it.

**Long table cells (#348).** A one-column table whose cell runs over 2,000
characters is now a table, and the cell pages through like a paragraph. A
table of two or more columns with such a cell is still laid out as
paragraphs, because the Kindle's table zoom fits the whole table on one
screen, where a long cell can't be read.

**Chapter titles (#344, #346).** A chapter title in a table inside a box
prints once instead of twice. A chapter that opens with a picture and then
its title prints the title once, under the picture, as the book and Kindle
Previewer have it, instead of once above the picture and again below it.

## 5.11.0 — Scene breaks, verse and text that printed wrong

The changes since 5.10.0, each reviewed and converted through real calibre,
with the Gutenberg 90 and a 200-book library sample compared before and after
each change. Scene breaks drawn as rules (#230) were checked on the Voyage
(5.13.6), and non-breaking spaces (#244) on the Paperwhite (5.19.2), search
included.

**Scene breaks (#230, #326).** An `<hr>` is drawn as a horizontal rule, as
Kindle Previewer draws it, with its margins above and below; a rule at a
chapter's start or end is left out, since the page break already separates
chapters, and one under a chapter's heading is kept. An `<hr>` that draws
nothing, a blank-line paragraph (`<p>&nbsp;</p>`, `<p><br/></p>`) and a gap
set only by CSS margins become space above the next paragraph. A margin
counts as a break only where it stands out: at least 1.5em and twice the
book's usual gap between paragraphs, with ordinary gaps on both sides and no
heading beside it, so a book that spaces every paragraph keeps kfxgen's
spacing. In the Gutenberg 90, 688 rules in 54 books; Sherlock Holmes
(pg1661) gets its eight scene breaks back.

**Verse and lines (#233, #331, #244).** A line of verse written as a
`display: block` span starts its own line instead of running into the next
("AB"). Verse, indexes, cast lists and numbered lists written one `<p>` per
line with no gap between are no longer double-spaced, while a stanza's first
line keeps its space, so stanza breaks show; prose written the same way
keeps kfxgen's spacing, apart from the odd run of short lines of dialogue.
Non-breaking spaces are kept as written: the indent a book sets with them
(verse, letters, stage directions) shows, and one between words keeps them
on one line; a Kindle search for "Mr. Smith" still finds "Mr.&nbsp;Smith".

**Hidden content stays hidden (#232, #256).** Content the book hides with
the `hidden` attribute or `display: none` is no longer printed: page markers
that read "harbour12" mid-sentence, screen-reader text, hidden duplicates of
footnotes, transcriber's notes about hovering a mouse cursor, and page
numbers a book hides on Kindles (`@media amzn-kf8`). Links into hidden
content still land where it was. Text a book shows only through a
width-based media query stays hidden, since calibre doesn't evaluate those
(one sentence in the Gutenberg 90).

**Contents and links (#329, #335, #338).** calibre renames classes when it
prepares a book, and plain paragraphs could arrive as `class="toc"` and be
dropped as a contents listing; kfxgen now tells a listing by the book's own
class, and two library books regain 146,392 and 35,141 characters of text. A
book that gets no Contents page of kfxgen's keeps its own printed contents
with working links (Moby-Dick's 135). A link to an id at the very end of a
file lands at the start of the next file, where the chapter it names begins,
instead of one page early; in the Gutenberg 90, 411 more links work and none
are lost.

**Chapter titles (#330, #285).** A part page whose heading and subtitle sit in
a table is no longer replaced by the Contents page. A table of contents that
labels each entry with a generated file name (`split_003`) no longer prints it
as the chapter's heading; the chapter takes its own heading as its title
instead, when it opens with one.

## 5.10.0 — Boxes, links and text that went missing

The changes since 5.9.0, each reviewed and converted through real calibre.
Boxes, indents and nested tables (#238, #310, #263), definition lists and
tables with an `epub:switch` (#229, #315), and four of the link and text fixes
(#278, #277, #280, #231) were also checked on a Kindle; nested boxes,
definition lists and the switch tables on the Voyage (5.13.6), whose firmware
is the oldest.

**Boxed sidebars and callouts (#238, #310).** A sidebar, tip or callout with
a border or a background is drawn as a box, as Kindle Previewer draws it:
the border, the fill, padding and side margins, with the spacing kfxgen's
paragraphs use above and below. A box can hold a table, a picture or another
box, and text written straight in a bordered `<div>` is boxed too. In a
sample of 200 library books, 2,082 boxes in 68 books; in the Gutenberg 90,
181 boxes.

**Indents from containers (#238).** An indented `<div>`, `<blockquote>` or
sidebar indents its paragraphs, nested indents add up, and the indent is a
share of the page as Previewer writes it, so it doesn't grow with the text
size.

**Links that land (#278, #291, #277, #317).** Links to a percent-encoded id
(`#fn%3A1`) or into a page with no text land; ids of a picture the book
doesn't hold still take links; a note's return link lands on its marker
after the chapter title is cut from the paragraph; and a link inside a link
(which the WordDumb plugin writes) takes the inner target, the same on every
conversion.

**Text no longer lost (#280, #231, #229, #234).** Text written straight
into `<body>` is kept; words an SVG draws over a picture follow it;
definition lists are one paragraph per term and definition instead of run
together, with bullets and numbers inside a definition kept; and an
`epub:switch` shows only its default branch, so a maths book no longer prints
each equation twice.

**Chapters and contents (#225, #304, #318).** In a book with no table of
contents of its own, notes no longer become chapters, and chapters take their
file's heading as their title instead of "Section N"; and the chapter title is
cut from the text only between words, so a short title can't cut into the
first word (in Chinese and Japanese, which put no spaces between words, the
cut works as before).

**Tables (#263, #315).** A table inside a table, and a table with an
`epub:switch` in a cell, are written as native tables.

## 5.9.0 — Tables finished

This release completes the native Kindle tables first shipped in 5.8.9 (#219).
The table changes were compared against Kindle Previewer 4.0.1's own output,
and the visible ones checked on Kindles: a Paperwhite (5.19.2), a Voyage
(5.13.6) and an Oasis (5.18.2.1.1).

**Pictures in cells (#262).** A table with a picture in a cell stays a Kindle
table instead of falling back to one paragraph per row: each picture sits in
its cell at its own size, its caption beside it. In the library sample this
brings back 645 tables in 103 books; in the Gutenberg 90, 26 tables in 6
books.

**Borders (#264).** Tables and cells draw the book's borders: the `border`
attribute, CSS borders on the table or on any cell (style, width and colour,
per side), and, when the table's borders are collapsed, borders on rows and
row groups.

**Column widths (#264).** Percentage column widths from `<col>` or from the
cells are kept, as is a percentage table width.

**Padding (#264).** A cell's own padding is kept.

**Vertical alignment (#269).** A cell keeps its `vertical-align` (top,
middle, bottom), from its own CSS, its row or row group, or the `valign`
attribute. Cells were always centred before.

**Zoom button (#272).** One-column tables, such as boxed poems, no longer
show the zoom button. Every table of two or more columns keeps it: without
it the Voyage lost the columns of plain 2- and 3-column tables.

**Cell text (#279).** Text either side of a block inside a cell no longer
runs together ("cellonecelltwo").

**Cleaner files (#281).** Many books carried an unused paragraph style,
which Kindle's own decoder reports as an error (53 of the Gutenberg 90
through real calibre); it is no longer written. Formatted words inside
cells no longer carry an alignment they can't use.

**Outside tables:**
- HTML comments and processing instructions are no longer printed as text
  ("H2 anchor" in Gutenberg books) (#252).
- A contents listing that ends where the next chapter starts no longer
  replaces that chapter (#276).
- Unlisted back pages no longer print their file name as a heading or appear
  by file name on the Contents page (#275).

**Known limits:**
- **Table and column sizes are the Kindle's.** A table's overall width
  follows its content: a table set to `width: 100%` still takes only the
  width it needs. A column is never narrower than its longest word, so in
  portrait narrow columns often come out equal. Kindle Previewer writes the
  same values, so Amazon's books behave the same.
- **Only top and bottom padding shows.** On the Voyage and the Paperwhite,
  left and right padding has no visible effect in any unit.
- **Widths in px or em are not kept,** only percentages: Kindle Previewer
  turns absolute widths into percentages by laying the page out, which
  can't be reproduced.
- **A table inside a table** still makes the outer table one paragraph per
  row (#263). The library sample has 10 such tables in 3 books.
- **Red and other colours** are written but show as grey on e-ink.
- **Some borders are not drawn:** the `rules` and `frame` attributes, and the
  border of a second `<tbody>` (it joins the first).
- From earlier releases, unchanged: notes becoming chapters in a book with
  no table of contents (#225); progress following the paragraph count
  (#227); hidden page-number markers printed mid-sentence (#256); a
  paragraph holding only a missing picture losing its link target (#291).

## 5.8.12 — Notes read as notes

**Changed (#268, #273): notes laid out as a table are written as one
paragraph per note.** Many books converted by calibre from MOBI or AZW3 lay
out their endnotes as a two-column table: the note's number, then the note.
Since 5.8.9 these were Kindle tables, and in a Kindle table the number sits
beside the middle of a long note. Compared on the Paperwhite with the same
book written both ways, the paragraphs read better: each note starts on its
own line with its number at the start. Such a table is now written as one
paragraph per note, as in 5.8.8, and every note link still lands on its own
note.

A table counts as notes when:
- every row has two cells, and there are at least three rows;
- every first cell is a note marker: a number, a roman numeral or a
  symbol such as `*`, `†` or `‡`, optionally bracketed or followed by a
  full stop;
- **the book links into it:** at least 80% of its rows are link targets
  from elsewhere in the book.

The last condition is what tells notes from look-alikes. A contents table
has the same shape, but its links point out to the chapters (pg6133), and
nothing links into a data table or a numbered list set as a table. These
stay Kindle tables. The issue first proposed "a link in every first cell";
measured on the test sets, that rule matched pg6133's contents table and
missed one book's notes, which have no back-links.

**Known limits:**
- **A contents table that the chapters link back to,** and that isn't
  marked as a contents listing, would be taken for notes and written as
  paragraphs. Neither test set has one.
- From earlier releases, unchanged: images in cells (#262), nested tables
  (#263), CSS borders and widths (#264), a list item holding only a table
  (#265), vertical alignment in cells (#269), and every Kindle table showing
  the zoom button, one-column boxes included (#272); notes becoming chapters in
  a book with no table of contents (#225); progress following the paragraph
  count (#227); hidden text and HTML comments printed (#256, #252).

**Checks:**
- **Tests:** the rule's positive and negative cases, including pg6133's
  contents shape, notes without back-links, the 80% threshold, words that
  look like roman numerals, and percent-encoded ids. The book-wide link pass
  is tested end to end, and a calibre-gated test runs a notes book through
  real calibre. Default suite 1,361 passed; `tier3_strict` 16 (every golden
  byte-identical); calibre-gated tests pass.
- **Gutenberg 90 against 5.8.11:** byte-identical, through the test shim
  and through real calibre 9.14.0. No Gutenberg table is linked into, so
  none changes.
- **Library sample** (the 8 books with a notes-shaped table the book links
  into, through the shim): 32 notes tables become paragraphs; words
  identical in all 8 books; 9,186 links in both builds, none unresolved.
- **Speed:** the check takes 0.04 s on a 5,000-row notes table.

### Device verification

`research/make_notes_table_sideload.py` builds "Notes Table New" (this
release) and "Notes Table Old" (5.8.11) from one invented book. Firmware is
the last version recorded for the device, not re-read.

| Device | Firmware | Check | Result |
|---|---|---|---|
| Voyage 7th gen (2014) | 5.13.6 | notes in calibre's layout and notes without back-links; note links and a back-link; a contents table, a data table and a numbered list; the TOC | pass: notes read as paragraphs, each starting with its marker; every link lands; the three other tables stay tables |
| Oasis 10th gen (2019) | 5.18.2.1.1 | the same checks, on "Notes Table New" | pass: notes read as paragraphs, each starting with its marker; references 1, 5 and 8 and the *, † and ‡ notes land on their own notes; the "4." back-link returns; the contents, data and list tables stay tables; all 6 TOC entries open |

The Paperwhite was not run on this book. It showed the same paragraph
layout on the #223 book in the comparison above.

## 5.8.11 — Poems and notes inside tables

**Fixed (#261, #267): a table cell holding several paragraphs ran them
together.** A table whose cell held more than one block (paragraphs, a
heading, a list) was written as one paragraph per row, and that row path
joined the whole cell into one paragraph. In pg21053, whose tables box
poems, each poem read as one run-on paragraph, heading and line numbers
included: "1 Mein. Du bist mein, ich bin dein: Des sollst du gewiss sein.
Du bist beschlossen In meinem Herzen. 5 Verlore…". Such a table is now a
Kindle table, and each block in a cell is its own paragraph: every verse
line, heading and line number on its own line, and list items with their
markers.

This is the structure Kindle Previewer 4.0.1 writes for pg21053: a cell
holding blocks is a container (`$269`) of one text entry per block.

**Also changed:**
- **Pictures in cells:** a table whose cell holds a picture still keeps one
  paragraph per row (#262). That now includes a picture drawn as a CSS
  background, which inside a paragraph cell would otherwise have been
  written as raw placeholder text.
- **Long cells:** the 2,000-character limit now applies to each paragraph
  in a cell, not to the whole cell. In pg21053 this also removes 28 of 34
  places where a long paragraph was cut mid-word (#226).
- **Lists in cells** now show their markers ("1.", "•"), which the row path
  dropped.
- **The table warning** no longer gives "several paragraphs in a cell" as a
  reason.

**Tests:** the weekly corpus sweep counts links and pictures at every depth
(#270). Since #251 it had counted only the storyline's top level, so in
today's Gutenberg edition of pg1342 it saw none of the 101 links, all held
in two tables. On 5.8.10 all 101 links were there and resolved.

**Known limits, all tracked under #219:**
- **Still written as rows:** images in cells (#262), nested tables (#263),
  tables over 24 columns, and a cell paragraph over 2,000 characters.
- **The row path** still joins a cell's blocks with no space when the
  source has none between the tags ("Mein.Du"). pg21053 has spaces there.
- **CSS borders, padding and widths** (#264); **vertical alignment** in
  cells is always centred (#269); **a list item holding only a table**
  loses its number (#265).
- **Notes laid out as a two-column table** (number | note, as in calibre's
  MOBI→EPUB books) are a Kindle table, not paragraphs (#268).
- From earlier releases, unchanged: notes become chapters in a book with no
  table of contents (#225); progress follows the paragraph count (#227);
  hidden text and HTML comments are printed (#256, #252).

**Checks:**
- **Tests:** default suite 1,340 passed; `tier3_strict` 16 (a new
  `table_paragraph_cells` golden; every other golden byte-identical); tier 2
  79, including a round trip through KFX Input that gives back each cell
  holding its paragraphs; calibre-gated tests 43, including the CSS
  background picture through real calibre.
- **Gutenberg 90 against 5.8.10, through the test shim and through real
  calibre 9.14.0:**
  - 88 of 90 books byte-identical;
  - tables 510 Kindle tables / 157 rows → 640 / 27 (129 tables in pg21053,
    1 in pg22120);
  - text in reading order identical in all 90 books.
- **Library sample, 369 books** (measured in the #267 review, through the
  shim): 584 more Kindle tables; 518,751 links in both builds, none
  unresolved; reading-order text identical in 349 books, and in the other
  20 the only additions are list markers.

### Device verification

"Table Gate Native" from `research/make_table_sideload.py`. Firmware is the
last version recorded for each device, not re-read.

| Device | Firmware | Check | Result |
|---|---|---|---|
| Voyage 7th gen (2014) | 5.13.6 | a 60-line poem in a one-column table; a list in a cell; links from chapter 1 to line 50 of the poem and to a note in a notes cell | pass: every line on its own line, all 11 line numbers present, nothing lost paging; 1., 2., 3.; both links land |
| Paperwhite 11th gen (2021) | 5.19.2 | the poem table and the list in a cell | pass |
| Oasis 10th gen (2019) | 5.18.2.1.1 | — | not run |

The poem table opens in the Kindle's zoomable table view, as every Kindle
table has since 5.8.10, and pages normally.

## 5.8.10 — Tables read on every Kindle

**Fixed (#254, #260): the Voyage and the Oasis squeezed tables until words
broke a character per line.** Kindle Previewer writes two properties on every
table, which mark it for the Kindle's table viewer (`$629`, `$630`), and
declares the `yj_table_viewer` feature. kfxgen wrote neither. Without them the
Voyage 5.13.6 and the Oasis 5.18.2.1.1 squeezed even 8-column tables until a
long word broke one character per line, and in a 24-column table only the
first column could be read. With them, both laid out every table from 8 to 24
columns, and the Paperwhite 5.19.2 did too. Every Kindle table now carries the
two properties, and a book with one declares the feature. A book without a
Kindle table is byte-identical to 5.8.9.

**Changed: tables up to 24 columns are Kindle tables.** The limit was 8
columns in 5.8.9. Wider tables are still written as one paragraph per row:
nothing wider was checked on a device, and the text would be too small to
read. In the Gutenberg 90 this moves 5 tables from rows to Kindle tables
(510 Kindle tables, 157 rows). In the library sample checked in the #260
review, it moves 67 tables in 18 books (4,061 Kindle tables).

**How it was found.** The #254 spike compared Kindle Previewer's output with
kfxgen's:
- **Previewer 3.106 and 4.0.1** put the viewer properties on every table,
  whatever its width. They write column widths only when the book's CSS sets
  them, never from the content.
- **Previewer 3.106** also gave 17- and 24-column tables an image of the
  whole table, for devices without one feature (`$751`). kfxgen doesn't do
  this.
- **Previewer 4.0.1** won't make a KFX book with a table over 15 columns. It
  writes an old MOBI instead.

A spike pair then showed the effect on all three Kindles: the same book with
and without the properties.

**Known limits, all tracked under #219:**
- **These tables are still written as rows:** cells holding several
  paragraphs (#261; 130 of the 157 remaining in the Gutenberg 90), images in
  cells (#262; the other 27), nested tables (#263; none in either test set),
  and tables over 24 columns.
- **CSS borders, padding and column widths** are not written (#264).
- **A list item whose only content is a table** loses its list number (#265).
- **Text size.** Some real tables of 9 to 17 columns show small text in
  portrait. Landscape is easier, and at 17 columns the text shrinks to fit.
- From 5.8.9, unchanged: notes become chapters in a book with no table of
  contents (#225); progress follows the paragraph count (#227); hidden text
  and HTML comments are printed (#256, #252).

**Checks:**
- **Tests:** a test that every Kindle table carries both properties; tests
  that the feature is declared exactly when a table is written, including a
  book whose only table is cut as its chapter title (#260 review); the column
  limit's boundary at 24/25. Each was seen failing on code without the
  change, or, for the no-table test, with the feature always declared.
  Default suite
  1,307 passed; `tier3_strict` 15, where only `table_cells` and
  `table_layout` change; tier 2 through KFX Input 73; calibre-gated tests 42.
- **Gutenberg 90 against 5.8.9:**
  - **Real calibre 9.14.0, at fd24362 (before the review fix):** all 180
    conversions succeed. Words are identical in all 90 books, the 56 books
    without a Kindle table are byte-identical, and every table carries the
    properties.
  - **The test shim, after the review fix:** the same results, and in all 90
    books the feature is declared exactly when a table is written.
- **Library sample, 343 books** (measured in the #260 review, before the
  review fix): words identical in every book; all 4,061 Kindle tables carry
  the properties; 495,852 links, none unresolved, none landing on a table
  container.

### Device verification

Firmware is the last version recorded for each device, not re-read. The
spike pair was "Spike254 Native" and "Spike254 Viewer", built from 5.8.9
with the limit lifted. The gate pair was "Table Gate Native" and
"Table Gate Rows", built by `research/make_table_sideload.py` at fd24362.

| Device | Firmware | Check | Result |
|---|---|---|---|
| Voyage 7th gen (2014) | 5.13.6 | spike pair, 11 tables of 8–24 columns, with and without the properties | with: every table readable; without: words broken a character per line, 24 columns cut off |
| Oasis 10th gen (2019) | 5.18.2.1.1 | spike pair | only the file with the properties acceptable, for every table |
| Paperwhite 11th gen (2021) | 5.19.2 | spike pair, file with the properties | every table correct |
| Voyage 7th gen (2014) | 5.13.6 | gate pair, short check: TOC button and jumps, a note link, embedded fonts in cells, 24 columns, long words in 8 columns, a link inside a cell | pass |
| Oasis 10th gen (2019) | 5.18.2.1.1 | gate pair: the 25-column table | written as rows, every value readable |
| Paperwhite 11th gen (2021) | 5.19.2 | gate pair: a link inside a cell opens its note, not a table view; selection and dictionary in a cell | pass |

Not checked on the gate pair: the 2,000-row table, search and progress. All
three passed in 5.8.9's gate on the earlier structure.

## 5.8.9 — Tables with columns

**New (#219, #251): simple tables are real Kindle tables.** In 5.8.8 each
table row was its own paragraph, so columns didn't line up. A table is now
written as a Kindle table with rows and columns, in the structure Kindle
Previewer 3.106 writes. Supported:
- header cells, `colspan` and `rowspan`;
- each cell's own text alignment;
- links into rows and cells;
- calibre's MOBI→EPUB notes tables, with each note link landing on its own
  note (#223);
- embedded fonts, with bold and italic cells in the matching face (#50);
- a caption, written as paragraphs before the table, as in 5.8.8.

5.3.0's nested structure removed the Kindle's TOC button. This one doesn't:
the TOC button and TOC jumps work on all three test Kindles (below).

**Tables that still use 5.8.8's rows.** These fall back to one paragraph
per row:
- **more than 8 columns.** The Voyage and the Oasis squeeze a 24-column
  table until it can't be read (#254);
- an image or a nested table in a cell;
- a cell holding more than one paragraph, or over 2,000 characters;
- hidden or contents-listing rows and cells, and other unusual markup.

In the Gutenberg 90, 505 tables are written as Kindle tables and 162 fall
back: 130 with a cell holding more than one paragraph, 27 with an image in a
cell, and 5 over 8 columns. None falls back for any other reason. (Counted
on the release code through the test shim; #251's 510 and 157 were from
before the 8-column limit.)

**Off switch.** Check **Write tables as one paragraph per row** under
Preferences → Plugins → kfxgen → Customize, or use
`--kfxgen-disable-native-tables` per conversion. Tables are then written as
in 5.8.8, except for the cell-alignment fix below.

**Fixed (#224, #255): a table written as rows lost its cells' alignment.**
In 5.8.8 a row took its table's alignment. When every cell in a row has the
same alignment, the row now takes that. For example, pg22210's picture
captions are centred under their pictures again, as in 5.8.7. In the
Gutenberg 90 with native tables on, this changes 275 rows in 7 books, and
nothing else. With the off switch every table is rows, so it reaches far
more: against 5.8.8 through real calibre 9.14.0, alignment differs on 3,472
KFX entries in 18 books, and nothing else differs (measured in the #258
review).

**Fixed (#223): numbered notes ran together on the notes page.** The table
layout was fixed in 5.8.8. For this release, every layout the issue lists
was checked through real calibre 9.14.0: Markdown footnote lists, `aside`
endnotes, `doc-endnotes` lists, `<p>` and `<div>` entries, and calibre's
notes tables. Each gives one paragraph per note, and every note link lands
on its own note.

**Logging (#259).** A book with Kindle tables logs one line with their
count. The 5.8.8 warning now counts only tables written as rows, and says
why: native tables are turned off, or the tables could not be laid out as
Kindle tables. 5.8.8's "KFX output has no table layout yet" is gone.

**Known limits, all tracked:**
- **Wide tables** (#254). Over 8 columns, a table is still rows. 8 is the
  widest table checked on all three devices, with short words in every
  column. A real 8-column table with one column of long words has not been
  checked, and the Voyage squeezed such a column until names split in real
  10- and 13-column tables.
- **Not written:** borders, padding and widths from CSS, images in cells,
  nested tables, and cells holding several paragraphs (#219).
- **A list item whose only content is a table** loses its list number.
- **Notes become chapters in a book with no table of contents** (#225). When
  a book has no NCX, calibre adds the note links to the table of contents
  it generates, and notes laid out as a table or as plain `<p>`/`<div>`
  entries each become a chapter titled with the note number. Native tables
  don't change this. Books with a table of contents are not affected.
- **Progress** (#227). The percentage follows the number of paragraphs, so a
  long table counts for a lot. The cause predates this release.
- **Hidden text and HTML comments are printed** (#256, #252). Both predate
  this release, and both reach tables: a table with a hidden cell falls back
  to rows, and the row prints that cell's text; a comment inside a cell is
  written into the cell.

**Checks:**
- **Tests:** default suite, `tier3_strict` (every golden file without a
  table is byte-identical; `table_cells` changes and `table_layout` is new),
  tier 2 through KFX Input, and the calibre-gated table tests on calibre
  9.14.0, which cover both native tables and rows.
- **Gutenberg 90 against 5.8.8, through real calibre 9.14.0:** text,
  chapter titles and chapter lengths are identical in all 90 books, and all
  513,839 paragraphs outside tables keep their text and style. All 74,578
  links resolve, and none targets a table container. KFX Input decodes the
  10 books with the most tables with the same table, row and cell counts as
  their EPUBs. These numbers were measured for #251 at 23d145a and not
  rerun after its review fixes.
- **#255 against `main`, through real calibre 9.14.0:** text, entries,
  sections, TOC, links and anchors are identical in all 90 books; only the
  275 rows above change.

### Device verification

The table checks used an A/B pair with distinct titles, "Table Gate Native"
and "Table Gate Rows", built by `research/make_table_sideload.py` through
real calibre. The #255 check used pg22210. Firmware is the last version
recorded for each device.

| Device | Firmware | Check | Result |
|---|---|---|---|
| Paperwhite 11th gen (2021) | 5.19.2 | TOC button and jumps; rows, columns and spans; 60-row, 8-column and 24-column tables; 10 note links; links to cells and tables; fonts; formatted cells; search in a cell; a 2,000-row table; progress | pass |
| Voyage 7th gen (2014) | 5.13.6 | the same checks | pass, except the 24-column table: columns 2–24 drawn with almost no width |
| Oasis 10th gen (2019) | 5.18.2.1.1 | TOC, links, spans, the 8-column table | pass; the 24-column table failed as on the Voyage |
| Oasis 10th gen (2019) | 5.18.2.1.1 | the 24-column table after the 8-column limit | pass: written as rows, every value readable |
| Oasis 10th gen (2019) | 5.18.2.1.1 | #255: pg22210's picture captions and stamp table | pass: centred under the pictures |

Not checked on the Oasis: fonts, search, the 2,000-row table and progress.
All four passed on the Paperwhite and the Voyage.

## 5.8.8 — Tables read row by row

**Fixed (#219, #221): a table came out as one run-on paragraph.** Every row
of a table ran together, for example `Year A B 1 100 200 2 110 220`, so a
reader couldn't tell which values belonged to which row. Each row is now its
own paragraph. Within a row, cells stay separated by a space, as since #128.

Columns still don't line up. Real table layout needs table containers nested
inside the storyline, and kfxgen's storyline is flat on purpose: nesting it
in 5.3.0 removed the Kindle's TOC button. #219 stays open for that.

**Fixed (#223): note links in calibre's MOBI→EPUB notes tables landed on the
next note.** These books lay out their endnotes as a table, one row per
note, and put each note's link target *after* its own row. kfxgen gave that
target to the following row, so every note link pointed at the next note.
While the table was one run-on paragraph that stayed hidden: the Kindle
lands a link at the start of its paragraph, which held many notes. A table whose link targets follow its
rows is now recognised, and each target stays with its own row. In the book
behind #223, 871 of 871 note links now land on their own note. Tables laid
out the other way, with each target before its row, are unchanged.

**New: a warning when a book has tables.** Conversion logs one line per book,
for example "12 tables in 3 files written as one paragraph per row: KFX
output has no table layout yet, so columns do not line up (#219)". Tables
dropped along with a contents or title page are not counted. 35 of the 90
Gutenberg test books warn.

**Also changed by the row split:**
- **Contents listings:** a table, or a row, header, body, footer or caption
  inside one, that is marked as a contents listing (`class="toc"`,
  `epub:type="toc"` or `role="doc-toc"`) is now discarded like any other
  printed contents listing (#132). No book in the test sets has one.
- **Embedded fonts:** in a book that embeds its own fonts, table rows now use
  the book's font, and its bold face when the table is bold. In 5.8.7, table
  text had no font set, so it drew in the Kindle's own font.
- **Alignment:** a row takes `text-align` from its table, for example a
  centered table centers its rows. A table's indent and margins don't reach
  its rows.

**Known limits, all tracked:**
- **Cell alignment is lost** (#224). A row takes its table's alignment, so
  some tables looked better in 5.8.7. On the device, pg22210's two-photo
  table had its names centered under the pictures in 5.8.7; now they're one
  left-aligned line.
- **Tables that need columns** (#219). A two-column comparison, or a list of
  number, title and page number, reads as one sentence per row.
- **`rowspan`** (#219). A value that spans rows appears only in its first
  row.
- **A table's own left margin** (#219). It is not kept, as in 5.8.7.
- **Progress** (#227). On the Paperwhite, the progress percentage follows the
  number of paragraphs, not the amount of text, so a book with many table
  rows now reads lower than before at the same place. The cause predates this
  release.
- **Long paragraphs** (#226). A paragraph over 2,000 characters is still cut
  into pieces, often mid-word. The cause predates this release.

**Checks:**
- **Gutenberg 90 (test shim):** no text lost, and all 8,723 chapters keep
  their titles and lengths.
- **Real calibre 9.14.0, main against the branch (#222):**
  - the 513,636 paragraphs outside tables keep their style;
  - `text-align` is the only property that reaches a row.
- **Golden files:** only `table_cells` changes.
- **New calibre-gated test:** `tests/integration/test_calibre_table_rows.py`
  covers row styles, embedded fonts and note-link landing. It is local-only,
  since CI has no calibre.

### Device verification

**On the Kindle Paperwhite 11th generation (2021), firmware 5.19.2**, the last
version recorded for it; the firmware was not re-read for these runs. Each
check compared an A/B pair with distinct titles, built from one source:

| Device | Firmware | Check | Result |
|---|---|---|---|
| Paperwhite 11th gen (2021) | 5.19.2 | each table row on its own line; TOC jumps, page turns and progress through a multi-page table; a link into a table row | pass |
| Paperwhite 11th gen (2021) | 5.19.2 | #223's notes book: note references land on their own note (5.8.7 landed at the start of a run-on block of many notes) | pass |
| Paperwhite 11th gen (2021) | 5.19.2 | a book with embedded fonts: table rows in the book's regular and bold faces (5.8.7 used the device font) | pass |
| Paperwhite 11th gen (2021) | 5.19.2 | pg22210 and pg28428 through real calibre: rows separate; cell alignment lost in places (#224) | as expected |

The Oasis and the Voyage were not run. An Oasis run is planned for #227. The
six-item release checklist was not rerun for 5.8.8.

## 5.8.7 — The cover fills the screen

**Fixed (#217): the cover was drawn as an ordinary page, inside the margins.**
A KFX marks its cover with a landmark, and the Kindle draws the page it names
as a full-screen cover: scaled to the screen and outside the reader's margin
setting, which is how a book bought from Amazon shows its cover. kfxgen wrote
that landmark but pointed it at the first chapter, labelled with the chapter's
title, so the real cover sat inside the margins like any other page. At the
widest margin setting that is a wide white border. The landmark now names the
cover page, as Kindle Previewer does.

**How it was found.** #160 had changed the cover section to the shape Amazon
emits, and no device showed a difference. Its author, kmnkv1, pointed out that
no pass had tested Amazon's complete shape. Decoding a Kindle Previewer 3.106
build of the same book showed the cover section and the cover image's style
were not what differed; the landmark was. On the device, fixing the landmark
alone was enough, and #160 was closed unmerged.

**Nothing else changes.** Only a book with a cover is affected, and only its
navigation (`$389`): the cover landmark moves from the first chapter to the
cover page. A book with no cover is byte-identical to 5.8.6. Of the 13 golden
files, the two with a cover change in that one fragment and the other 11 are
identical. The 90-book corpus was not run for this release.

### Device verification

**The device claim rests on the Kindle Paperwhite 11th generation (2021),
firmware 5.19.2**, the last version recorded for it; the firmware was not
re-read for this run. One book was built with a 1236 x 1648 cover framed in
black at the image edge, so any border added by the layout shows as white:

| Device | Firmware | Check | Result |
|---|---|---|---|
| Paperwhite 11th gen (2021) | 5.19.2 | cover at the widest margins: 5.8.6 has a white border inside the bezel, 5.8.7 fills the screen | pass |
| Paperwhite 11th gen (2021) | 5.19.2 | #160's cover section, with and without the cover image's own style: still a white border, so the landmark alone decides it | confirmed |
| Paperwhite 11th gen (2021) | 5.19.2 | opens on the cover; Go To Cover and Go To Beginning go to the cover; chapter entries land on their chapters | pass |
| Paperwhite 11th gen (2021) | 5.19.2 | home-screen tile shows the cover, as in 5.8.6 | pass |
| Oasis 10th gen (2019) | 5.18.2.1.1 | the same cover test, file D (5.8.6 plus only the landmark fix): the cover fills the screen | pass |

**Added after release:** the Oasis result, from the same test file D. As with
the Paperwhite, the firmware is the last version recorded for the device
(CONTRIBUTING, tier-4 table) and was not re-read for this run. The Oasis is
the tier-4 device kept behind current firmware, so this confirms the fix on
a firmware older than the Paperwhite's as well.

The six-item release checklist was not rerun for 5.8.7. The change touches
only the cover landmark. The Voyage was not run.

## 5.8.6 — A typed bullet without a space

**Fixed (#214): a bullet shape typed directly against an item's text got a
second one.** 5.8.4 stopped adding "• " to a list item that already opens
with its own bullet, but only when a space followed the glyph, so `•item`
still read `• •item`. A shape glyph (`• ◦ ▪ ▫ ■ □ ● ○ ‣ ⁃ ·`) now counts as
the item's bullet with or without the space. Dashes and asterisks still need
one, so "-5 degrees" and "*emphasis*" stay prose, and numbered lists are
unaffected. The rule comes from the author of #206.

**No book in the test sets changes.** Neither the 90-book corpus nor a
40-book library sample converted through calibre types a shape bullet
directly against its text, so this guards the case rather than fixing an
observed one.

### Device verification

None for this release. The change can only remove a duplicate glyph, and no
book in either test set is affected by it. The last device pass was 5.8.5's,
on a Kindle Voyage 7th generation (2014), firmware 5.13.6.

## 5.8.5 — Verse keeps its lines

**Fixed (#202, #212): line breaks and preformatted text were lost.** A KFX
paragraph's text is preformatted: a newline inside it is a line break, and
spaces are kept. kfxgen collapsed every run of whitespace, so:

- **`<br>` became a space.** Verse, addresses and title pages ran together as
  prose. Where no whitespace sat beside the `<br>`, two words fused into one:
  across the 90-book corpus that happened 4,101 times in 39 books, including
  every sonnet number in the complete Shakespeare ("…and thee.2 When forty
  winters…").
- **`<pre>` lost its lines and indentation,** so code became one long line.

Now `<br>` is a line break, and text whose `white-space` is `pre`, `pre-wrap`
or `break-spaces` keeps its newlines and spaces. Leading and repeated spaces
become non-breaking, so the reader cannot collapse them, and tabs expand to 8
columns. `pre-line` keeps newlines and collapses spaces. The mode comes from
calibre's computed CSS, so `<pre>`, `<code>` inside it, and styled paragraphs
all follow it. `<pre>` is now a block of its own, and a preformatted block keeps
the indentation of its first line.

**Nothing else changes.** Across the corpus, every book's text is identical to
5.8.4 once whitespace is removed; 399,375 spaces became the line breaks their
`<br>` asked for. In a 50-book library sample converted through calibre (30
books with code blocks), 49 are identical apart from whitespace. The 50th
loses a heading that 5.8.4 printed twice: it had glued the heading, a code
block and the following prose into one paragraph.

**Found and fixed before release:** the first version overwrote the start of
a code line when the line before it ended in spaces (`abc   ⏎def` came out as
`abc···f`). The corpus has no `<pre>`, so only the library sample showed it.
It is covered by regression tests and by a device case.

### Device verification

**The device claim rests on the Kindle Voyage 7th generation (2014), firmware
5.13.6**, the tier-4 device with the oldest fonts:

| Device | Firmware | Check | Result |
|---|---|---|---|
| Voyage 7th gen (2014) | 5.13.6 | verse with `<br>` shows line by line; a `<br>` with no space beside it no longer fuses words | pass |
| Voyage 7th gen (2014) | 5.13.6 | code indentation drawn, including an indented first line; tabs; CSS `pre-wrap` and `pre-line` | pass |
| Voyage 7th gen (2014) | 5.13.6 | code lines ending in spaces keep every letter of the next line | pass |
| Voyage 7th gen (2014) | 5.13.6 | an ordinary paragraph still reflows as one; no stretched lines in verse or code | pass |
| Voyage 7th gen (2014) | 5.13.6 | Shakespeare's sonnets, 5.8.4 against 5.8.5: 14 lines each with the number on its own line, where 5.8.4 ran them together | pass |

The six-item release checklist was not rerun for 5.8.5. The change touches
only the whitespace inside paragraph text, and those checks cover navigation,
notes, images, raised text, the contents page and the cover. The Paperwhite
and the Oasis were not run.

## 5.8.4 — Lists keep their numbers

**Fixed (#201, #206): list items lost their numbers and bullets.** kfxgen has
no list structure: each `<li>` becomes a paragraph, and the number or bullet a
reader would draw in front of it was not in the text, so it was lost. For a
bulleted list that is lost formatting. For a numbered list it is lost content:
"step 2" and "note 14" could not be recovered. In a 1,333-EPUB library, 484
books have at least one numbered list whose numbers exist only in the markup,
including endnote lists.

The marker is now written into the item's text ("1. ", "iv. ", "• "), which
survives any reader. Counting follows `start`, `reversed` and `<li value>`.
The style comes from calibre's computed CSS, so `<ol type="a">`,
`list-style-type` and `list-style: none` all behave as a browser shows them.
Items that already print their own number ("1.", "(1)", an endnote's
back-link) are not numbered twice.

**Fixed (#209): a typed bullet got a second one.** An item that opens with its
own bullet glyph ("◦ ", "– ") read "• ◦ …". A bullet marker now yields to a
typed bullet; a numbered list keeps its numbers.

**Fixed (#203, #204): footnote links became chapters.** When a source has no
table of contents (Markdown, plain text), calibre generates one and lists a
footnote's marker and back-link as entries. kfxgen made each a chapter,
splitting the text and printing "1" and "↩" as headings. Such entries are now
skipped, recognised by what they point at, never by their label, because
chapters titled "1", "2", "3" are common. TOC fragments that calibre
percent-encodes (`fn%3a1`) now find their target instead of a guessed block.

Outside list items and calibre-generated contents entries, nothing changes.
Across the 90-book corpus, every changed paragraph is a list item gaining its
marker: 5,455 paragraphs in 22 books. One index nests bullet lists whose outer
item has no text of its own. Without calibre's CSS, as in the test harness,
six of its entries read "• •". In a real conversion the book's CSS hides those
markers and they read exactly as before.

### Tests and tooling

- The list markers are checked through calibre's real Stylizer, not only a
  fake one (#205, #210): 22 cases converted with `ebook-convert`, local-only
  like tier 2 since CI has no calibre. Ignoring the computed CSS fails 8 of
  them, including `<ol type="a">`, because calibre moves the `type` attribute
  into CSS during conversion.
- The test harness's EPUB shim resolves NCX links the way calibre does (#207):
  relative to the NCX, and from the NCX the spine names. A book with its NCX in
  a subfolder had lost its whole table of contents in shim-based tools; the
  plugin itself was never affected.
- The Voyage's recorded firmware is corrected to 5.13.6 (#208).

### Markdown input

#192 asked for Markdown to KFX without an EPUB step. That already works:
`ebook-convert book.md book.kfx` with kfxgen installed. Enable calibre's
`fenced_code` Markdown extension for fenced code blocks. Code blocks still
lose their line breaks (#202, not in this release).

### Device verification

**The device claim for this release rests on the Kindle Voyage 7th generation
(2014), firmware 5.13.6**, the tier-4 device with the oldest fonts, and on
the list change (#206):

| Device | Firmware | Check | Result |
|---|---|---|---|
| Voyage 7th gen (2014) | 5.13.6 | every marker style: `•`, `α β`, `→`, letters, roman numerals, hidden markers | pass: every glyph drawn, none missing |
| Voyage 7th gen (2014) | 5.13.6 | a public-domain novel's numbered list, 5.8.3 against 5.8.4 | pass: numbered in 5.8.4, bare in 5.8.3 |
| Voyage 7th gen (2014) | 5.13.6 | a list-heavy library book (about 1,500 items), 5.8.3 against 5.8.4 | pass: numbers and bullets added, nothing else changed |

The six-item release checklist was not rerun for 5.8.4. It passed for 5.8.3
two days earlier on a Paperwhite 11th generation (5.19.2), and the changes
since touch only list-item text and which contents entries become chapters.
#209 only removes a duplicate glyph and was not device-checked on its own. The
Oasis was not run.

## 5.8.3 — Every picture where the book put it

Two fixes to how a picture in the text finds its image, and both are visible:
pictures that were missing now appear, and pictures that were wrong are now
right.

**Fixed (#198): pictures lost to a spelling difference.** A book's markup and
its manifest can spell the same filename differently: `pic%20one.jpg` against
`pic one.jpg`, or a non-ASCII name percent-encoded on one side and literal on
the other. Calibre itself keeps some hrefs encoded (spaces) and others literal
(non-ASCII). kfxgen matched the two spellings as different names and dropped
the picture. In a 200-book random sample of a real library, one book lost **19
of its 51 pictures** this way and another lost one. The decoded name is now a
second exact key, so both spellings meet. A `?query` on an image source is
stripped too, as `#fragment` already was.

**Fixed (#194, #198): the wrong picture.** Images were matched by bare
filename, so two different pictures called `pic.jpg` in different folders
both showed the first one. Image sources are now resolved against the document
that holds them, the way link targets have been since #69, and matched by
full path. A reference to a file that is missing or unreadable used to
borrow another image with the same filename. It now shows nothing, which is
what the book actually contains. The filename fallback survives only for a
source that could not be resolved (it escapes the book root, or is absolute).
In the library sample, the one such case found the right image.

Neither fix changes a book that has neither problem: all 90 corpus books are
byte-identical to 5.8.2, and 198 of the 200 library books are unchanged.

### Tests and tooling

- #182 is explained and closed with a test. The 20 pictures a contributor saw
  lost on "Cover" chapters were the title-page defect #181 fixed, reached by
  another route. When a book's Title Page entry comes first, or both entries
  point at one position, the Cover entry gets no chapter of its own; its page
  joins the Title Page chapter, and the old rewrite took the cover picture
  with it. Six arrangements are now pinned; five fail on the pre-#181 code.
- Adversarial testing of #194 found that it logged remote, `data:` and
  absolute image sources as "rejected unsafe href" security events. Those
  sources are now left untouched (#194).
- `research/make_envelope_sideload.py` and `research/make_search_sideload.py`
  are committed with the results of their device runs (#196). #151's closing
  comment named the second, which had never been on `main`.

### Corrections to 5.8.2

Two statements in the 5.8.2 entry were wrong, and are corrected in place with a
note:

- **#188 was never a thumbnail failure.** The test comic came from a CBR with
  no cover, so calibre generated a title card, gray text on a pale gradient,
  and every build carried that as its cover. The home screen showed it
  correctly; on e-ink it read as "no cover". A real cover shows as the
  thumbnail on a Paperwhite 11th generation, firmware 5.19.2.
- **#160's device pass compared the wrong page.** The full-screen art compared
  on the Oasis was the comic's first page, not the cover section #160
  changes. A rerun with a real cover, on the Paperwhite 11th generation, 5.19.2,
  shows the two layouts identical. #160 stays open for a Colorsoft comparison.

### Device verification

**The device claim rests on one device:** Kindle Paperwhite 11th generation (2021), firmware 5.19.2. The Oasis and Voyage were not run for this release. The two fixes change which image a reference points at, not how an image is drawn, which is why one current-firmware device was judged enough; that is a judgement, not a measurement on older firmware.

The three fix-specific A/B pairs behaved as predicted on the device: two same-named pictures show as two pictures (#194); a picture whose name is spelled differently in the markup appears, where 5.8.2 left it blank or repeated another (#198); and a picture whose file is missing shows nothing, where 5.8.2 borrowed a same-named one (#198).

| Device | Firmware | Check | Result |
|---|---|---|---|
| Paperwhite 11th gen (2021) | 5.19.2 | Navigation pane entries land on their chapter | pass — E: table-of-contents entries land on their chapters |
| Paperwhite 11th gen (2021) | 5.19.2 | A note marker and its return link both land on the marker | pass — D: the raised note marker lands on its note, and the note's return link lands back on the marker |
| Paperwhite 11th gen (2021) | 5.19.2 | Every image the source displays is drawn | pass — E: a four-panel figure mid-book, all panels drawn. A pair (#194): 5.8.2 shows the first picture twice, the release shows two different pictures. B pair (#198): 5.8.2 repeats one picture and leaves one blank, the release shows each picture. C pair (#198): 5.8.2 fills a missing picture with a same-named one, the release leaves it blank. D: a figure under a heading and one between paragraphs, both drawn |
| Paperwhite 11th gen (2021) | 5.19.2 | Superscript and subscript render raised and smaller | pass — D: a subscript sits lower and smaller, a superscript higher and smaller |
| Paperwhite 11th gen (2021) | 5.19.2 | The contents page is generated, singular, and free of raw tokens | pass — E: paged through from the start; no crash, no stray characters |
| Paperwhite 11th gen (2021) | 5.19.2 | The cover appears as the home-screen thumbnail | pass — D and E: each shows its cover art on the home-screen tile |

## 5.8.2 — The same book, twice, byte for byte

One fix, and it is invisible to a reader: converting the same EPUB twice could
produce two different files. Every page still showed its own picture, so this
was never a rendering defect — it was a reproducibility one, and it mattered to
anyone diffing output rather than reading it.

**Fixed (#189):** image resources were numbered in whatever order the manifest
happened to yield. `img_0`, `img_1`, ... come from walking `oeb_book.manifest`,
and calibre backs `Manifest` with a `set`, so that order differs between
processes. Three consecutive conversions of one book:

```
run 1   p1 p2 p3 p4   -> 0dcc3d6e3de7
run 2   p1 p2 p3 p4   -> 0dcc3d6e3de7
run 3   p3 p1 p2 p4   -> 034e4f0447d6
```

Sorting by href makes the numbering a property of the book. Five consecutive
runs of the book that used to vary are now byte-identical.

This is #96 one allocation over — that fixed the same drift in `$157` style
symbols, for the same reason, with the same remedy. The comment at the fix says
so, so the next person finds the pattern rather than the instance.

**Worth stating plainly:** the byte-identical golden gate could not have caught
this and still cannot. It builds through the test shim, whose manifest order is
fixed, so the golden path is the one path that cannot vary. Putting calibre in
CI would close it properly and costs more than it is worth; instead three
tier-1 tests shuffle the mapping and assert the property directly — names must
depend on hrefs and on nothing else.

The 5.7.2 note that output is byte-reproducible was true of the tested path and
not of the production one. It is true of both now.

### Tests and tooling

- A golden finally exercises a width the rule computed rather than the
  saturated 100.0 every fixture carried, and the corpus now asserts that one
  does (#164). `_image_width_pct`'s arithmetic and #96's sorted allocation had
  no golden coverage at all.
- Two `test_safe_write` assertions encoded POSIX as though it were universal
  and failed on Windows, where the symlink defense itself holds (#173). The
  exact-mode check is skipped there behind one that is not: the owner can read
  and write what was written.
- `research/describe_chapters.py` reports what the converter does to a book's
  chapters — how many carry pictures, and what the metadata rewrites change —
  without naming the book. `describe_epub.py` counted distinct navigation
  *targets* while calling them entries, which undercounted a five-entry table
  of contents as one (#187).

### Waiting on hardware, and not in this release

Two questions are open that only a device answers, and neither is fixed here.

*Corrected in 5.8.3: both device readings below were wrong. #188 was a calibre-generated title card shown correctly as the cover, and #160's comparison was of the comic's first page rather than the cover section. See the 5.8.3 entry.*

- **#160**, which lays the cover section out as a fixed-size block the way
  Amazon does, is still an unmerged pull request. An Oasis 10th generation on
  5.18.2 showed no difference between it and `main` — the covers look the same
  and navigation is unaffected — against a change that alters the bytes of 90
  of 90 corpus books. That is the position #120 was closed from. It stays open
  pending a second device, because one firmware is not enough to end it.
- **#188**: a sideloaded kfxgen KFX shows no cover on that Oasis's home
  screen, though the container carries the `$162` MIME type and dimensions
  #39 added for exactly that. Both builds of the A/B pair behave identically,
  so it is not #160's doing. A Paperwhite would separate "this device does not
  do it for sideloaded books" from "something in the file is wrong", and a
  third build carrying `image/jpeg` instead of the `image/jpg` kfxgen emits is
  staged to test the one hypothesis that is checkable.

### Documentation

The 5.8.0 entry carried three wrong figures, found by the contributor who
supplied the measurements it cites. Corrected in place with a note; the tag and
the published plugin were never affected. `CONTRIBUTING.md` also now says how
to describe a book without naming it, and admits the gap a contributor found
while complying: delete-and-repost works for a comment and not for an issue
body.

## 5.8.1 — Two more ways a page lost its picture

Both fixes here are 5.8.0's defect turning up in places that release did not
reach. A patch rather than a minor: nothing new is emitted, and the feature
list is unchanged — these are books that were losing content and now are not.

**Fixed (#178):** the pictures printed on a title page went with the text that
replaced it. `_replace_title_page` rewrites a title page's body to the book's
title and author, and a half-title's to the title alone, because a TOC label
like "Title Page" is structural metadata and the book's own title states it
better. That is a statement about the text and none at all about what the
publisher printed alongside it — the whole scanned page in a page-scan book,
the vignette or series device above the title in an ordinary illustrated one.

**181 of 226 books, 314 images.** #117 had already made this call for the
contents page, and the generator reads `preserved_images` outside its
`toc_links` branch precisely so a page with no links can use it, so nothing in
the generator needed to change. The title-page path had simply never asked.

20 of those 314 are on chapters labelled `Cover`, which matches neither title
set and is not explained by this defect. Tracked as #182 rather than folded in.

**Fixed (#177):** a page stored as GIF was dropped before the generator saw it.
`extract_images_from_oeb` accepted JPEG and PNG and skipped the rest with a
warning — right for a stray ornament, and catastrophic for a book whose every
page is one. Four books in the same library convert with their text intact and
**no pictures at all**, 225 images skipped each.

A GIF is now re-encoded as PNG. Not passed through: GIF has a symbol (`$286`,
named in the generator's own format comment and listed among upstream kfxlib's
fixed-layout formats), but nothing emits it and no device has been asked
whether it would render one, so emitting it would be shipping a guess. PNG is
lossless exactly as GIF is, so the re-encode discards nothing the original
still had, and PNG is a format this project has watched render on hardware. A
scanned page is larger as PNG; larger is not the expensive direction when the
alternative is blank. Whether `$286` also works stays open as a size
optimisation rather than a prerequisite.

The conversion is Calibre's `scale_image` at the image's own dimensions, so
only the encoding changes and downscaling remains `optimize_image`'s decision.
Outside Calibre — tests, CI — it declines and the old skip stands.

### Documentation

`CONTRIBUTING.md` says how to describe a book without naming it (#180). Most
defects here are shape defects, so the shape is the reproducer and the title
adds nothing; what it does add is an author and a work sitting beside a
description of someone's private library, in a repository that is public and
permanently indexed. `research/describe_epub.py` already prints exactly the
former and deliberately none of the latter.

## 5.8.0 — Books made of pictures

> Corrected after release. Three figures in this entry were wrong and the reporter
> checked them against their own measurements: the seven-page book was a synthetic
> oracle EPUB rather than one of the 226, the six books losing every picture were four,
> and #178 was missing from the known gaps. The tag and the published plugin are
> unaffected — only this text was wrong.

Every defect in this release is the same defect wearing a different hat: a page whose
content is a picture rather than a paragraph reached the reader empty. kfxgen knew one
way of drawing an image — an `<img>` the navigation had listed — and a book built any
other way lost its art silently, converted cleanly, and read as blank pages.

None of it was visible from here. The 90-book Gutenberg corpus is prose: not one of its
books is fixed-layout, wraps art in `<svg>`, states a size on an image, or paints a page
from a stylesheet. All seven fixes below came from an outside contributor
([@kmnkv1](https://github.com/kmnkv1)) measuring against a 226-EPUB library of
illustrated children's books, and the numbers in this entry are theirs, reproduced here
before being written down.

**Fixed (#152):** pages the navigation never listed were dropped. A publisher lists
chapters; the art between them is just pages. Those pages were discarded as "image-only
orphans" on the strength of the one case that is right to drop — the EPUB's own cover
page, whose picture the cover chapter already shows. **200 pages across 64 of 226 books**,
the worst of them 104 spine documents against 22 nav entries, losing seven pages.
The cover remains the exception, and a page showing only the cover is still
dropped, so a book does not gain a blank first page.

Across that library: **+277 image tokens, +166 chapters.** 58 books lose exactly one
token — in every case a nav-listed cover page that used to become a chapter the generator
could not resolve, rendering blank. A blank page disappearing is the fix, not a cost.

**Fixed (#153):** the size the markup asks for was ignored. `height="98%"` on a full-page
plate, `width: 100%` in a stylesheet — both discarded in favour of sizing the image from
its own pixel width. Width now goes to `$56` and height to `$57`. Measured honestly:
6,606 images carry a stated size, and 6,098 of them state what the pixel rule already
computed, so **the behaviour changes for 490 images across 102 books** — full-page plates
rendering at 76% of the column instead of 98% of the page height, and images an author
deliberately sized down.

**Fixed (#153, security):** an image's alt text or href could reach the token's own
delimiters. The token gained an optional size field, and alt text is not sanitised, so a
`\x01` in either value shifted the parse — at worst letting a book choose its own image
width, at best truncating its alt text. A `\x00` was older and worse: it ended the token
early and the remainder escaped into the text stream as raw control bytes, the shape that
crashed a device in 5.7.3. Both delimiters are now stripped from href and alt before
either is written between them.

**Fixed (#154):** art wrapped in `<svg>` came through empty. Publishers wrap full-page
scans this way and calibre's comic input generates a `titlepage.xhtml` that does exactly
it, so this affected every comic converted through calibre as well as **104 of the 226
books** measured. An `<image>` inside `<defs>`, `<symbol>`, `<mask>`, `<clipPath>`,
`<pattern>` or `<marker>` is a definition rather than a drawing and is correctly not
painted.

**Fixed (#165):** a spine document that *is* an SVG — media type `image/svg+xml`, no
`<body>` — was never read at all. The walk starts at `<body>`, so the page yielded
nothing. Where that was the whole book the conversion failed outright; where the page
carried anything else, what reached the reader was worse than nothing: the document's
own stylesheet and RDF metadata, as body text. One freely licensed sample put 1,894
characters of CSS into the reading flow.

**Fixed (#168):** a page painted by the stylesheet lost its picture. A print-to-EPUB chain
positions each scanned page as a `background-image` on an empty `<div>` with the text
laid over it; there is no `<img>` anywhere. **Six books converted with no pages at all,
four of them with no picture of any kind** — the other two kept their cover and nothing
else. Text intact, every page blank where the art was. One went from 222 invented
filename chapters to the publisher's own four labels, because pages that yield nothing
cannot anchor a nav coordinate.

The rule is deliberately narrow: the element must carry a `url(...)`, render nothing else
of its own, and set `background-repeat: no-repeat`, since a tiled background is decoration
by definition. Measured across the library, **6 books gain images and none gain anything
that is not a page.** Four of the six still need #177 — their scans are GIF, which kfxgen
does not yet emit.

**Fixed (#156):** calibre's generated inline contents page was rebuilt as the book's
contents. `ebook-convert --epub-inline-toc` stamps that page with a body id, which calibre
itself uses to find and replace a previous one; kfxgen now skips it on the same marker.
KFX carries its own navigation pane, so the page is machine navigation for a format this
is not. On a real calibre-produced file: 17 blocks and 14 links of generated navigation
removed, chapter structure and the book's own contents untouched.

### Tests that were not testing

Four checks in this repository reported success while checking nothing. They are not
user-visible, and they are why the defects above survived as long as they did.

**Fixed (#162):** the corpus baseline comparison had never run. An autouse fixture clears
`KFXGEN_*` so an exported conversion setting cannot leak into assertions, and it also
cleared the two variables that test reads — inside its body, after the fixture. It took
its skip branch in every configuration from the day the sweep landed. Its own docstring
calls it "the check that catches *silent* damage". It now runs, over 90 books.

**Fixed (#163):** the cover golden could not see a cover change. `MINIMAL_JPEG` declares a
67-byte quantization table and carries 114 bytes of payload, so a parser following segment
lengths — which the dimension scan must — stops 49 bytes short of the SOF0 the file does
have and reports no dimensions. The generator branches on whether a cover's size is known,
so that fixture pinned the branch a real book almost never takes. Measured against #160,
which relays out the cover section: the byte gate passed while **90 of 90 corpus books
changed**.

**Changed (#99):** tier 2 skips in CI and now says so. The differential decode needs an
upstream plugin that cannot be committed, so all 67 of its tests skip on every pull
request and always have — silently, which is how a green run came to be cited as evidence
of decode coverage. CI now reports it in the job summary, `CONTRIBUTING.md` no longer
claims the check runs on every PR, and a committed record of the last real run is checked
on every PR: it fails when the vendored pin moves without a tier-2 run behind it, and
names the archive it was run against rather than the sidecar describing it.

**Changed (#109):** the device tier no longer asserts firmware the device is free to
change.

### Testing and tooling

`EpubBuilder` can now construct the shapes these defects live in — unlisted spine pages,
art wrapped either way, stated sizes, a generated inline contents page — so a fixture no
longer depends on anyone's private library (#166). One builder makes a test JPEG, with a
guard to keep it that way (#174, #175); the previous three had each been written from
scratch and none agreed. Development dependencies are pinned exactly and the lint job
reads its ruff pin from that file rather than a second copy of the version (#170).
`research/describe_epub.py` reports an EPUB's shape and deliberately nothing else — no
title, author, filenames or text — so a book can be described in a public thread without
being shared (#172).

The vendored `kfxlib` pin moves to 20260827, KFX Input 2.34.2 (#150).

### Known gaps

- Page scans stored as GIF are dropped before reaching the generator (#177). GIF is named
  in the format table as `$286` and never emitted.
- The background-image rule does not reach pages whose overlay text sits *inside* the
  background element rather than beside it. Widening it would fire on ordinary decorated
  wrappers, so it stays narrow.
- No golden exercises a computed image width, so the #145 sizing arithmetic and the #96
  allocation order are untested by the golden corpus (#164).
- Two `test_safe_write` assertions encode POSIX semantics and fail on Windows; the
  defense they cover does hold there (#173).
- The title-page replacement discards whatever the publisher printed on that page —
  181 of 226 books, 314 images (#178). Reported after this entry was written; fixed in
  5.8.1. Recorded here because it is the release these books were converted with.

## 5.7.4 — Pictures you can see, links that resolve, a navigation pane without machinery in it

Three reader-visible fixes, two of them confirmed on hardware, plus the first
mechanical shape the device tier has ever had.

**Fixed (#145):** images rendered as slivers. Every image not classified as a
full page or a small ornament was given `$56: 9.626%` — and `$56` is *width*,
confirmed against upstream kfxlib's property table, where this project's own
comment describing it as a height cap was wrong. Those images drew at under a
tenth of the text column: **2,462 of 4,436 corpus images (55%) in 29 of 77
books, including 10 covers**.

The number was copied from a reference file for a 1090x92 horizontal rule,
where a small fraction is right, and became the default for every illustration
between 300 and 600 pixels wide.

Width now comes from the image's own pixel width against a 496px text column,
capped at full width — `min(100, px / 496 * 100)`. That rule was recovered by
dividing each width Kindle Previewer emits by its image's pixel width, and it
reproduces **1,411 of 1,422** of Amazon's percent widths across seven books.
Small square ornaments keep their `3em` sizing; a dingbat is not an
illustration. Device-verified: images that were slivers are now easily
viewable, and a cover fills the column.

**Fixed (#130):** links into a table landed nowhere. The container branch of
`extract_blocks_from_html` flushed its inline run through a normaliser that
discards anchor marks, so any id inside a container-walked subtree vanished —
and kfxgen drops a link whose target will not resolve rather than emitting a
dangling one, so they died silently.

The issue had measured the impact as *none*, by looking for ids **on**
`<td>`/`<th>`. Books put them on inline elements **inside** the cell; one
corpus book has 443. Re-measured across all 77 books: **475 working links
restored** (21,516 to 21,991), 8 books affected, dangling still zero.
pg12082 was losing 97% of its links.

**Fixed (#143):** the navigation pane carried labels no reader wants —
"Front Matter" in all 77 corpus books, and raw spine filenames like
`..._0028.jpg.id-...wrap-0.html` in 14 more, one book at 835 of its 994
entries. Both come from chapters kfxgen invents for spine items the source TOC
never referenced, which is exactly why they should not be listed: the
publisher's own contents ends where it ends, and the back matter after it is
deliberately unlisted. **1,290 entries removed, and nothing else moved.**
Content is untouched — only the nav entry goes. Device-verified, including
that the entries which remain still land correctly.

**Added (#109):** tier 4 has a mechanism. The `device` marker was declared,
documented as the example to copy, and carried by no test, so the tier had no
content: nothing said what to perform on hardware, nothing recorded what was
performed, and "was this change checked on a device?" had no answer.

There is now a checklist of six procedures, each standing for a defect that
shipped; it fails rather than skips when nothing is signed off, and the
failure message is the procedure. The hardware is pinned by model, generation
and firmware. `scripts/device_signoff.py` writes the record and
`--trailers` reads it back out of `git log`. A tier-1 guard fails if the
marker ever collects nothing again.

**Not done, deliberately.** #120 proposed emitting `$601` render mode to match
Amazon on 626 images. The rule was worked out and verified to 1,719 of 1,720
images — and then a device pair showed the two builds render identically. It
was closed as measured rather than merged, because the change costs a token
format edit in the path whose failure mode is control bytes reaching the
reader. A related tidy-up, dropping `$790` from image entries, was closed the
same way once measurement showed it would break TOC navigation for chapters
that open with an image.

## 5.7.3 — The book's own contents listing stops printing twice

Four defects around the contents page, and the corpus check that was supposed
to catch them.

**Fixed (#133):** a chapter whose front matter opened with an image was
*titled* with that image. `_leading_chapter_title` guarded only on length and
absence of a newline, and an image token is short and newline-free, so it went
straight through. The token then reached the reader twice — as the chapter's
heading and, via the rebuilt contents page, as a listing entry — in both cases
as raw `\x00`/`\x01` control bytes, because a title is emitted without token
resolution. 116 of them across the 77-book corpus.

This one is worse than it reads. **A Paperwhite crashed** paging through the
opening pages of a book carrying those bytes in its first content fragment;
the same book built with the fix pages from the opening to the end without
incident. Tokens also land in the `$389` navigation fragment, which a check on
emitted text cannot see, so the gate scans the whole container.

**Fixed (#135):** a book titling its contents chapter `CONTENTS.` printed all
65 listing blocks into the body. Every title lookup was exact membership
against a set of literal strings applied to `title.lower().strip()`, so one
trailing period defeated it — the same failure mode #107 patched one string at
a time. Titles now normalise once: lowercased, internal whitespace collapsed,
punctuation stripped from both ends only. Interior punctuation is part of a
label and stripping it could turn a distinct title into a matching one.

**Fixed (#132):** the discard was keyed on the chapter's title, so a listing
that was not its own chapter survived whole — seven books printed a duplicate
table of contents. Listings are now recognised from markup (a `toc` class
token, `epub:type="toc"`, `role="doc-toc"`), matched as whitespace-separated
tokens so `tocsin` and `toc-entry` are untouched. Images inside a listing are
kept (#117) and anchors carry forward, so links into the container still
resolve (#51/#53).

Recognising it was only half. For several books the listing *was* the contents
page, so discarding it alone left a stub and the book lost its contents
entirely. The discard now hands off to the rebuild, guarded so a book never
gets two contents pages and a page carrying a listing beside real prose is
never overwritten. A contents page also no longer lists itself, and one
rebuilt from markup is named "Contents" rather than whatever the source called
the navigation.

**Fixed (#136):** the corpus check fired on kfxgen's *own* generated contents
heading — the one book it reported was its own false positive — while seven
real leaks passed silently. `Table of Contents` leaves the marker set, and a
real check replaces it: source listing labels measured against the longest
contiguous run of body blocks, plus a fused-block signal for table listings,
which collapse into one block and so never produce a run.

Across the 77-book corpus: duplicate listings **9 → 0**, contents pages
listing an image **39/39 → 0**, generated contents pages **39 → 49**.

**Testing:** the fixes are mutation-checked rather than assumed — disabling
the markup rule fails exactly the seven books #132 names, and reverting the
normalisation fails 12 of 15 unit assertions. The `publisher_structure`
fixture pinned four earlier bugs on a navigation document that #132 now
correctly replaces; those pins moved into body content rather than being left
to pass vacuously (#76).

## 5.7.2 — Output is byte-reproducible again

**Fixed (#96):** converting the same book twice produced two different files.
The image `$157` styles were allocated by iterating a **set** of size-class
names, and CPython randomizes string hashing per interpreter — so a book using
more than one image size class allocated `s_img`, `s_img_sm` and `s_img_page`
in a different order each run. Every local symbol numbered after them shifted,
which moved `$270`'s symbol ids and `$419`'s name list. Iterating a fixed
sequence and skipping the classes not present fixes it.

Reading was never affected: across runs every `$145`, `$259`, `$265` and every
`$266` anchor was already byte-identical. What this cost was the corpus A/B
diff, which reported a standing difference in those three fragments on any
image-bearing book, so real churn had to be picked out of permanent noise.
Three conversions of a 910,818-character book at different hash seeds now
produce one identical file; before, three different ones.

The single-image golden fixtures could not catch this — one size class means
one iteration order. `referenced_targets` already sorted before iterating; this
was the site that didn't.

**Testing:** an integration test converts the same input in three subprocesses
under different `PYTHONHASHSEED` values and compares digests. It has to cross a
process boundary — hash randomization is per interpreter, so a same-process
double conversion passes while the defect is still there. Its fixture pairs a
`SOF0`-bearing JPEG with `MINIMAL_JPEG` (which has no `SOF` and so classifies
as `inline`) to put two size classes in one book.

## 5.7.1 — Return links land on the marker, not the paragraph

**Fixed (#79):** tapping a note's return link dropped you at the top of the
paragraph holding the marker rather than at the marker itself. A `$266` anchor
named only a position, and a position is one `$259` leaf — one paragraph. When
the marker sat at the end of a long paragraph, the reader landed hundreds of
characters short of it, which at a large font size is a page or more of
scrolling to find where you were.

`$183` now carries `$143`, the character offset within the target paragraph —
the same meaning it already has in a `$142` link span. Anchors aimed at a
paragraph start omit it, so books with no mid-paragraph markers stay
byte-identical; all seven pre-existing golden fixtures are unchanged.

This was found on a physical Kindle and is a real defect, but the earlier
research note said the opposite — that no reference file carried `$143` inside
`$183` — which is why the field was never emitted. Re-measuring three
Amazon-produced files says it is carried on roughly half of all anchors
(321/676, 970/1299, 488/1015), and every instance checked falls within its
target paragraph's length (319/319, 234/234, 488/488). kfxgen now emits it on
53% of anchors on the test book, in the same range. `$186`, the other anchor
shape, appears 2–11 times per book and is not this mechanism.

Measured on a 910,818-character trade book with 2,367 anchors and 1,950
reciprocal marker/note pairs: before, 975 of 1,950 return links landed on their
marker (only the ones that happened to sit at a paragraph start), median gap 42
characters, 90th percentile 756, worst case 1,626. After, 1,950 of 1,950 land
exactly on the marker. Nothing else moved — same 3,949 content positions, same
2,367 anchors, same 129 content fragments, every `$265` offset still matching
the real text.

A marker past the chunk size rebases into the chunk that actually contains it,
so a paragraph split across several `$145` entries anchors to the right piece
rather than always to the first.

**Testing:** a `marker_offsets` golden fixture covers the shape real publishers
use — the id on the marker's own `<a>` at the end of a long paragraph, plus one
paragraph that runs past `CHUNK_SIZE`. The existing `linked_toc` fixture
declares its return target on the `<p>` itself, so its offset is 0 and it
passed whether or not anchors carried `$143`.

**Device-verified:** a physical Kindle sideload confirms the reader honors
`$143` — return links across many notes now land on the marker they came from.

## 5.7.0 — Content fragments split to the format maximum

**Fixed (#37):** every chapter's text went into a single `$145` content
fragment, and the format caps one at 8192 bytes. On an ordinary trade book that
produced 19 oversized fragments out of 28, the largest 99,063 bytes — twelve
times the ceiling. Upstream `kfxlib` rejected each one on decode. A chapter's
content is now packed into as many fragments as it needs, matching the
reference KDP layout, and `$259` entries carry a per-entry content reference
instead of one fragment name plus a running index.

The cap is measured in a way worth writing down, because getting it wrong
produces output that passes a naive check and still fails upstream's: the
**last** string of a fragment is excluded from the total, and the comparison is
`>=`. A fragment measuring exactly 8192 is already a violation. The corollary
is convenient — a fragment holding a single string is always conformant however
long that string is, so there is no unsplittable input. Budgeting is on encoded
bytes, not characters; CJK runs three bytes per character and a character budget
clears an ASCII chapter while still overflowing.

Open since July 2 and deliberately not rushed: the oversized fragments were
tolerated by current firmware, so this converts working output into conforming
output rather than fixing a visible break. What made it safe to land was
evidence that nothing else moved. On the test book, reading order is identical
(3,944 paragraphs, 910,818 characters), all 3,948 position ids are identical,
and all 4,618 links and 2,367 anchors are identical — only the `$145` count
changes, 28 to 128. Every pre-existing golden fixture is byte-identical, so a
book whose chapters already fit is untouched. Device-verified: three fragment
boundaries read clean across two chapters, and two endnote links round-trip to
the correct notes with back-navigation intact.

One thing to know when diffing two builds: the container sorts `$145` fragments
lexicographically, so `content_1, content_10, content_100, …` diverges from
numeric order once a book has more than nine — which never happened before this
release. Concatenating `$145` in file order will report a false difference;
reading order must be walked through `$259`.

**Verified (#77):** the directory-aware anchor keys shipped in 5.6.1 are now
device-verified, closing the caveat in that release's notes. This needed a
purpose-built book: of 1,318 EPUBs scanned, none exercised the fix. Nine had a
same-basename collision across folders, but in every case the colliding file
was outside the spine, differed only in letter case, or — the interesting one —
was a `titlepage.xhtml` whose root copy gets consumed as the cover and so never
becomes a chapter that registers anchor keys. Real EPUBs seem to duplicate a
basename in the spine precisely because one copy is a cover, which is what
makes the condition so rare. A synthetic book with both documents rendered,
the same id in each, and the losing one first in the spine resolves to the
correct target on device; with the fix reverted it resolves to the wrong one.

### Testing

**#74:** every golden fixture produced chapters titled `Section 1`, `Section 2`,
… because the builder emitted no table of contents and the OEB shim omitted
`.toc` entirely. Two code paths key off a nav-derived chapter title — the
duplicated-opener fix (#64) and the elided back-matter heading (#62) — and
neither could be reached by any fixture. Both are now exercisable.

**#76:** the `publisher_structure` fixture had three assertions that could not
fail and one bug it never reached. Any chapter titled "Contents" has its blocks
discarded and rebuilt from chapter titles before the block extractor or the
link resolver sees them, so the fixture's nested `<ol>`, hidden navs and link
targets were all thrown away — the nested-list and hidden-nav checks passed
because their text could not appear under any behaviour, and the anchor-carry
for elided headings was never exercised. The nav document is now titled
"Navigation" and all three are live. Also fixed a `<sup>` note marker whose
href was wrong relative to its own document, so it rendered superscripted but
linked nowhere while the expected-link count was calibrated to that.

**#78:** the weekly corpus sweep had never run on a GitHub runner. It does, and
Gutenberg serves CI fine — but the workflow handled failure badly enough that
the first bad Monday would have gone unnoticed. Its guard accepted a corpus a
quarter of the requested size, nothing checked that a download was actually a
zip rather than a 200-with-HTML-error-page, and an unreachable host would have
spent over an hour timing out one book at a time instead of failing. Downloads
are now validated, the corpus is cached so a throttled run reuses the last good
copy, the guard requires the full count, and timeouts bound the failure.

**#79:** `dangling == 0` was close to vacuous as an invariant. kfxgen drops a
link it cannot resolve rather than emitting a dangling one, so the check is
satisfied just as well by emitting no links at all. Link and anchor counts are
now asserted directly.

## 5.6.1 — Chapter openers, link targeting, and the tests that were missing

Follow-ups to 5.6.0, all found by reading real device output rather than by
the test suite — which is why half of this release is testing infrastructure.

**Fixed (#64):** every numbered chapter rendered its number and title twice,
once in the heading font and again below in the chapter font. kfxgen
synthesizes a heading from the TOC title and strips that title from the body,
but only when the *first* block starts with it. Publishers routinely split the
opener across elements — numeral in one, title in the next — so the strip never
fired and the heading landed on top of the book's own opener. The strip now
consumes the leading blocks that together reconstruct the title, matched on a
normalized form so `3` + `Title` matches `3. Title`. Bounded to three blocks and
requiring a complete reconstruction, so a paragraph that merely opens with the
title's words is never eaten. Not a 5.6.0 regression — 15 affected chapters in
5.5.0 and 5.6.0 alike.

**Fixed (#69):** anchor keys were bare basenames, so `text/notes.xhtml` and
`back/notes.xhtml` produced the same key and the first document silently won
every link aimed at either. This failed *quietly*: the link resolved, so nothing
reported as dangling while the reader landed in the wrong chapter. Keys now
resolve against the containing document's directory, and a leading `../` is
treated as the ordinary cross-folder link it is rather than discarded. Traversal
out of the book root stays rejected. No book tested so far had colliding
basenames, so this fix is unit- and corpus-verified but not device-verified.

**Changed (#68):** the superscript and subscript rendering values are now
readable from `KFXGEN_SUPERSCRIPT_FONT_SIZE`, `KFXGEN_SUPERSCRIPT_SHIFT_PCT`
and `KFXGEN_SUBSCRIPT_SHIFT_PCT`, resolved per conversion. They are recovered
from a handful of reference files and confirmed on one device model; a Kindle
that disagrees can now be corrected without a rebuild. Defaults unchanged.

**Verified (#67):** the subscript baseline shift shipped in 5.6.0 as a reasoned
guess — no reference KFX in the corpus uses a negative `$31`. Device testing
confirms it: a negative `$31` is valid and renders correctly. No unverified
rendering constants remain.

### Testing

Three gaps that let the 5.6.0 bugs ship, all closed:

- **CI never ran an integration test.** It ran `pytest tests/unit` only, so the
  golden-file corpus — which exists to be a regression gate — gated nothing.
  Now runs unit and integration on every PR.
- **The golden fixtures contained no links.** All four had zero `$266` anchors
  between them, which is why rewriting the anchor builder left the corpus
  byte-identical while every internal link in every book was dead. A
  `linked_toc` fixture now covers anchors, cross-file links and superscript.
- **No fixture had publisher structure.** Project Gutenberg cannot supply it —
  measured across 13 structurally complex candidates, all were flat: no nested
  navigation, no `page-list`, no hidden navs, one directory. A synthetic
  `publisher_structure` fixture now pins nested lists, hidden navs, colliding
  basenames and cross-folder links, verified by reverting each fix and
  confirming the fixture fails.

Also adds an opt-in public-domain corpus sweep (`KFXGEN_CORPUS_DIR`) with
invariant and baseline-diff modes, and a weekly workflow that runs it. It exists
because the unit suite and the golden corpus both passed while kfxgen was
discarding 44% of one book's body text: the structural fingerprint the golden
diff uses deliberately tolerates text changes, so text-level damage needs
asserting directly.

## 5.6.0 — Working footnotes, TOC extraction, and image weight

Footnote markers now render as superscripts and jump to their notes, and the
Contents page links work. Three separate defects, found by diffing a generated
book against one Calibre KFX Output build and three Amazon-produced KFX files.

**Fixed (#51):** every internal link was dead, including the synthesized Contents
page — chapter titles rendered as plain lines. The link *spans* were already
correct; the `$266` anchors they pointed at were not. An anchor's name lives in
`$180`, and `build_fragment_266` never emitted it, so `$179` resolved against
nothing. Every anchor in all four reference files is `($180, $183)` or
`($180, $186)` — 100% carry `$180`, and none carry the `$143` kfxgen was adding
inside `$183`. Anchors now match that shape. (kfxgen already self-named styles
this way — `$173` on every `$157` — so this was an oversight, not a design.)

**Fixed (#52):** superscript was dropped entirely, so endnote reference numbers
sat on the baseline at full size. The inline model had exactly two flags, bold and
italic; `<sup>`/`<sub>` were flattened to text. Worse for real books: publisher
EPUBs get superscript from CSS, not markup — a marker is a `<span>` whose class
carries `vertical-align`, with no `<sup>` anywhere. Both routes are now
recognized, including the raw-length form (`vertical-align: 0.25em`) publishers
use as often as the `super` keyword. A raised run becomes a `$157` character style
with reduced `$16` font-size plus a `$31` baseline shift, matching the reference
noteref styles. Subscript is the same mechanism with a negative shift; unlike the
superscript value it has no reference to copy and is not device-verified.

**Fixed (#53):** `<a href>` in body text never became a link — the element was
flattened to its text and the href discarded, and no `$266` anchor was ever
emitted for the ids the notes declared. Both halves of a footnote link were
missing. Link runs are now captured with their targets resolved across spine
files (`endnotes.xhtml#note23` from a chapter, `#frag` against the file it appears
in), and anchors are emitted for the ids something actually links to — not for
every id in the book, which would be thousands of fragments for no reading
benefit. Unresolvable and external targets (`http:`, `mailto:`, traversal,
absolute paths) are dropped rather than emitted as dangling references.

On a 975-noteref book this takes the output from 24 link spans (all Contents) to
4654 with zero dangling targets, and from 24 anchors to 2388 — in the same range
as the Amazon reference files (802–3228). Generation time and file size are
essentially unchanged.

**Verification limits:** raw `.kfx` can't be rendered locally, so on-device
behavior needs a physical sideload. The CSS `vertical-align` route also depends on
Calibre's Stylizer, which only exists inside Calibre — the local end-to-end run
uses the test shim and so only exercises the `<sup>` tag route. The resolver
contract is unit-tested with an injected stylizer, as with the other CSS
properties.

### Image optimization gates on byte size (#55)

Image optimization only ever triggered on pixel dimensions:

```python
if max(size) <= max_dim:   # DEFAULT_MAX_DIM = 2048
    return data
```

An image can sit well inside that budget and still be far too heavy — encoded
near-lossless, with EXIF, Photoshop and ICC blocks attached. A 1161x1800 cover
ran to 2.25 MB and passed through untouched, and because *every* image in that
book was under 2048px, **not one of its 16 images was optimized — 7.7 MB
embedded verbatim.**

`optimize_image` now has two independent triggers: dimensions over `max_dim`, or
encoded weight over `max_bytes` (default 1 MiB, override with
`KFXGEN_IMAGE_MAX_BYTES`). When only the byte trigger fires the image is
re-encoded **at its existing dimensions** — it is too heavy, not too big, and
shrinking it would lose detail for no reason. The existing guard against
returning something larger than the input still applies.

The default is deliberately generous. Measured across the reference corpus (212
images in three Amazon-produced KFX files) the largest single image is 466 KB and
none exceeds 512 KB, so 1 MiB is roughly twice the observed ceiling: it catches
the pathological tail without recompressing images that are merely large. Set
`KFXGEN_IMAGE_MAX_BYTES=512000` to track Amazon's own output more tightly.

On the book that surfaced this: 7,677,756 → 4,350,071 bytes (43% smaller, no
dimension changes), cover 2,254,253 → 490,594.

**Device-verified.** Sideloading a controlled pair (identical build and book,
differing only by `KFXGEN_IMAGE_MAX_BYTES`, with distinct titles and ASINs so the
Kindle could not dedupe them) confirmed it: the 2.25 MB cover does not render, the
490 KB one does.

The failure turned out to be narrower than expected. The **library thumbnail
displays for both** — it is only the full-page in-book cover render that fails on
the heavy image, so that path is evidently on a tighter decode budget than
whatever generates thumbnails.

One thing this does *not* isolate: re-encoding changed two variables at once, the
byte count and the ~20 KB of EXIF/Photoshop/ICC/Adobe headers the original
carried. Either could be the mechanism. The fix resolves both, but a small
image bloated only by headers would slip past a byte-size gate.


### TOC extraction: nested lists, tail flags, hidden navs (#58, #59, #60)

Three defects that a device report of a broken contents page exposed. All three
predate this release — verified by extracting the same damage from an older
`.kfx` — and the in-body link work above only made them visible, by rendering
them as underlined links instead of anonymous text.

**#58** `ol`/`ul` were missing from the block-tag set, so an `<li>` holding a
nested list looked childless and the whole sub-list flattened into one
paragraph: a Part heading and every chapter under it on a single line. Fixing
that exposed the other half of the same bug — a container's own inline text was
*dropped* whenever it also had block children, so `<div>lead-in<p>…</p></div>`
silently lost "lead-in". Inline runs now flush as their own blocks in document
order.

**#59** is the broadest fix here and had nothing to do with tables of contents.
A child's tail text was given the *incoming* flags instead of the enclosing
element's, so anything after a nested tag lost what its parent contributed —
` gamma` in `<em>alpha <b>beta</b> gamma</em>` was never italic. Emphasis has
been quietly wrong since inline emphasis shipped; a missing italic is just
easier to overlook than a half-underlined link.

**#60** `hidden="hidden"` navs were extracted as body text. An EPUB 3
`page-list` holds one entry per printed page, which arrived as several hundred
blocks of bare page numbers after the contents.

### Back-matter and whole-file link targets (#62)

Six TOC entries were inert on device — Afterword, Bibliography, Notes, Also by,
About the Author, Discover More. Extraction was correct in every case; the
anchors were lost between the chapter list and the chunk list, so `$179` had
nothing to resolve. Three paths: a back-matter file opening with a heading equal
to its chapter title had that block elided as redundant, taking the linked id
with it; image blocks never carried their anchor ids, so figure links resolved
to nothing; and whole-file targets (`<a href="about.xhtml">`) only resolved when
the target file happened to declare some id.

### Corpus verification

The Gutenberg top-90 was converted through both a 5.5.0 baseline and this
release, in isolated Calibre configurations — 180 conversions, no failures.

| | 5.5.0 | 5.6.0 |
|---|---|---|
| anchors carrying `$180` | 0 | 64,820 |
| link spans | 48,498 | 74,606 |
| dangling targets | 48,498 (all) | 0 |
| books losing text | — | 0 |

Every internal link kfxgen has ever emitted resolved against nothing. Seven
books also *gained* text, verified as recovery rather than duplication (no block
duplicated, none lost): one had 44% of its body text silently discarded by the
container bug in #58.

All of the above is device-verified on a physical Kindle. Subscript (a negative
`$31` shift) is the one exception — no reference file uses one, so it remains
unverified.

## 5.5.0 — Font-embedding toggle (#15) + bold/italic face fix (#50)

**Fixed (#50):** bold and italic embedded faces now render on-device. The applied
style (`$157`) referenced the correct face family but carried *normal* weight, so
the Kindle — which matches a run by family + weight + style against the `@font-face`
(`$262`) descriptor — couldn't find the face and fell back to regular. The applied
style now carries the run's actual weight/style, matching the face (verified
against Amazon's own output). Affected 5.4.0–5.4.3; no-font books are unchanged.



You can now turn off font embedding. Font embedding stays **on by default** (a
book's own `@font-face` fonts embed so its typography renders on-device); disable
it to use the font installed/selected on the Kindle instead. Two ways:

- **GUI:** Preferences → Plugins → **kfxgen → Customize** → check **"Do not embed
  fonts"** (a persistent, global setting). Calibre does not surface third-party
  output-plugin options in the conversion dialog, so the Customize dialog is the
  GUI home for this.
- **CLI:** `--kfxgen-disable-font-embedding` (per-conversion). OR'd with the GUI
  setting — either one disables embedding.

When disabled there are no `$262`/`$418` font fragments and
`override_kindle_font=False` — embedding is fully bypassed. Books without
embeddable fonts are unaffected either way. (Modelled as an opt-out: Calibre
renders a default-on checkbox unchecked and inverts its CLI flag, so a "disable"
toggle reads correctly.)

## 5.4.3 — Cap embedded font size (#47)

Security hardening surfaced by a whole-project review. Embedded fonts had no size
limit — `build_fragment_418` wrapped raw manifest font bytes in a BLOB and
`faces_from_rules` only checked TTF/OTF magic bytes. A valid-magic but oversized
"font" in an untrusted EPUB was embedded wholesale (memory spike during conversion
+ oversized `.kfx`). `faces_from_rules` now skips + warns any face exceeding
`max_font_bytes` (default 50 MB, override via `KFXGEN_MAX_FONT_BYTES`) — generous
enough for large CJK faces (~10-20 MB) while bounding the pathological case. Brings
the font pipeline in line with the image pipeline's existing input cap. Low
severity under the single-user threat model; no impact on legitimate books
(verified a real Korean book still embeds all four KoPub faces).

## 5.4.2 — Distinct slugs for non-ASCII embedded fonts (#36)

Fixes internal font-family names for embedded fonts whose `@font-face` family is
non-ASCII (CJK, Cyrillic, …). The slug builder kept only `[a-z0-9]`, so such
names lost all identity and collapsed to a generic `font` base — distinct
families (e.g. Korean 명조 serif vs 고딕 sans) were separated only by an
incrementing dedup counter, a fragile scheme where a font shared under two
family names could mis-map. Names containing non-ASCII characters now get a
short stable hash of the full name appended, so distinct families get distinct
slug bases. Pure-ASCII names are unchanged (byte-identical output for the common
case; tier3_strict golden corpus unchanged). Rendering was already correct on
device — this hardens correctness and makes decoded output legible.

## 5.4.1 — Fix dropped inherited text-align (#33)

Block-level `text-align` set on `<body>` or a wrapping `<div>` (centered title
pages, centered verse, `<div class="center">`, …) was silently dropped in real
Calibre conversions and fell back to justify. The style resolver read it via
Calibre's `Style.get()`, which returns `None` for inherited values; it now reads
`text-align` inheritance-aware via `Style[prop]` (like font-family), with the
`auto` default ignored so unstyled paragraphs are unaffected. Margins and
`text-indent` are unchanged (margins don't inherit; getitem drops the CSS unit on
indent).

`_build_style_resolver` gained an injectable stylizer factory so the inheritance
behavior is unit-tested without Calibre — closing the gap that let this hide
(no test exercised the real Stylizer). Device-verified: direct and inherited
centering both render on a physical Kindle. No-font/no-style output is
byte-identical (tier3_strict golden corpus unchanged).

## 5.4.0 — Embedded font support (#15)

Fonts declared in a source EPUB via `@font-face` now travel inside the `.kfx`
instead of being dropped in favour of the installed Kindle font. Text is mapped
to the correct embedded face (regular / bold / italic / bold-italic per run), so
publisher typography, display faces, and books that ship their own font can
render on-device.

**How it works:** a new `font_table.py` builds a `FontTable` from Calibre's
`@font-face` rules + the OEB manifest bytes. Each used face is emitted as the
image-resource analog pair — `$418` (raw font BLOB) + `$262` (`@font-face`
declaration) — and `FontTable.match()` sets `$11` (font-family) on the relevant
`$157` styles, with `override_kindle_font` implied per style. Real bold/italic
faces suppress the synthetic weight/slant that would otherwise be applied.

**Making it render (device-gate fixes).** Structural verification against
jhowell's `kfxlib` and on-device testing exposed several faults that made the
Kindle ignore embedded fonts; all are fixed:

- **Stylizer never ran.** Calibre passes conversion `opts` as a separate arg;
  the OEB has no `.opts`, so `@font-face` extraction (and the #9 block-CSS
  resolver) silently no-op'd. `_ensure_oeb_opts` attaches opts to the OEB.
- **Inherited `font-family` was dropped.** `Style.get("font-family")` returns
  `None` when inherited from `<body>`; `Style[...]` returns the computed value.
  Since most books set `body { font-family }`, embedding applied to no text.
  Fixed via `_computed_value` (getitem).
- **Font fragments were orphaned.** `$262`/`$418` weren't in the `$270` entity
  map / `$419` index, so the reader couldn't resolve them. Now registered.
- **`$262` keyed wrong.** As a root fragment it must be keyed `fid="$262"` in a
  final KFX (not the family name); the family lives in `$11`.
- **`override_kindle_font`** is set `True` when the book embeds fonts so the
  embedded face is the default (the reader can still switch).
- Per-chunk body `$157` styles are now registered too.

**Verified on a physical Kindle:** embedded faces render (regular / bold /
italic / bold-italic), non-embedded families fall back to the device font, and
no `$593` capability flag is required. Both inline emphasis (`<b>`/`<i>`) and
block-level CSS emphasis (`p { font-weight: bold }`) select the correct embedded
face.

**Scope:** TrueType/OpenType only (WOFF/WOFF2 are skipped with a warning; no new
dependencies). Books with no embeddable fonts produce byte-identical output to
5.3.23 — guaranteed by the `emitted_family is None` path and the tier3_strict
golden corpus.

## 5.3.23 — Dynamic section-position base (#30)

Content and section eid ranges are now disjoint by construction at any chapter
count. `SECTION_POS_BASE` is a floor: sections stay at 10 000 for normal books
and relocate just above the content range only for books that would otherwise
overflow it. Normal books are byte-identical (no re-verification needed). The
#23 scale gate now asserts disjointness directly; the xfail marker has been
removed.

Verified against the upstream `kfxlib` decoder: a 1,170-chapter book that
previously produced 1,141 `duplicate eid` warnings from the range overlap now
produces zero. Device-verified: that book (section eids relocated to ~20k)
navigates correctly on a physical Kindle — late-chapter TOC taps land on target
and the progress readout is sane.

## 5.3.22 — Within-file #anchor chapter splitting (#23)

kfxgen can now split chapters at inline `#anchor` targets inside a single
spine document — not just at EPUB spine-file boundaries.

**Anchor-aware block extraction:** `extract_blocks_from_html` annotates each
block dict with `anchor_ids: list[str]` — the block element's own `id`, the
`id`s of ancestor containers whose first leaf this block is, standalone
`<a id>`/`<a name>` anchors between blocks, and inline-descendant `id`s
(a mid-block anchor snaps to its containing block). This is the per-block
anchor inventory consumed downstream.

**Global block-coordinate assembly:** `_assemble_chapters_by_coordinate`
replaces the old spine-index deduplication path. It walks every spine
document's block list, looks up each block's anchor IDs against an
`_anchor_block_index` built from the OEB TOC, and emits one chapter dict
per matched anchor. Block coordinates (spine index + block offset) serve
as the split points, giving a monotonically ordered, globally consistent
chapter sequence regardless of how many chapters share one spine file.

**Edge cases covered:**
- Front matter before the first anchor becomes its own leading chapter — it
  is NOT merged into Chapter I (so a title/copyright/boilerplate head keeps
  its own entry instead of prepending onto the first real chapter).
- Missing-anchor snap: if a TOC href anchor is absent from the extracted
  blocks, the chapter snaps to just after the previous resolved anchor in
  the same spine file (block 0 only if it is the first entry there), so
  sibling entries stay distinct rather than collapsing or dropping.
- Non-monotonic skip: a TOC entry whose coordinate points earlier than the
  previous one is skipped (reading order preserved, the stray nav entry
  dropped) rather than producing overlapping chapters.
- Tail orphans: spine files after the last TOC coordinate become their own
  chapters (filename-stem titles, image-only files skipped); the last TOC
  chapter ends at the end of its own spine file.

**Measure-first scale gate + #30:** a 400-chapter book stays comfortably in
the KFX `content_max` envelope (peak 3 398, limit 10 000). A realistic
worst case (1 200 chapters × several paragraphs) pushes content positions
to 17 798, past the 10 000 mark — so that test is `xfail(strict=True)`
against #30 (guaranteed position-range rework). Device testing shows the
overlap is tolerated in practice: a 1 170-chapter book (Complete Works of
Shakespeare) renders and its TOC navigates correctly on a physical Kindle,
so #30 is non-urgent.

**Device-verified:** The Great Gatsby (Gutenberg) splits from 3 collapsed
mega-chapters into its 9 real chapters (I–IX) plus front/back matter, and
every TOC entry taps to the correct chapter on a physical Kindle.

## 5.3.21 — Section position-map conformance ($264/$265/$550)

kfxgen's KFX is now parseable by jhowell's `KFX Input` plugin. Previously
the desktop round-trip (`ebook-convert book.kfx out.epub`) hard-failed
while building the position/location map:

```
position_map has extra eids: 10000, 10002, ...
location_map N failed to locate eid 10000 offset 0
```

Root cause: the generator referenced the synthetic section position IDs
(`SECTION_POS_BASE` range) in `$264` and `$550` but omitted them from
`$265`. jhowell's reader resolves every eid in `$264`/`$550` against the
eids defined in `$265`, so the section eids were dangling. The reader's
own walk of the real `$259` content expects each section eid at pid 0
(length 1) of its section — and the jhowell `KFX Output` reference emits
exactly that.

- `$265` now begins each section with its `$260` eid as the pid-0,
  length-1 element, matching the reference (single shared eid namespace).
- Clears all `position_map`/`location_map` errors; `ebook-convert` now
  decodes kfxgen output to EPUB. Verified against the upstream `kfxlib`
  across the golden corpus (0 position/location-map errors).
- A prior attempt that inserted section positions at the wrong offset
  produced phantom boundary markers (TOC nav landed one page past the
  target); placing the eid at the section's real start offset is the
  conformant shape.
- Device-verified: TOC navigation jumps correctly to every chapter on a
  physical Kindle (the `$265` change is device-load-bearing, so this was
  confirmed by sideload, the only render test available for raw `.kfx`).
- Closes #20.

## 5.3.20 — Fix image optimization no-op

Image optimization shipped in 5.3.19 never actually ran. `calibre.utils.img.scale_image`
returns a 3-tuple `(width, height, data)`, but the code unpacked it as a
2-tuple, raising `ValueError` on every image. The error was swallowed and each
image kept its original size, so image-heavy books were unaffected.

- Unpack `scale_image`'s real 3-tuple return in `optimize_image`.
- Fix the unit-test mocks, which returned a 2-tuple and so masked the bug.
- Verified end-to-end: a 308 MB conversion drops to 227 MB (26% off images).
- Re-closes #11 (5.3.19 closed it but the feature was non-functional).

## 5.3.19 — Automatic image optimization

Heavily illustrated books no longer produce huge KFX files. Images whose
longest edge exceeds 2048 px are downscaled and recompressed (JPEG quality
85; PNG kept as PNG) during conversion.

- On by default. Disable with the **Embed original images** output option
  (CLI `--kfxgen-embed-original-images`).
- Tunable via `KFXGEN_IMAGE_MAX_DIM` and `KFXGEN_IMAGE_QUALITY`.
- Closes #11.

## 5.3.18 — Plugin renamed to "kfxgen"

The Calibre plugin now registers as **kfxgen** (previously `KFXGEN`, while
the docs incorrectly called it "KFX Output (kfxgen)"). This disambiguates
it from John Howell's "KFX Output" plugin and makes the name consistent
across the plugin list, `about.txt`, and the docs.

- `name = "kfxgen"` in the plugin wrapper.
- Fixed install/uninstall docs to use the real name (the old
  `--disable-plugin "KFX Output (kfxgen)"` command was wrong and would
  have failed).

Note for anyone who installed an earlier build: Calibre keys plugins by
name, so the renamed plugin installs as a new entry. Remove the old
`KFXGEN` plugin once to avoid a duplicate
(`calibre-customize -r KFXGEN`).

## 5.3.17 — GPL attribution for vendored kfxlib

Licensing-compliance release. No runtime behavior change from 5.3.16.

- Restored the GPL v3 copyright/license headers (John Howell) on the six
  `kfxlib_minimal` files that had lost them during the original trim, and
  marked them as a modified subset of Calibre's `kfxlib`.
- Added a top-level `NOTICE` crediting John Howell / `kfxlib` (GPL v3);
  it now ships inside the plugin zip alongside `LICENSE`.

## 5.3.16 — Packaging and release automation

Maintenance release. No runtime behavior change from 5.3.15.

- Releases are now built and published automatically: pushing a `vX.Y.Z`
  tag builds the plugin zip and attaches it to a GitHub Release (the tag
  must match `version` in `plugin/kfxgen/__init__.py`).
- Removed stale references to internal-only documentation paths from a
  test docstring and the `kfxlib_minimal` README.

## 5.3.15 — Crash fix for chapters with no renderable content

Fixes an `IndexError: list index out of range` in
`native_generator._build_chapter_content` that aborted native KFX
generation (then fell through to a Kindle Previewer timeout) for books
ending in a chapter that emits zero content chunks.

- A chapter emits zero chunks when its only body is an `<img>` whose
  href doesn't resolve to a known body resource — e.g. the converter's
  orphan recovery (\#116) appending a book's own `cover.xhtml`, whose
  image is the separately-handled cover (\#32). `chapter_start_positions`
  then indexed `chunk_positions` out of range for a trailing empty
  chapter; a middle empty chapter silently aimed its TOC entry at the
  next chapter.
- Generator (defensive): emits a single placeholder chunk for any
  chapter that would otherwise produce none, so every chapter owns a
  navigable content position and the per-chapter arrays stay aligned.
  No content is lost; the fix is independent of why a chapter is empty.
- Converter (root cause): orphan recovery now skips spine items that
  have no real text once IMG tokens are removed — i.e. image-only pages
  such as the EPUB's own `cover.xhtml`. This stops the junk trailing
  chapter from being created in the first place (no trailing blank
  page), and is consistent with the existing \#6 policy that already
  declines to recover image-only chapters. Text-bearing orphans still
  recover unchanged.
- Regression tests: `TestEmptyChapterDoesNotCrash` (generator, trailing
  and middle image-only chapters) and `TestImageOnlyOrphanSkipped`
  (converter, cover orphan skipped, text orphan still recovered).

## 5.3.14 — Anchor-collapse fix for in-page TOC navigation (\#116)

Fixes catastrophic content loss for EPUBs whose TOC navigates within a
spine file via `#anchors` (glossary-style books, e.g. one entry per
letter pointing into the same file). `extract_chapters_from_oeb` was
absorbing every orphan spine item between an anchored TOC entry and
the next distinct anchor into a single chapter, which the KFX writer
then truncated at the position-id envelope.

- **\#116** dedup-aware forward-extension: a TOC successor sharing the
  current entry's spine index now stops the search instead of being
  skipped through. Higher-index successors still extend (Calibre's
  split-at-page-break case, unchanged). Non-monotonic successors
  (`nxt < start`) skip and keep looking.
- **\#116** orphan recovery: spine items left unclaimed by the TOC
  loop are appended as additional chapters. Titles from
  dedup-dropped TOC entries feed in first so chapter labels are real
  letters (A, B, C, …) instead of internal filename stems.

Impact on the 90-book Project Gutenberg baseline (`research/gutenberg-top-90-baseline/`):
CIA World Factbook 2006 went from 191 KB / 3,025 words (0.2% word
retention) to 11.5 MB / 65,100 words (98.0%). All 7 previously
sub-90% books now ≥97.7%. 0/90 regressions.

Repo/tooling hygiene (not in the plugin payload): two new baseline
runners under `research/` (`baseline_runner.py` direct-Python,
`baseline_runner_calibre.py` ebook-convert) capture per-book metrics
against the committed `BASELINE.md` snapshots. The legacy research
helper `convert_epub_to_kfx.py` was brought to parity with the
production plugin (spine-driven `build_chapters`, IMG-token emission,
body-image extraction, `images=` argument plumbed through).

## 5.3.13 — Security/code-review fix batch

Shipped plugin fixes from the 2026-05-16 review:

- **\#107** half-title pages no longer leak their structural TOC label
  ("Half Title Page") onto the page; recognized as front matter and
  rendered title-only per print convention.
- **\#102** `_safe_write_bytes` accepts `os.PathLike` (e.g. `pathlib.Path`),
  not just `str`; `os.fspath` normalization keeps every traversal/symlink
  guard intact.
- **\#105** replaced deprecated `locale.getdefaultlocale()` (removed in
  Python 3.15) with `locale.getencoding()` + a pre-3.11 fallback.

Repo/tooling hygiene (not in the plugin payload): exact dependency
pins (\#103), unused Pillow removed (\#104), `.gstack/` ignored (\#106),
and `build_plugin.py` now reads the real version source instead of
colliding with `minimum_calibre_version` and mislabeling builds 5.0.0
(\#114).

## 5.3.10 — Kindle home-screen thumbnail extraction (\#39)

Two metadata changes that enable Kindle to extract a cover thumbnail
from a side-loaded KFX on devices that support local thumbnail
generation (Paperwhite, Oasis+):

1. **Cover `$164` now includes `$162: 'image/jpg'`** (or `'image/png'`).
   The original `kp_calibre_converter.py` documentation flagged this
   field as required for "thumbnail display"; we had previously
   omitted it because reference Calibre KFX files don't always
   include it on body images. Cover specifically needs it.
2. **ASIN format changed from `ASIN_<10>` (15 total) to 32-char
   alphanumeric** (no prefix). Reference shape is e.g.
   `'NRHEO70SKAG5UVR2SSWENJ42365REDE2'`. The short prefix-format ASIN
   inhibits thumbnail extraction.

### Device validation

| Kindle model | Pre-fix | Post-fix |
|---|---|---|
| Paperwhite | ❌ no thumbnail | ✅ thumbnail |
| Voyage (older) | ❌ | ❌ (no local extraction at all — firmware limitation) |

The Voyage doesn't extract local thumbnails regardless of file shape;
that's a device limitation, not a kfxgen bug. Paperwhite and newer
devices do, and these two metadata changes are sufficient.

### Tests

`TestThumbnailFix`:
- `test_cover_164_has_mime_type`: cover `$164` includes `$162: 'image/jpg'`
- `test_asin_is_32_chars_no_prefix`: ASIN is 32-char alphanumeric

Both verified to fail on pre-fix code, pass on post-fix. 41/41 unit
tests pass.

### Open question

Which of the two changes is the active ingredient for thumbnail
extraction (could be `$162`, the ASIN format, or both together) is
not isolated. Both are minimal-risk; shipping together.

## 5.3.9 — Suppress redundant chapter-title headings (\#33)

Image-only chapters (map pages, diagram pages) and Title Page chapters no
longer render the chapter-title TOC name as a heading text chunk above
the actual content. Previously, opening "Title Page" showed the literal
words "Title Page" above the typeset book title, and "Maps" / "Family
Tree" showed those names as headings on top of their respective images.

### Implementation

`_build_chapter_content` now skips the title heading chunk when:

1. `_is_cover` flag is set (already from \#32 — synthetic cover chapter).
2. `_omit_title_heading` flag is set (set by `_replace_title_page` in
   the converter for chapters whose body is replaced with title+author
   text, which already conveys the same information as the chapter
   title).
3. The body content (after title-prefix stripping) contains image
   tokens but no real text — auto-detected for chapters whose XHTML
   body is just `<img>` tags.

### Tests

`TestImageOnlyChapterHeadings`:
- `test_image_only_chapter_skips_heading`: image-only chapter's TOC
  target points at the image directly, not at a heading text chunk.
  Real text chapters still keep their heading.
- `test_omit_title_heading_flag_suppresses_heading`: a chapter with
  `_omit_title_heading: True` and 3 body paragraphs produces 3 chunks,
  not 4 (no heading).

Both verified to fail on pre-fix code, pass on post-fix. 39/39 unit
tests pass.

### Device validation (real-book corpus)

- ✅ Title Page shows just the title and author (no redundant
  "Title Page" heading)
- ✅ Map page shows the image without a redundant chapter heading
- ✅ Diagram page shows the image without a redundant chapter heading
- ✅ Real chapters still display their titles
- ✅ Nav-pane "Go to" still navigates to all chapters
- ✅ TOC links, progress, body images, glossary unchanged

## 5.3.8 — Cover image in reading flow (\#32)

When a cover_image is provided to `generate_full_book`, the cover now
appears as the first reading page on Kindle. Previously the cover was
metadata-only — referenced by `$490` for the listing thumbnail but
never rendered as content.

### Implementation

`generate_full_book` prepends a synthetic chapter at index 0 when a
cover is present. The chapter:

- Has no heading text (`_is_cover` flag in `_build_chapter_content`
  skips the title chunk emission).
- Has no TOC entry (`_omit_from_toc` flag filters it out of the
  `$389` nav-pane build).
- Contains a single image entry referencing the cover via the
  standard `image_resources` token mechanism, using the synthetic
  basename `__kfxgen_cover__`.
- Picks up the existing image-style classification — covers (typically
  >600px both dimensions) get `s_img_page` (full-page 100% height).

`toc_link target_chapter_idx` values in subsequent chapters shift by
+1 to account for the new chapter at index 0.

### Tests

`TestCoverInReadingFlow` asserts:
- Exactly one `$259` entry references the cover resource when
  `cover_image` is provided.
- The cover chapter is NOT in the `$389` TOC nav-pane.

`test_cover_referenced_from_259_when_provided` verified to fail on
pre-fix code (got 0 references), pass on post-fix. 37/37 unit tests
pass.

### Out of scope

Kindle home-screen thumbnail extraction for side-loaded PDOC files
remains unreliable. The `$490 cover_image` metadata is correctly set
and matches reference's structure — the file is shape-correct. Kindle's
local thumbnail rendering for personal documents has known issues
unrelated to the KFX file contents.

## 5.3.7 — In-book Contents page hyperlinks (\#30)

Tapping a chapter title link on the in-book Contents page now jumps to
the target chapter on real Kindle devices. This is a long-standing bug
that was never working in any version of kfxgen, including v5.2.0.

### Diagnosis

Reference Calibre KFX uses `$142` character-span markers for inline
hyperlinks; we were using entry-level `$179`. The two look similar in
the structural-diff harness but Kindle treats them differently:

- Entry-level `$179`: structural reference, **not tappable**.
- `$142` character span with `$179` inside: inline hyperlink, **tappable**.

Reference's Contents storyline shape:
```
{$155: 8060, $157: 's20', $159: $269,
 $142: [{$143: 0, $144: 10, $179: 'a7XC', $157: 's852'}],
 $145: {name: 'content_1', $403: 25}}
```

Ours was:
```
{$155: 1064, $157: 's0_link', $159: $269, $145: ...,
 $179: 'toc_anchor_0'}        ← entry-level, non-tappable
```

### Fix

`build_fragment_259` now emits `$142` character spans for link entries:

- Entry's `$157` is the body style (was the link/underline style).
- The link style lives inside the `$142` span as the span's `$157`.
- `$144` is the chunk's text length (so the whole chapter title is the
  tappable region).
- `$179` moves from entry level into the span.

Two new `build_fragment_259` parameters: `link_styles` and
`link_text_lengths`, populated alongside `link_targets` by
`_build_chapter_content`.

### Test coverage

`TestInlineHyperlinks::test_link_emitted_as_142_span_not_entry_level_179`
asserts:
- At least one `$259` entry with `$142` exists when toc_links are passed.
- Link entries do NOT have entry-level `$179`.
- Span has `$143` (start), `$144` (length), `$179` (anchor), `$157` (style).

Verified to fail on pre-fix code (no `$142` spans found), pass on post-fix.
35/35 unit tests pass.

### Device validation (real-book corpus)

- ✅ TOC links on in-book Contents page now jump to target chapters
- ✅ Nav-pane "Go to" still works
- ✅ Progress, body images, glossary, chapter ornaments all unchanged

## 5.3.6 — Per-chapter $145 content fragments (\#2)

Replaces the singleton `content_1` $145 fragment that held every paragraph
in the book (~1.3MB on the test corpus, ~7300 paragraphs) with one $145 per
chapter (`content_1`, `content_2`, ..., `content_N`). Each $259 storyline
references its own chapter's content fragment; $403 indices reset to 0
at the start of every chapter instead of running globally.

### Why

- Reference Calibre KFX emits 149 $145 fragments per book on the test
  corpus; ours had 1.
- Singleton walked the entire book's text array on every nav lookup.
- Reattempt of the v5.3.0/5.3.1 Phase 2 work that was rolled back as
  collateral damage in v5.3.2 — root-cause analysis later showed the
  actual progress regression came from body image emission (fixed in
  v5.3.4/5.3.5), not from per-chapter $145.
- Unblocks \#3 (nested $259 glossary fix) which depends on per-chapter $145
  to address its content correctly.

### Impact

- Test corpus: 1 → 73 $145 fragments (one per chapter).
- No user-visible change. Real-device validated: progress, nav-pane
  "Go to", glossary, body images all unchanged.

### Test coverage

`TestPerChapterContentFragments` asserts:
- $145 count == chapter count
- Storyline `lN` children reference `content_{N+1}` with $403 reset to 0

Both verified to fail on pre-fix code, pass on post-fix code.

## 5.3.5 — Body image rendering on Kindle (\#4)

Body images now render on Kindle. Closes the rendering half of \#4 (the
position-map guard shipped in v5.3.4 covered the progress regression).
Real-device validated on the test corpus: maps, diagrams, chapter
ornaments all visible; nav-pane, progress, and glossary unchanged.

### Three bugs fixed

1. **Image entries used the wrong style.** Image $259 entries pointed
   at the per-chapter body text style (`s1`), which has no
   image-specific layout attributes. Kindle accepted the structure but
   couldn't render the image. Fix: `build_fragment_157_image()` emits
   dedicated image styles matching the reference shape, with three
   variants picked by image dimensions:
   - `s_img_sm` (3em × 3em) for small square ornaments (≤300px both
     dims, ratio ≤ 1.4)
   - `s_img` (9.626% height) for wide rule-style decorations
   - `s_img_page` (100% height) for full-page images like maps

2. **Image tokens were silently dropped.** The v5.3.2 rollback left
   `_walk_paragraph_with_imgs` discarding every `<img>` tag inside
   `<p>`/`<div>` blocks; only bare `<img>` directly under `<body>` got
   tokenized. Result: all image references on the test corpus ended up
   stuffed into a single back-matter chapter (the appendix file with
   `<body>`-level imgs). Fix: restore proper IMG token emission. Image
   refs now distribute across 67/71 storylines instead of 1/71.

3. **Image positions weren't navigable.** Reference includes ALL image
   `$259` entry positions in `$265` (108/108 on the test corpus). The
   v5.3.4 fix went the wrong direction by excluding image positions
   from `$264`/`$550` to match `$265`'s exclusion. Right answer:
   include image positions everywhere. Without `$265` entries, image
   positions are unresolvable, and Kindle can't navigate to chapters
   whose TOC target sits in an image-heavy storyline (diagram and
   map pages). Fix: image chunks get a synthetic +1 char-offset slot in
   `$265`, and `$264`/`$550` restore the original "include all chunk
   positions" behavior.

### Test coverage

`TestImagePositionsConsistent` now asserts both halves of the position-
map invariant: image entry positions appear in $265, and every $264/$550
content position is a subset of $265. The class was renamed (was
`TestImagePositionsExcludedFromIndex`, named for the wrong invariant).

Body image emission re-enabled in `converter.py`. Cover-in-reading-flow
(cover never appears as the first reading page) and image-only-chapter
heading (literal "Title Page" text rendered above the title-page image)
are pre-existing limitations, surfaced now that body images render.
Tracked as \#32 and \#33 respectively.

## 5.3.4 — Defensive position-map guard for body image emission (\#4)

Root-caused the v5.3.x progress=100%-at-start regression that fires when
body images are emitted: image-chunk position IDs were being written
into `$264` (positions index per section) and `$550` (page-break list)
but were already excluded from `$265` (char-offset → position-id map),
because images aren't char-addressable. Position IDs that exist in
`$264`/`$550` but have no `$265` entry can't be resolved by Kindle's
progress walk, so progress falls back to the degenerate end-of-book
state.

Fix applies the same image-exclusion logic to `$264` and `$550` that
already governed `$265`. All three position-related fragments now stay
internally consistent regardless of how many image chunks a chapter
contains.

Body image emission stays disabled in `converter.py` (v5.3.2 behavior
preserved) — Kindle accepts the new structure but doesn't actually
render the embedded images yet, which is a separate rendering bug.
This change is the defensive guard for the next image-rendering
attempt: when emission is re-enabled, progress will not regress.

Device-validated on the test corpus: progress shows sensible % at start,
nav-pane "Go to" jumps to the right chapter.

New regression test (`TestImagePositionsExcludedFromIndex`) asserts
that every content position appearing in `$264`/`$550` also appears in
`$265` — confirmed to fail on the broken code, pass on the fix.

## 5.3.3 — Narrow split-recovery in extract_chapters_from_oeb (\#17)

Issue \#1's original fix (commit 4de5168, v5.2.0) used wide forward-
absorption: every TOC entry absorbed all spine items up to the next
TOC-referenced item. This recovered split-at-page-break chapters but
caused the *last* TOC entry to absorb unrelated trailing back-matter
(e.g. `next-reads.xhtml`), shifting KFX nav positions and breaking
nav-pane navigation for end-of-book sections (diagram pages, glossary,
appendix).

Narrowed: chapters now own only their own spine item by default, and
extend forward only when a *later* TOC entry has a valid spine index
further downstream (meaning there genuinely are orphan spine items
between this TOC anchor and the next). Last TOC entry stops at its
own spine item — no trailing absorption.

Also adds two diagnostic warn-logs for visibility into TOC mapping
edge cases (entries dropped because their href isn't in spine; entries
skipped because their spine index was already claimed).

Verified on real Kindle device with the test corpus:
- Diagram pages, glossary, and appendix reachable in nav-pane
- Other chapters' nav unchanged

The unrelated `is_glossary` plumbing that was prepared for the disabled
$269→$270 patch in the original v5.2.1 work is *not* included — Phase 3
nested $259 was reverted in v5.3.2 and the flag is dead code now.

## 5.3.2 — Roll back roadmap-\#7 features that broke real Kindle nav

Bisecting on a real Kindle device exposed multiple Kindle-side
incompatibilities in the v5.3.0/5.3.1 output. None of these were
caught by the structural-diff harness (the file looked correct) — they
manifested as user-visible nav and progress regressions:

- **Kindle nav-pane TOC button missing** — Phase 3 nested `$259`
  storyline structure made Kindle stop recognizing the book as having
  navigable structure. **Reverted to flat `$259` (v5.2.0 shape).**
- **Progress indicator stuck at 100%** at the start of the book —
  Phase 4a body image emission (`$164`/`$417` resource pairs registered
  in `$419`/`$270`) triggered the regression. Cover image alone is
  fine. **Body image emission disabled (no body images render).**
- **`SECTION_POS_BASE` widening** (5.3.1) was speculative and untested
  on device. **Reverted to 10000.**

To untangle interactions, a few additional features were also rolled
back as collateral damage. They'll need re-implementation that doesn't
trip Kindle the same way:

- Per-chapter `$145` content fragments (\#2 reopens) — back to
  singleton `content_1` like v5.2.0.
- Manifest TOC fallback (\#6 reopens) — Title Page and Maps drop again.
- Position-range ceiling assertion (\#19 reopens) — removed; chunk
  positions may arithmetically collide with section positions like
  v5.2.0 did.
- Inline image entries in `$259` (\#3 / \#4 reopen) — `<img>` tags
  drop during text extraction.

Tests covering the reverted features deleted (`test_nested_storyline`,
`test_image_content_rewriting`, `test_resource_pipeline`,
`TestPerChapterContentFragments`, `TestPositionRangeCeiling`,
`test_toc_entry_in_manifest_only_is_recovered`).

What stays from v5.3.0/5.3.1:

- `$157` style sharing (\#5) — still active; no impact on nav.
- Cover-image href tracking (PR \#20 review fix) — still relevant for
  the cover-only case; no body-image collisions to worry about now.
- Centralized version (\#23) — single source of truth in
  `plugin/kfxgen/__init__.py`.
- `build_plugin.sh` refresh (\#18) — still works.
- `tools/` (kfxdiff, kfxanalyze, glossary_compare) — still useful for
  diagnosing future structural divergence.

What needs new work (issues reopened):

- **\#2** per-chapter `$145` — needs an implementation that doesn't
  break Kindle progress display.
- **\#3** nested `$259` storylines — needs a shape Kindle recognizes
  as structured (current attempt loses TOC button).
- **\#4** image / resource pipeline — needs a way to emit body image
  resources without breaking progress display.
- **\#6** manifest TOC fallback — needs to handle near-empty bodies
  without confusing Kindle (likely tied to \#4).

Verified on Kindle device with the test corpus:
- Cover image renders ✓
- Kindle nav-pane TOC button visible ✓
- Tap TOC entry in nav-pane jumps to chapter ✓
- Progress indicator shows sensible % at start ✓
- Glossary readable (chapter symbols not rendered) ✓
- In-book Contents page links page-turn rather than jump (this never
  worked in any version including v5.2.0; tracked separately).

## 5.3.1 — Centralize version string

Single source of truth in `plugin/kfxgen/__init__.py`. Functional
output unchanged from 5.3.0.

## 5.3.0 — Structural-match parity with Calibre KFX Output

The roadmap-\#7 release. Closes the major structural deltas between
kfxgen's native generator and Calibre's KFX Output (jhowell) gold-
standard, while preserving the 20–30× speedup over Kindle Previewer 3.

### Generator changes

- **Per-chapter `$145` content fragments** (\#2, PR \#14). Each chapter
  now owns its own `$145` instead of a singleton 1.3 MB `content_1`
  shared across the book. Per-chapter `$403` indices reset to 0.
- **Nested `$259` storyline structure** (\#3, PR \#16). One outer entry
  per chapter wrapping nested `$146` children — the structural fix for
  the glossary "definitions running together" rendering bug.
  Makes the disabled `$269→$270` block-display patch obsolete.
- **`$157` style sharing** (\#5, PR \#13). Identical attribute fingerprints
  share one fragment instead of cloning per chapter (test corpus:
  143 → 6 styles).
- **Image / resource pipeline** (\#4, PRs \#20 + \#21). `$164` (manifest)
  and `$417` (blob) pairs emitted for every spine-referenced image in
  the OEB manifest. `<img>` tags in body XHTML are preserved as
  placeholder tokens through text extraction, then rewritten into
  nested `$259` image children with `$159: $271`, `$175: <resource>`,
  `$584: <alt>`. Cover-image handling unchanged.

### Converter changes

- **Manifest fallback for TOC entries missing from spine** (\#6, PR \#13).
  When a TOC href doesn't resolve to any spine item, falls back to
  `oeb_book.manifest` lookup (exact href, then basename). `extract_cover_image`
  now returns `(bytes, href)` so the body-image pipeline can exclude
  the cover regardless of which discovery method located it.
- **Image format pre-filtering** (PR \#20 review). Unsupported formats
  (GIF, WebP, etc.) are detected in `extract_images_from_oeb` with a
  warning that names the offending file, instead of being silently
  dropped in the generator.

### Tooling

- **`tools/`** (PR \#22): `kfxdiff.py`, `kfxanalyze.py`, `glossary_compare.py`
  for structural comparison against gold-standard reference KFX files.
  Used during the roadmap-\#7 work; kept for future regression analysis.
- **`tests/benchmarks/`** (PR \#22): performance regression guards
  ensuring the speedup over jhowell's plugin survives future refactors.

### Bug fixes

- `$265` outer-position survival assertion (Phase 3 review). Guards
  against silent TOC breakage if a future change reorders char-offset
  accumulation.
- Cover double-emit prevented for EPUBs that define their cover via
  OPF `<guide>` rather than `metadata.cover` (PR \#20 review).
- `image_resources` keyed by basename so `<img src="../images/x.jpg">`
  in spine XHTML resolves against manifest `OEBPS/images/x.jpg`.
- Title Page and Maps in image-only XHTML files now recover as their
  own sections (Phase 4b side effect — `<img>` token preservation
  makes their bodies non-empty for spine extraction).

### Tests

- 65 unit + benchmark tests (was 13 at v5.2.0).
- New `tests/unit/test_position_map.py` with 4 nav-invariant regression
  guards (Z3 sentinel, `$265` content-only, range no-overlap, TOC
  points to content).
- New per-feature suites: `test_converter.py`, `test_nested_storyline.py`,
  `test_resource_pipeline.py`, `test_image_content_rewriting.py`.

### Real-book corpus structural diff

| Metric | v5.2.0 | v5.3.0 | Calibre KFX Output reference |
|---|---|---|---|
| `$145/$259/$260` | 71/71/71 | 73/73/73 | 76/76/76 |
| `$157` styles | 143 | 6 | 80 |
| `$164/$417` resources | 1/1 | 46/46 | 46/46 |
| Inline `$259:$271` images | 0 | 203 | (similar) |
| Total fragments | 441 | 474 | 642 |
| File size | 3.2 MB | 8.6 MB | 8.1 MB |

## Notes

- A separate v5.2.1 narrowed split-fix is tracked under \#17. It was
  never released; the wide-absorption fix in v5.2.0 (commit 4de5168)
  is what's currently shipped on `main` for issue \#1. The narrowed
  variant remains an open candidate pending a Kindle device test.
- `is_glossary` plumbing that was prepared for the disabled
  `$269→$270` patch was made obsolete by Phase 3's nested `$259`
  structure and is not part of any release.

## 5.2.0 — TOC off-by-one fix and diagnostic tools

Pre-roadmap baseline.
