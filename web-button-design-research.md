# Web button design: shapes, sizes, and when to use them

**Editor companion.** The **Buttons** template category contains 27 individually draggable presets. This guide also covers patterns that are not standalone tiles. There is no universal list of every possible web button: geometry, size, emphasis, behavior, and state are independent choices.

## 1. Start with the action

| Job | Preferred web primitive | Design implication |
|---|---|---|
| Perform an action | Native `<button type="button">` | Visible action verb; do not style a clickable `div`. |
| Submit or reset a form | `<button type="submit">` or `type="reset"` | State the consequence clearly; reset should rarely be prominent. |
| Navigate to a URL | `<a href>` | May look like a CTA, but keeps link semantics and browser behavior. |
| Toggle a setting or mode | Button with `aria-pressed`, or an appropriate switch/checkbox | A pressed button keeps its label stable, e.g. **Favorite**. |
| Reveal another control | Disclosure, dialog trigger, or menu button | Match the semantics and keyboard behavior to what opens. A chevron alone is not sufficient. |
| Choose one option from a set | Radio group, tabs, or segmented control with semantics matching the job | Selected option, active tab, and pressed tool are distinct states. |

Sources: [WAI Button Pattern](https://www.w3.org/WAI/ARIA/apg/patterns/button/), [WAI Menu Button Pattern](https://www.w3.org/WAI/ARIA/apg/patterns/menu-button/).

## 2. Shape families

| Geometry | How to size it | Good fits and tradeoffs |
|---|---|---|
| **Sharp rectangle** | `border-radius: 0` | Editorial and enterprise UIs; easy to align with fields and grids. Squared geometry is not the same as an equal-width-and-height button. |
| **Subtly rounded rectangle** | 4–8 px radius in this kit | Compact toolbars and default text buttons. Gives a clear boundary without visually separating related controls. |
| **Soft rounded rectangle** | 12–16 px radius in this kit | Marketing, touch-first controls, and branded interfaces. Check how the curve looks at your smallest size. |
| **Pill / capsule** | Radius at least half the shorter side | Text actions and CTAs. Provide adequate horizontal padding; avoid confusing a clickable pill with a passive badge. |
| **Circle** | Equal width and height; 50% radius | Recognizable icon-only actions such as search or add. Provide an accessible name; a tooltip can add discoverability but cannot be the only label. |
| **Square icon / rounded-square icon** | Equal width and height; zero or token radius | Toolbars, dense data grids, and side rails. The icon is usually smaller than the clickable area. |
| **Extended icon button** | Wider than tall with icon and visible label | New, add, search, or other actions that are too ambiguous as icons alone. Treat a repeated decorative icon as hidden from assistive tech. |
| **Floating action button** | Often a square footprint with soft radius; extended variant adds a label | A prominent action for the current view. Floating is a placement strategy, not a geometry. The tile is a standalone visual, not a fixed-position overlay. |
| **Full-width / block** | Fill the containing layout; choose vertical size independently | Good in dialogs, narrow forms, and mobile call-to-action areas. The same geometry can be content-width elsewhere. |
| **Connected / segmented / split** | Shared outer radii, mostly square inner edges | Group closely related actions. A split button has a primary action and separate menu trigger; give both their own focusable targets. A segmented choice is not automatically a button group semantically. |
| **Asymmetric, cut-corner, squircle, or branded silhouette** | Use asymmetric radius, progressive-enhancement CSS, or a decorative inner SVG | Deliberately custom. Keep a predictable focus outline and generous hit area; avoid clipping the focus ring or shrinking the interactive target to an irregular mask. |
| **No visible container** | Transparent background but real hit padding | Ghost, text, and icon actions can have any underlying geometry. Avoid treating the glyph or bare text bounds as the target. |

Material separates round and square shapes from elevated, filled, tonal, outlined, and text treatments. Bootstrap exposes independent padding, size, radius, and variant settings. Neither defines a universal web shape taxonomy. [Material 3 button specs](https://m3.material.io/components/buttons/specs) · [Bootstrap 5.3 buttons](https://getbootstrap.com/docs/5.3/components/buttons/)

## 3. Size by context, not by the name of a token

| Visual height | Example use | Practical guidance |
|---|---|---|
| **24 px** | Exceptional dense desktop overflow/icon control | Accessibility floor only when a real 24 × 24 CSS px square fits the target; confirm spacing and shape. Not the default. |
| **32–36 px** | Table rows, editor controls, compact secondary actions | Keep labels short and spacing clear. Avoid this density for high-frequency touch actions. |
| **40 px** | Field-aligned controls and compact normal UI | Useful where a button must align with an input. Enlarge targets for touch if layout permits. |
| **44–48 px** | General-purpose actions and icon controls | Default to 44 px or 48 px for comfortable targets. For circles and irregular outlines, verify the *actual* target geometry, not just the apparent bounding dimensions. |
| **56–64 px** | Prominent primary actions, hero CTAs, FABs | Use sparingly; the larger footprint signals priority. Scale type and padding, not just height. |
| **96–136 px** | Expressive marketing or a single high-emphasis action | Specialist sizes, not standard form controls. Use only when the layout and visual hierarchy justify them. |

**Cross-system comparison.** Carbon's published productive/expressive examples include 32, 40, 48 and 64 px; its menu button scale includes 24, 32, 40, and 48 px. Bootstrap uses small/default/large padding and typography rather than a fixed universal height. Material 3 Expressive publishes extra tiers, including round/square shapes and pressed-shape changes; its platform guidance uses dp, not CSS px. The editor's large presets are web examples, not a claim that Material dp converts directly to CSS pixels. [Carbon button style](https://v10.carbondesignsystem.com/components/button/style/) · [Carbon menu buttons](https://www.carbondesignsystem.com/building-blocks/core/components/menu-buttons/guidelines) · [Bootstrap](https://getbootstrap.com/docs/5.3/components/buttons/) · [Material 3](https://m3.material.io/components/buttons/specs)

**Target size vs. visible size.** WCAG 2.2 SC 2.5.8 (AA) uses 24 × 24 CSS px, subject to exceptions such as sufficient spacing. SC 2.5.5 (AAA) uses 44 × 44 CSS px, with its own exceptions. Aim for the larger size for important actions. A button styled as a 44 px circle does not automatically contain a 44 × 44 square; pad the hit area independently when the target must meet that threshold. Adjacent targets must not overlap. The exported presets grow controls smaller than 44 px on coarse-pointer devices where space allows; that rule does not itself certify accessibility. [W3C: Minimum](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html) · [W3C: Enhanced](https://www.w3.org/WAI/WCAG22/Understanding/target-size-enhanced.html)

**Width.** Use content + padding for most labeled buttons, equal width/height for icon buttons, and full width only when layout warrants it. Use balanced widths for grouped actions where helpful. Allow labels to grow or wrap at zoom and with translations; don't keep a fixed button height if it clips larger text. In this kit, exported heights are minimums, not maximums.

## 4. Emphasis and states are not shapes

- **Filled:** default for the principal action in a region. **Tonal or outlined:** lower-emphasis companion. **Ghost or text:** low-emphasis actions; keep a distinct focus cue. **Elevated:** useful against busy surfaces, not a substitute for contrast. **Destructive:** name the actual consequence, not just a red color.
- **Rest, hover, focus, pressed, selected, disabled, loading** are different. Hover must never be the only way to discover an action. Focus must be visible and not clipped or covered. Do not rely on color alone for state. Distinguish momentary press from persistent toggle selection.
- **Loading:** Keep the label or a clear status such as “Saving…”, avoid width jumps, prevent duplicate activation, and use reduced-motion-friendly feedback. A spinner is supplementary. **Disabled:** Explain how to make the action available if it isn't obvious; native disabled buttons are normally skipped by keyboard focus.
- **Icon-only:** Name the action, not its artwork, e.g. “Add item” rather than “Plus.” For a split or overflow menu, test open/close with keyboard, focus movement and restoration, labels, and independent hit sizes on both halves.
- **Test in context:** Check contrast, keyboard focus, text zoom, long translations, touch spacing, and the button's meaning without color. The U.S. Web Design System provides a practical example of a component accessibility test checklist, and notes that isolated tests still need validation in the real page. [USWDS button accessibility tests](https://designsystem.digital.gov/components/button/accessibility-tests/)

## 5. How this maps to the editor

The editor starts from the reference workspace's `core-ui-primitives` tokens: brand blue, slate surfaces, 8 px control radius, 12 px surface radius, and a 44 px comfortable target. The button tiles are independent, so you can place them beside fields, in a toolbar, or in any of the existing Top Nav or Sidebar patterns without inserting a full demo page. The exported Favorite toggle works locally; the disabled/loading tiles are state examples. Other actions remain placeholders until you wire them into a site. Split, segmented, and bespoke silhouettes are research patterns, not separate tiles in this build.
