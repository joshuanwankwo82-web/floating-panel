# Floating Panel

Floating Panel is a desktop editor for drawing responsive website wireframes, turning them into interactive browser prototypes, and handing their behaviour specifications to developers. It uses Python, PySide6 and QML; the exported prototype uses HTML, CSS, JavaScript and inline SVG.

## What this project is trying to achieve

Use one editable project to answer three questions: **Where does each item go? What happens when someone interacts with it? How should it behave in the browser?** A designer can place items precisely on the artboard, set breakpoints and component states, and connect interactions across pages. A developer can open the exported prototype to observe the behaviour and consult a separate handoff report for the configured rules, stable IDs, and notes.

## What you can build today

- Editable multi-page wireframes with desktop, tablet, and phone presets, extendable artboards, positioning controls, templates, vector paths, Google Material Symbols and Google Fonts.
- A navigable browser prototype with anchors, page links, overlays, component states, responsive grids, form validation and simulated submission outcomes.
- Three output types: an **editable JSON project**, an **interactive HTML prototype** (canvas-fit or responsive reflow), and a **printable developer handoff report**.

The prototype is **not a production website or backend**. Forms do not send data, the setup catalog does not install frameworks, and the in-editor layout preview does not replace checking the export in a browser.

## Run locally

```sh
python -m pip install -r requirements.txt
python main.py
```

Run these commands from the project folder. `main.py` starts the app, `Panel.qml` defines the editor, `canvas.js` handles artboard and grid geometry, and `export_design.py` builds HTML output. The window supports native minimize and close controls; always-on-top behaviour depends on the window manager.

On launch, enter a project name and search the demo frontend catalog. Check one or more results and click **Create project** to unlock the canvas. The selection appears in the title bar; this demo does not install frameworks or generate project files.

The setup dialog shows your checked technologies as you select them, even when you change the search. Use the close button in the panel’s native title bar to cancel and close the panel.

The frontend catalog is maintained in `catalog.js`. Search by technology or category.

Click × next to a selected technology to remove it. Check it again in the catalog to add it back.

Use the platform filter to browse web, mobile, or both. Search also matches categories.

Choose Web app or Mobile app before creating a project. After setup, the canvas shows a Figma-style 12-column web or 4-column mobile artboard with an 8-pixel baseline grid. It is a layout guide, not a Figma integration.

### Navigate the artboard

Scroll a mouse wheel or use Ctrl + scroll to zoom (up to 1500%). Precision touchpad scrolling pans; pinch gestures zoom where supported. Drag with the left or middle mouse button to pan. The bottom toolbar has zoom and four-direction move buttons. Click the zoom percentage to reset the view.

The web grid is framed by a desktop monitor, and the mobile grid by a rounded phone. Zoom and pan move the entire device.

### Visual editor

Drag inside the device screen with Rectangle or Ellipse, or click with Text and edit it in the top bar. Use Select to move objects; use the swatches to change their color. Delete removes the selected object. Choose Hand or use a middle-button drag to pan. Use **File → Save project** to keep editing later.

### Content snap

Enabled by default; turn off **Snap to grid** for free placement. New objects snap to column edges and the 4 px vertical spacing scale. Moving objects preserves their size and snaps the nearer edge within the padded content area if the object fits. The light grid displays every second vertical spacing step (8 px) for readability. Zoom does not change the underlying design coordinates.

The spacing model adapts `grid-spacing-system/src/styles/tokens.css` and the centered `.page-shell` from the reference repository (commit `90fdd2623b9607d3995dbd1a2a58bc30605c91f9`): 4 px spacing unit, fluid 16–32 px gutter, and a 1280 px content width cap. The 12-column web and 4-column mobile grids are editor choices. Snapping governs editor placement; responsive preview and HTML export are separate controls.

### Responsive preview, padding, and export

**Mobile preview** shows a read-only, scrollable single-column reflow. It orders objects top-to-bottom, then left-to-right for equal positions. **Back to editing** restores the original device without changing the design. Select a text box to apply internal padding from the repository's spacing scale. **Export HTML** fits the authored canvas proportionally without reflow. **File → Export responsive HTML** uses the responsive layout rules instead. The export is a visual prototype, not production component code.

### Drawing and styling tools

- **Select:** Move an object or drag its lower-right handle to resize. Use **Inspector** to set rotation and skew numerically.
- **Section, Rectangle, Ellipse, Polygon, Curve:** Drag to draw. Inspector adjusts corner radius, regular polygon vertex count, and the preset Bézier curve's bend.
- **Knife:** Split editable vectors with the controls below. **Eraser** removes an entire object on click.
- **Inspector:** Set fills, gradient direction and second color, outline, shadow, crop inset, typography, and motion end values. A positive duration adds CSS motion to the HTML export; the edited object is the start state.

This version does not include freehand node editing, arbitrary boolean operations, or independently editable desktop/mobile overrides. Motion is export-only. Curve exports use SVG with the primary fill color.

### Document workflow

Use **Open project** at startup or Open/Save in Layers to reopen an editable JSON design. Layers supports selection, renaming, hiding, locking, reordering, undo/redo, and assigning a parent Frame. Layer settings controls semantic HTML roles and desktop/mobile frame flow, gap and padding. Export emits nested HTML and responsive Flexbox/Grid. The canvas still edits free-position rectangles; browser exports are the responsive layout preview for nested frames. Device preview in the editor does not yet share the browser layout engine.

### Icon toolbox and pointer gestures

- **Pick:** Shift-click adds/removes a layer; drag empty space for marquee, Alt-click cycles overlapping bounds. Drag selected layers to move them. Drag the lower-right grip to resize (Shift locks proportions; Alt resizes around the center). Click a selected object to switch to rotation, then drag the grip (Shift snaps rotation to 15°).
- **Shape:** Drag a rectangle corner inward to set linked radii. On an untransformed path, drag a visible anchor; existing Bézier tangents stay attached to it.
- **Rectangle / Ellipse:** Shift draws from the center; Ctrl constrains to a square/circle. Angled variants use an axis drag followed by a depth click. Polygon and Star draw radially.
- **Pen:** Click for corners or click-drag for paired Bézier handles. Click the first point to close; Enter or Escape finishes open. **Freehand:** Drag to draw; samples are simplified on release.
- **Knife:** See the Knife workflow below. **Crop:** Select a shape first, then drag a crop rectangle; this clips rather than deleting geometry. **Eraser:** Still deletes whole objects, not a swept brush region.
- **Zoom:** Click to zoom in, Alt-click to zoom out, or drag a zoom region. Hand and middle-button pan remain available.

Custom pivot, edge skew/flip handles, duplicate stamping, arc editing, tangent/node insertion controls, and a brush eraser are not implemented in this release.

### Vector foundation

Vector paths share one saved schema: `closed` and ordered `nodes`, each with local `x/y`, optional absolute local `incoming` and `outgoing` handles, and `corner`, `smooth`, or `symmetrical` type. Old projects with offset-based points are migrated on read. Simple shapes remain parametric until **To curves** is clicked. Switch to **Shape**, select an anchor, choose its node type, and drag the amber tangent handles. Alt-drag breaks tangents; Delete removes the selected node if the path has enough remaining anchors. Neighboring tangents are retained, not automatically refit. Shape-node editing assumes untransformed shapes. Knife accepts transformed curves and approximates them with editable straight segments. Closed straight vectors without an outline or crop export as CSS polygons; curved and open paths export as SVG.

### Pick tool: eight-handle transforms

Pick shows eight handles around the selection. Drag corners or edges to resize; Shift locks proportions, Alt scales around the selection center, and Ctrl allows mirroring across the opposite edge. Click a selected layer again to toggle rotation/skew mode: drag a corner to rotate, an edge to skew, or the amber center marker to move the pivot. Shift snaps rotation in 15° steps. Press Space while moving to stamp a copy. The Layers **Order** menu provides all four stacking actions. Delete removes the selected layers; use Shape mode to delete a selected vector node instead.

The transform engine is in `select_tool.py`, bridged into QML by `canvas_controller.py`. The existing scene remains the source of truth; transforms don't bake changes into vector node coordinates. Selection handles use an axis-aligned box; resizing rotated layers and repeated rotate/shear combinations are not equivalent to a full affine-matrix editor. The pivot is a temporary selection control rather than a saved layer property. Run `python -m unittest -v test_select_tool.py` to test the transform engine without Qt.

### Shape tool: contour editing

Select a layer, choose **Shape**, and work on its outline. Drag a segment to bend it; the first contour edit converts a supported parametric object to a vector. Click or Shift-click anchors, or marquee-drag on empty space to select several. Drag selected anchors as a group. Drag an amber control point to edit the tangent; Alt breaks the tangent. Double-click a segment to insert an anchor without changing its curve, or double-click an anchor to delete it. Delete also removes the selected anchors while preserving minimum path size. Curve insertion uses exact cubic subdivision after a numerical closest-point search. Node deletion reconnects neighbors while retaining and limiting their tangent directions; it does not guarantee the same outline after deletion. Use Pick or Layers to switch shapes. Direct editing remains limited to untransformed objects. Run `python -m unittest -v test_shape_tool` to test the Python geometry without Qt.

### Rectangle creation

**Rectangle:** Drag from corner to corner. Shift draws from the center; Ctrl constrains to a square. Ordinary drags snap to the artboard grid when enabled. **Angled Rectangle:** Drag a baseline, then move to set its perpendicular depth on either side and click or drag-release to commit. Escape cancels an active draft. The top-bar radius field controls rounding; choose **Vector nodes** to create an explicit four-anchor or eight-anchor Bézier outline instead of a CSS-ready rectangle. An angled rectangle currently stores its angle separately (it is not baked into the path), so the existing Shape tool's untransformed-only editing restriction still applies. Run `python -m unittest -v test_rectangle_tool` to verify geometry without Qt.

### Workspace layout

The left SVG toolbox is grouped with separators and an active highlight. Flat desktop and mobile artboards replace device bezels; their interiors stay transparent. The **Guides** menu toggles columns and baseline visibility independently of snap. The right panel has layer cards, history buttons, project actions and an Inspector/Layer settings card. The bottom arrow pad nudges a selection by 4 design px or pans when no editable layer is selected.

### Dark workspace

The CorelDRAW-inspired workspace has a compact menu, command and property bars, a document tab, left-hand tools, a Learn/Properties/Objects dock, and a vertical color palette. The page is white by default; turn off **View → Page background** to keep the artboard transparent in the editor. Guides stay independently configurable. Desktop and Mobile keep their original design proportions rather than switching to a print-paper format.

### Design sections, alignment, and scrollable pages

**Design Section** draws a named editor-only outline. Rename it in Layers → Layer settings and assign layers to it via **Parent frame or design section**. It does not render in the preview/export. The existing **Section** tool remains a page content element. With snapping enabled, moving selections aligns their left/center/right and top/middle/bottom to nearby object guides and artboard edges; pink lines show each active alignment. Alt bypasses snapping while moving. Standard rectangle drawing also uses nearby alignment guides. Drag the **Page height** handle on the bottom edge of the artboard to extend it up to 4000 px without changing its width or moving existing content. Hold the pointer near the bottom of the workspace during a drag to scroll and keep extending. Click the handle or the **Page height** toolbar button to type an exact height. Ctrl+Z undoes a drag in one step. A line marks the original device fold. Wheel or touchpad scrolls the extended design, Ctrl+scroll zooms, and saved projects/HTML exports retain the content height.

### Tool flyouts

Click the corner triangle on a grouped icon (or press and hold the icon) to show its related tools. Every tool keeps its own fixed icon; clicking a flyout option does not replace the main icon. Select / Pick is the first icon.

The right palette has a pinned **No color** tile. Left-click it to remove fill; right-click it to remove the outline. Color tiles apply fill on left-click or outline on right-click. New shapes default to white fill with a black outline; text remains black.

Shapes render with Qt Quick Shapes (Qt 6.8+) from their vector paths on the main canvas and mobile preview. New shapes use a 1 px black outline; saved stroke values stay unchanged.

### Assets and device viewport

The editor starts preloading a starter set of Google Material Symbols and Google Fonts in the background. Open **Assets** to browse large symbol tiles or search by name. Drag a tile directly onto the canvas to place an editable SVG. Select editable text to reveal **Fonts** in the top toolbar, then open it to browse families and preview all available weight and italic styles for the chosen family. Click a style to apply it to the selected editable text, including curved text and template labels. Additional previews load as you browse. First-time downloads require internet access; downloaded assets are cached. Saved projects and HTML exports embed placed SVGs; exported HTML loads Google Fonts online and falls back when offline.

The white artboard is the entire device display, not the content container. The column overlay distinguishes side padding from columns and gutters. The local clone of the frontend design-system reference is separate from the editor. Its grid and spacing tokens drive the content guides: 4 px increments, fluid 16–32 px gutters, and a centered 1280 px max-width. The editor uses 12 desktop and 4 mobile columns. Height can extend below the device fold without changing width.

### Vector rendering

The artboard, baseline guides, shape selection contours, SVG icons, palette controls, and tool/transform glyphs now render through Qt Quick geometry and vector paths. The app no longer paints the editor into viewport-sized Canvas textures or regenerates bitmap icon previews on zoom. Text remains native text and export retains CSS/SVG. This reduces an avoidable source of redraw work; it is not an FPS guarantee for large documents or all GPUs.

Rotation snaps within 6° of 45° increments in either direction. Hold Ctrl to constrain rotation to 45° steps, or Alt to bypass snapping. Shift provides 15° steps away from the automatic snap points. Right-click a selection and open **Rotation** to pick a preset or type a custom signed angle. The angle is absolute for the active object; a multi-selection rotates together about its pivot.

### Google asset sources

The app ships searchable name indexes and a small set of Google Material Symbols for offline template insertion, not a full icon library. `python sync_google_assets.py` refreshes these indexes and template symbols from official Google sources. Existing saved SVGs still work; their legacy license is included when applicable.

### Groups

With Pick, Shift-click or marquee-select two or more objects, then right-click and choose **Group**. Clicking any member picks the group; moving, resizing, rotating, reordering, duplicating or deleting acts on its editable members. Right-click a single group and choose **Ungroup** to restore independent selection. Grouping is non-destructive and saved in the project; layout parenting and exported HTML structure are unchanged.

### Templates sidebar

The **All templates** list contains eleven draggable designs under **Top Nav**, including the Minimal Trigger-Only Bar. Its full-screen menu opens in exported HTML. Drag it onto the artboard or press **+** to insert it. The navigation is made of editable items and exports as a labeled `<nav>`. Existing saved projects are unchanged.

**Sidebar** is a separate template category. Its draggable starter is an editable vertical workspace rail with grouped links and an active Overview item. The HTML export uses an `<aside>` and a labeled `<nav>`.

**Buttons** adds 27 individually draggable primitives covering shapes, treatments, sizes, and state examples. See `web-button-design-research.md` for the design and accessibility rationale.

New template insertions expose surface, label, and SVG icon as independently selectable layers. Select a text layer and open **Properties → Text outline width**; **Outline color** controls its ink. HTML export puts companion layers back inside their semantic controls. Existing saved projects retain their prior layer structures.

**CorelDRAW tool pass:** see `coreldraw-tools-comparison.md` for reference behavior, implemented workflows, shortcuts and remaining gaps. The Pick property bar switches between Box and Lasso; Layout adds Align and distribute; View adds fit commands. Crop now requires confirmation, and ellipses expose Arc and Pie modes.

**Canvas text:** Click with Text to create a snug point-text layer and type in place. Drag with Text for a fixed-width text box. Double-click an existing text layer with Pick to edit it. Ctrl+Enter commits, Enter inserts a line break, and Esc cancels. **Fit text** converts an existing standalone text box to point text without resizing template labels or their companion layers.

**CorelDRAW-style text update:** F8 activates Text. Click for artistic text, drag for a fixed paragraph frame, or click in a supported rectangle, frame or ellipse for an inset paragraph box. Click existing text to place the caret or drag from within the text to select characters. Enter inserts a line break; Ctrl+Enter or clicking outside commits; Esc cancels. Empty uncommitted text is discarded. Pick corner handles scale artistic text. Paragraph handles resize the frame without changing font size; Alt+corner scales both. Click an already-selected object or choose Rotate / Skew on the property bar to rotate text with a corner handle. Rotated text can still be resized along its local axes. Arbitrary contour flow, text on a path, and linked paragraph frames are not implemented.

### Knife workflow

Follow the [CorelDRAW Knife tutorial](https://www.coreldraw.com/en/learn/tutorials/crop-knife-eraser-tools/) and [Split objects help](https://product.corel.com/help/CorelDRAW/540111137/Main/EN/Documentation/CorelDRAW-Split-objects.html):

- **2-point:** Drag a straight cut, or click two endpoints. **Freehand:** Drag a cut and adjust the smoothing tolerance (document px). **Bézier:** Click to place anchors, drag at an anchor for tangents, then press **Enter** or click **Cut**. Use **A** to cycle modes, **Shift+Ctrl** to constrain straight segments to 15° increments, and **Esc** to cancel an unfinished cut.
- **Auto-close** creates closed, fillable pieces. Turn it off to keep open pieces of the existing outline instead of adding a new edge along the cut.
- **Gap** removes a strip; **Overlap** extends each side into the other. The span is the total width in document pixels. **Keep outline** retains editable strokes; **Outline to objects** converts the original stroke to separate filled vector paths instead of stroking the new seam.
- A cut must actually separate the object; a short line ending inside a closed shape or a tangent touch does not split it. Pick objects first to limit the cut, or clear selection to cut all eligible objects under the blade. **Ctrl+Z** undoes a completed cut in one step.

The Knife supports open and closed vector paths, including rotated primitives. Curves are approximated by editable straight segments; original cubic handles are not retained. Live text, bitmaps, asset icons, clipped objects, and shapes with attached child layers are not cut. Install the updated dependencies with `python -m pip install -r requirements.txt` before running the editor (the Knife uses Shapely).

Checks: `python -m unittest` and `QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software python smoke_knife.py`.

### Copy, paste, and duplicate

Select layers with **Pick**, then use **Ctrl+C** to copy, **Ctrl+V** to paste, or **Ctrl+D** to duplicate without replacing the clipboard. Copy and Paste use the system clipboard for editor layers, including between open editor projects. These commands are also in **Edit** and the Pick right-click menu. Copies remain editable, get fresh IDs, preserve links within the copied set, and are selected after insertion. Paste and Duplicate are each undoable with **Ctrl+Z**. While typing, the normal text copy/paste shortcuts still apply.

### Virtual Segment Delete

Use **Virtual Segment Delete** beside **Knife** in the left toolbox to trim outlines where objects overlap. Hover to highlight the segment between contacts, then click to remove it. Drag a box across multiple segments, or **Alt+drag** a freehand trace. For two overlapping outlined rectangles, drag a narrow box through both inner edges to leave only their combined outer silhouette. The remaining outlines are editable open paths; the tool does not merge fills or weld paths. **Ctrl+Z** undoes one click or drag.

Segment Delete works on native vector shape families, including rounded/rotated rectangles, frames, sections, ellipses, arcs, pies, polygons, stars, and open or closed custom paths. A self-crossing path can also supply its own contacts. A locked outline can define a contact without being edited. The tool trims native shapes and SVG icons, but does not trim live text, clipped layers, or frames that contain child layers. Segment Delete retains editable Bézier handles on the remaining arcs. The exact segments to delete are highlighted in orange-red before release; the marquee also recognizes the visible stroke even when it does not cross the stroke centerline.

**Segment Delete input verification:** The tool uses its own pointer capture and detects marquee movement in screen pixels, so a small box still counts as a drag at high zoom. Run `QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software python smoke_segment_delete.py` to check rendered pixels before/after trimming, inside/outside geometry, zoomed-in drags and undo. On Linux/X11, `python smoke_segment_native.py` uses `xdotool` to select the actual toolbar buttons, draw both rectangles and trim them with native mouse events.

**Edited paths and segment boundaries:** After a Shape edit, Pick fits the edited contour, including the actual extrema of Bézier curves. Older untransformed paths with stale containers are refit when restored without moving their nodes on the page. Virtual Segment Delete offers **Intersections** for crossing outlines and **Nodes + intersections** to trim edges on separated outlines. The intersection mode also recognizes a previously trimmed endpoint that falls fractionally off a neighboring sampled curve.

**Vector outlines and icons:** Native shapes and their strokes render as vector paths, and the icon library is SVG. Pick an icon and use **Icon to paths** (**Ctrl+Q**) to expose each contour and its editable Bézier nodes. Virtual Segment Delete can trim an icon directly; only a successful cut converts that icon to editable paths. Undo restores the original library icon. Unmodified library icons retain their template links and export behavior. Text stays editable as text. Install the updated dependencies with `python -m pip install -r requirements.txt`.

**Touching outlines:** In **Intersections + touches** mode, tangencies count as segment boundaries, including when the painted outlines touch but their centerlines do not cross. For a circle that touches two sides of a shape, hover the arc between the two contacts and click to remove it. One contact alone does not bound an arc on a closed outline; use **Nodes + intersections** for that case.

**Merge segmented outlines:** Switch to **Pick**, marquee-select the remaining open paths, then right-click inside the selection and choose **Merge paths**. It welds matching endpoints into one editable contour, keeps Bézier handles, and closes the contour if the last endpoints meet. Disconnected pieces and ambiguous branches are left unchanged. Switch to **Shape** to edit the merged nodes, or press **Ctrl+Z** to undo the merge.

**Keyboard placement:** With canvas objects selected, press an arrow key to move them **1 document pixel** or **Shift+arrow** to move them **10 pixels**. Nudging moves the selection together, bypasses grid snapping, and supports **Ctrl+Z**. The arrows still move the text caret when typing.

New drawn shapes use a **1 px black outline**. With a shape selected, right-click and open **Outline → 1–6 px** to change its width without changing its color. The submenu also applies one width to multiple selected shapes, and **Ctrl+Z** restores the previous widths.

**Manual merge:** If **Merge paths** cannot make a closed outline, it opens Shape mode and marks the remaining open endpoints in orange. Drag one endpoint onto another; the target turns green when ready. Release to weld the two ends. Drag the remaining two endpoints of the same path together to close it. Each weld is undoable on its own; **Esc** exits manual merge.

With **Pick** active and an object selected, use the two mirror icons in the top property bar to flip the selection horizontally or vertically. A group or multi-selection mirrors as a whole. Use **Ctrl+Z** to undo a flip.

**Shared controls across templates, shapes, and text:** The **Outline** context submenu also controls live text outlines (not the background of a label) and icon strokes. Right-click a template layer and choose **Select template parts** to apply Pick transforms, nudging, copy/paste, or duplicate to its editable parts together. You can still select a label, surface, or icon on its own. Knife, Segment Delete, and Merge remain geometry tools; live text is never converted by these commands.

**Curve live text:** With **Shape**, drag a text layer up or down, or drag the blue handle in the middle of its baseline. Select **Straighten** to reset the bend. Pick uses the curved lettering's visible bounds for selection, handles, and dragging. Double-click to edit the live caption in a straight inline field; the curve returns when you finish. HTML export uses SVG `textPath` for curved labels, while native form controls keep their usual browser rendering.

**Letter spacing on curved text:** Drag the middle blue curve handle **right** to increase letter spacing or **left** to decrease it. Horizontal dragging leaves the text position and bend unchanged; vertical dragging still adjusts the bend. Use **Reset spacing** on the Shape property bar to return to the original spacing without straightening the curve. Spacing is saved and exported.

### Canvas placement and HTML export

With **Select** active, the top property bar displays live **X** and **Y** coordinates in document pixels from the canvas's top-left. Type a coordinate and press Enter to place the selection without grid snapping. For a group, the fields report the leftmost/topmost member origin. Moving a selection this way is undoable, and zoom and pan do not change its coordinates.

**Export HTML** keeps the designed canvas width, extended height, item coordinates, dimensions, and layer order in the browser. The export fits proportionally to a narrower browser without rearranging the document or adding a horizontal scrollbar. The whole design still scrolls vertically. On wider screens, it centers at native size. Use **File → Export responsive HTML** when you want frame flow, responsive template layouts, and responsive template behavior instead of fixed canvas placement.

### Pages and item navigation

Use **+ Page** in the document bar to create another canvas, then use the page selector to switch between canvases. Each page keeps its own layers, page height, and editing history during the session. Saved projects include all pages and reopen on the last active page.

With **Select** active, right-click an item and choose **Actions…**. The item label appears in the Objects panel and the target picker but does not change visible text. In **Interaction**, choose **When** (trigger), then **Do this** (action). The dialog shows only relevant options, such as a page or item, URL, variable, condition, or animation. **While hovering** and **While pressing** list only reversible actions. Missing destinations are flagged rather than silently replaced.

- **Triggers:** Click/tap, double-click, drag, hover or press while held, mouse enter/leave, pointer down/up, keyboard or gamepad button, delay, video timestamp, and video end. Use `Ctrl+K` or `Gamepad:0` in the key field. Video triggers require a direct HTTP(S) video URL; the exported item displays a video player. A browser may block gamepad access or external tabs opened without a user gesture.
- **Actions:** Navigate, scroll to an anchor, change to a same-page item/frame, open/swap/close an overlay, Back, open an external HTTP(S) link, or set/increment a variable. An optional equality condition runs the selected action if it matches; otherwise it skips the action or opens the chosen alternative page. Variables live for the exported browsing session and travel between pages. Hover/press revert on exit/release and are restricted to Change to and Open overlay.
- **Transitions:** Instant, Dissolve, directional Move/Push/Slide, and Smart Animate. Smart Animate interpolates the position and size of uniquely labeled matching items across pages, or the old and new items for Change to. It does not morph vector paths. The browser’s reduced-motion preference disables transitions.

Links store stable page and item IDs rather than names, so renaming or moving an item does not break its link. For Smart Animate, give corresponding items the same label on both pages.

Export writes a single HTML file containing all pages, starting with the first page. Same-page anchor actions scroll to the current position of the target and respect reduced-motion settings. Cross-page actions switch the active page; a cross-page anchor lands at that item. Only the active page is shown in the browser.

### Layout & states

Right-click an item and open **Actions… → Layout & states**. These settings are saved with the item and applied in the exported browser view. Unconfigured items keep their existing layout and appearance.

- **Component states:** Choose Default, Disabled, Error, Success, or Loading. Enable hover, press, and focus feedback for interactive controls. To change a state during the prototype, use **Interaction → Set component state** and choose an item on the current page. Error and Success are visual states; they do not validate a form by themselves.
- **Scroll & position:** Choose Scrolls with parent, Fixed to viewport, or Sticky at top. Sticky accepts a top inset. For a bottom bar in a canvas-fit export, combine **Fixed to viewport** with the **Bottom** constraint and place it near the bottom of the initial design viewport.
- **Overflow scrolling:** Select clip, horizontal, vertical, or both. Use a frame as the scroll container and assign its content to that frame as child layers. The browser shows scrolling only where content extends past the frame.
- **Responsive sizing:** Configure width and height independently: hug contents, fill container, fixed authored pixels, or existing layout. Use Left/Right/Center/Scale and Top/Bottom/Center/Scale to anchor an opted-in item. Fixed sizing in the canvas-fit export keeps the specified box dimension in browser pixels instead of scaling it with the artboard. The responsive-flow export still follows its flex/grid structure.

### Website wireframing and developer handoff

- **Start a wireframe:** Open **Templates → Wireframe** for a grayscale website starter or separate header, hero, feature grid, contact form, and footer. The document bar lets you assign a viewport to each canvas: **Desktop 1440**, **Tablet 768**, **Phone 375**, or **Phone 390**. Keep separate canvases when the mobile composition differs from desktop. The responsive preview is a layout aid; use the exported HTML to verify the actual breakpoints and interactions.
- **Specify each item:** In **Actions → Handoff**, choose a profile and add developer notes. Navigation supports scroll thresholds, active links, breadcrumb truncation, and pagination boundaries. For a drawer or dialog, configure the overlay frame’s **Modal** profile and connect it with **Open overlay**; choose a slide, scale, or dissolve in Interaction. Use the **Toast** profile on a target item and **Show toast / banner** on its trigger.
- **Forms:** Assign **Form container** to a frame, **Form input** to its field layers, and **Submit control** to its button. Set placeholder and initial value, read-only/disabled/error/success states, inline errors, blur/submit validation, optional formatting or character count, and a simulated success, confirmation redirect, or network failure. Phone formatting is a 10-digit prototype mask; currency formatting accepts up to two decimal places. The HTML does not send data or connect to a backend.
- **Content and layout:** Set wrapping or ellipsis, an empty-state message and reset, a skeleton/spinner, or media aspect ratio and load fallback. Use the **Breakpoint grid** profile on a frame and make cards its child layers. Desktop rules apply at 1024 px and up, tablet rules at 600–1023 px, and phone rules below 600 px. Accordion and Tabs profiles use a frame’s immediate child layers for sections and panels.
- **Accessibility:** Set a logical keyboard order or leave it at normal document order. Mark the main content target for a first-focus **Skip to main content** link. Modals trap keyboard focus while open and restore it on close. Confirm accessibility with your actual content and browser/device combinations.
- **Deliver the spec:** **File → Export developer handoff** writes a separate printable HTML report listing pages, item IDs, rules, interactions, states, and notes. **Export HTML** still writes the interactive prototype itself.


### Actions implementation

The Actions redesign from `floating-panel-actions-source` (commit `c156102`) is integrated into the full editor. `action_schema.json` defines the trigger, action and field options used by `ActionEditor.qml` and the exporter. `FieldList.qml` draws both Interaction and Handoff form rows. Existing projects retain their event format and target IDs. See `ACTIONS-REDESIGN.md` for architecture; the full editor already includes the integration described there.
