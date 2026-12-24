# Interactive drawing workspace

Development work on `feature/steel-baseplates`; full application validation is
pending. This document describes the candidate, not a published release.

## View tabs

Tabs name their actual view; sheet tabs use the sheet number. Names fit within
88–180 pixel tabs, with a separate close target. Overflow is reachable with the
arrow buttons and the mouse wheel over the strip. Activating an overflow tab
reveals it. Reordering preserves view identity. Changing a plan storey opens or
focuses its matching view tab rather than repurposing another tab.

A tiled sheet remains a sheet when the plan pane receives focus; the right pane's
caption and rendered content must agree. This fixes an existing case where a
sheet caption could sit above a 3D rendering.

## Sheets and viewports

Under the drawing ribbon, **All sheets** opens a board of real sheets. The board
uses the same retained drawing data as individual sheets; offscreen cards are
culled. Double-click a sheet to open it. Middle drag pans and the wheel zooms
about the pointer. **Fit sheet** resets the camera.

A plan, section or schedule is placed by dragging its row from the project
browser onto an open sheet (#128). While it is dragged, its frame follows the
pointer as it will land: a drawing's edges or middle line up with another
viewport's within 8 pixels, else its centre lands on the sheet's 5 mm grid; a
schedule's top left corner lands on the grid. A view already on a sheet is
refused with a message naming that sheet, since a view sits on one sheet; a
schedule may stand on many, its view made with the first placement. A row
pressed and released without dragging opens the view, as a click does.

### A sheet prints whole

**Place view** (PV) seats the view where it fits with its title, clear of the
title block, the legend and the other viewports (`settle bim viewport … of
sheet`, `views/sheets/bim_sheet.dl`). What gives way when it does not fit
follows drawing practice: a drawing keeps its scale and the paper follows it.

- A sheet whose paper nobody chose takes the smallest standard paper, A4 to A0,
  on which the view fits at its scale: from A4 up for the sheet's only view,
  from the sheet's paper up beside other views (a paper never shrinks under
  views already placed).
- A sheet whose paper or turn was set in its properties, and every page of a
  sheetview, keeps its paper (`bim sheet … keeps its paper`, setting 2400700).
  The view then takes the next standard scale of NEN-EN-ISO 5455 at which it
  fits. That also happens when A0 is too small.
- The message says what changed; both are one undo step.

A view can still end up where it does not fit: dragged there, its scale or
the model changed afterwards, or no paper and scale holding it. Revit prints
such a viewport over the title block; here the sheet clips it instead (`the
bim print area of viewport`): to the drawing frame, or, when it lies over the
title block, to the clear part of the frame beside or above the title block
that holds most of it. The editor outlines the whole of a clipped view in red
and states the fault in red at the top of the sheet pane; neither is printed.
Exporting such a sheet repeats the fault in the status message.

The legend stands above the title block. When a viewport lies over that
place it moves to the first free one of: left of the title block on the lower
border, the upper right corner, the upper left corner. With none free it is
left out, which is a placement fault (`the bim placement fault of sheet`). It
lists what the sheet's views draw: cut elements, grids, levels and height
chains for sections, grids and levels for elevations, and for plans the
section and elevation marks, dimensions, room labels, floor levels and centre
lines their drawing types apply.

New sheets are numbered one past the highest `A-` number there is, from A-101
(`the bim next sheet number after`): after A-109 comes A-110, and a number
below the highest that a deleted sheet left free stays free.

On an individual sheet, click a viewport to select it. Drag it to move it;
Ctrl-drag previews a copy; G and C pick a destination; Escape cancels, and
lets go of the selected viewport. Delete removes the placement, keeping the
model view. The selected viewport carries its own actions instead of ribbon
buttons (#112): its properties show its view, scale and **Title type** (a menu:
**Title**, **Title + line**, **No title**; the second includes the viewport
number and a horizontal title line), and its context menu (right click) and
the floating toolbar offer Activate, Open view, the title types, Move, Copy
and Delete. The View tab's Viewport chooser keeps only All sheets and Fit sheet.

Double-click a plan viewport, or Activate it, to edit its model. Escape (with
nothing selected and no tool running), a click outside, or Deactivate on the
floating toolbar or context menu returns to paper editing. Section activation
opens the linked section in its own tab. Schedule activation and the full set
of in-place section editing tools remain follow-up work.

Viewport copies reference the same model view. They are placements, not copied
building geometry. Camera changes and drag previews do not edit the document;
accepted placement/type changes use normal transactions and undo.

## Sheetviews: books of sheets

A sheetview (#135) is a book of sheets, such as a detail book or a set of
workshop drawings (`bim sheetview record` in `views/sheets/records.dl`, the
operations in `views/sheets/bim_sheetview.dl`). Its pages are ordinary
sheets in order, so viewports, dragging views onto a page, tabs and the
one-sheet exports work on a page unchanged. A page's number is the book's
prefix and its place, two digits at least (`D-` and the third page give
`D-03`); adding, moving or removing a page, putting a contents page in front
or renaming the book renumbers its pages. A number another sheet already has
is refused, and the change with it. A sheet in no book is a sheetview of one
page by itself: models from before books load unchanged, and their file has
no `sheetview` lines.

The project browser shows **Sheetviews**: each book with its page count, its
pages under it (clicking the book opens its first page), then the sheets in
no book. On the View tab the group is called **Sheetviews**; next to New
sheet, the **Sheetview** chooser holds New sheetview, Contents page, PDF book,
Add page, Page earlier, Page later and Remove page. A page's context menu
offers the page commands and PDF book. A page's title block says "page 3 of
10"; a contents page lists the book's other pages with their numbers and
names. **PDF book** (also under Collaborate → Export → Open sheetview) writes
every page of the open sheet's book as one multi-page PDF named after the
book; for a sheet in no book it writes that sheet alone.

### Workshop pages

1. Choose **View → Sheetview → New sheetview** or open a page of an existing
   book in the active tab. The first page in a new book is yours to keep.
2. Choose **View → Sheetview → Workshop pages → Update pages**. Each steel
   connection, reinforcement cage and wall reinforcement assembly gets a
   numbered page with its name or mark. Place the views you need on each page.
3. Add, rename or delete assemblies in the editor. After the first update,
   linked books follow these edits automatically. **Ctrl+Z** reverses the
   edit and its page changes together. If a custom or duplicate page number
   prevents safe renumbering, the edit stands and all books stay as they were.
   Resolve the numbering and choose **Update pages** to catch up.
4. Choose **Update pages** after changes made outside the editor, including
   direct model or API edits. Repeating an update on an unchanged book leaves
   the undo history intact.

Use **Detach page** before giving a generated page a title of your own.
It stays in the book and keeps its place for that assembly. **Pin page**
links its title again on the next update. If the source disappears, updating
removes empty pinned pages. Detached pages and pages with placed views,
title block edits or other overrides become ordinary pages.

Assembly-specific views and wall panel drawings remain open under
#135, #134 and #123. The properties panel still needs
controls for the book name and prefix. The browser still needs drag sorting
and collapsible books.

## Retained rendering

Paper, sheet framing, and each viewport have independent GPU canvas buffers.
Drawings are recorded in canonical paper units (one unit/mm). Camera changes and
viewport drag previews upload only a 16-byte instance transform, without parsing
source coordinates or restreaming drawing vertices. Different sheets and tiled
panes can use different transforms in the same frame. The shader does not use an
oversized Vulkan viewport or one mutable shared camera uniform.

Changes in document revision or view-local visibility regenerate the affected
visible sheet cache. The current invalidation is conservative: even a placement
commit invalidates the sheet's recording. First-time recording of a detailed
sheet is still synchronous; this needs separate latency measurements.

## Image references

**Collaborate → Import → Image** adds a linked PNG as a view-owned 2D object.
It is initially 5 metres wide, with the image's aspect ratio. Instance selection,
position, rotation, move, hide and duplicate remain available. PNG decoding and
GPU upload happen on import/cache miss; pan and zoom reuse the RGBA texture.
The image layer uses two triangles, independently of image resolution.

Limits: 8192 pixels per side, 16 megapixels decoded, 64 MiB encoded input, and
256 MiB of resident RGBA payload across images. These limits do not represent the
application's total memory footprint. Missing or invalid files are negatively
cached instead of being retried every frame. Linked files must remain accessible;
they are not embedded in the model. External file changes are not watched.
JPEG import, an image-specific scale/crop properties panel, and raster embedding
in PDF/SVG export remain follow-up work. Physical building objects continue to
come from editable 3D model geometry, not raster references.

The decoder calls the simplified libpng 1.6 API from DynLex. Its layout and output
format follow the [libpng 1.6 header](https://github.com/pnggroup/libpng/blob/v1.6.43/png.h).
Linux requires `libpng16.so.16`; Windows dependency/name mapping needs validation
before a Windows installer is released.

## Validation and coordination

- `images`: 17 checks passed (RGBA, palette, alpha, limits, view scope, native/IfcX roundtrip).
- `sheet_workspace`: 12 checks passed (camera anchoring, viewport copy/type/delete, persistence).
- `workspace_tabs`: 15 checks passed (reordering, bounded widths, overflow and shrinking).
- `viewport_overlay`: existing 7 checks passed with the extended GPU batch record.
- GPU probe: independent red/green image textures and canvases at three transforms,
  followed by a blue canvas-text sample, visually checked on Vulkan. The probe
  also forces vertex-buffer growth beyond 100,000 vertices and transform-buffer
  growth beyond 40 draws, with an additional clipped 100× zoom draw.
- Full app build, integrated UI interaction, export regression and frame-rate
  measurements are pending. These headless checks do not establish a high FPS.

The two changed SPIR-V assets were rebuilt using isolated DynLex `95d87e0e` plus
this repository's shader extensions. Native app compilation still uses the
previously working compiler; the upstream native compiler is not promoted.

Commands **2270–2281** are reserved for images and sheet workspace operations
(2280 activates the selected viewport, 2281 opens its view).
Commands **2282–2288** are the sheetview's: 2282 New sheetview, 2283 Add page,
2284 Page earlier, 2285 Page later, 2286 Remove page, 2287 Contents page and
2288 PDF book (the window's).
Workshop pages use **2493** Update pages, **2494** Detach page and **2495**
Pin page. The sheet settings **2403100**, **2403101** and **2403102** hold
the source ID, the detached flag and the originating book ID. When the last
source disappears, the book also stores **2403102** on its own ID so it can
resume updates after reopening. Regeneration or dissolving the book clears
this marker. A new book cannot take ownership of a sheet adopted from a
dissolved book.
Sheet viewport title settings use **2400600 + viewport index**, stored on the
sheet. Index shifts on delete and copy preserve this metadata. No model-format
version bump is needed.

The integrated app attempt `/tmp/obs-sheet-tabs-app-r6` was stopped by the memory
guard at 619,852 KiB available memory. No compiler diagnostics were produced,
but there is no usable binary and the combined self-tests did not run. The
existing user application and its unsaved edits were preserved. A further heavy
build needs a different memory/build strategy; it is not automatically retried.

The app-only retry r7 stopped on an operand-grouping diagnostic in the SVG paper
corner constructor. Coordinate member expressions at that call and the new
sheet renderer are now parenthesized explicitly. The full app remains unvalidated;
pushing this development snapshot to main is not a release or an installer build.
