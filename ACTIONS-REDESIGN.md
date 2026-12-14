# Actions dialog: simplified design

## What made it hard

| Problem | Where it showed |
|---|---|
| The word "Element behaviour" meant two things | It was the label of the *action* dropdown **and** the name of the second tab |
| The sentence ran backwards | Action was asked first, trigger second; trigger stayed greyed out until an action was picked |
| One flat 12-item action list | Navigation, overlays, data and component changes all mixed together |
| Hand-wired fields | ~25 separately named controls, copied by hand into `read`, `onAccepted` and a 9-argument `saveLabel`; adding a field meant editing four places |
| Rules written three times | Trigger/action/transition lists and limits were typed into QML, `prototype_actions.py` and the JS runtime |
| Silent invalid state | OK was disabled with no reason; hover/press only worked with 2 of the 12 actions and told you after the fact |
| A 90-line `activate()` | One `if` chain, so adding an action meant reading all of it |

## The new shape

The Interaction tab reads as a sentence, top to bottom:

```
WHEN       [ Click / tap                ▾ ]   (+ key / delay / video fields only when needed)
DO THIS    [ Go somewhere › Go to a page ▾ ]
           Page [ About ▾ ]                    (target and options for that action only)
☐ Only run if a variable has a certain value   (opens 3 fields)
Animation  [ Dissolve ▾ ]  Duration [ 300 ]    (only for actions that can animate)
⚠ <the first thing wrong, in plain words, visible on every tab>
```

* "While hovering / pressing" now lists only the two actions that can undo themselves, so that mistake cannot be made.
* Tabs are **Interaction · Layout & states · Handoff** (was Interactions · Element behaviour · Handoff).
* Handoff profiles keep their ids but are named by group (`Form › Input`, `Overlay › Toast / banner settings`, ...).

## One source of truth

```
action_schema.json ─┬─► ActionEditor.qml     draws the tab, validates, builds the saved object
                    ├─► prototype_actions.py  cleans saved data (event_data) and feeds the runtime
                    └─► exported-HTML runtime reads the "momentary" list; one handler per action
FieldList.qml  ◄──── draws rows for ActionEditor *and* HandoffPanel (same field description format)
```

Every tab now has the same contract: `read(object)` and `value()`. The dialog only opens, reads, and collects three objects.

| File | Role |
|---|---|
| `action_schema.json` | Triggers, actions, fields, limits, hints. **New** |
| `FieldList.qml` | Draws rows from field descriptions (bool, number, decimal, text, choice, page, item). **New** |
| `ActionEditor.qml` | The Interaction tab. **New** |
| `Actions.excerpts.qml` | Dialog glue: ~60 lines instead of ~110, `saveLabel(uid,name,event,behaviour,handoff)` |
| `HandoffPanel.qml` | Its row-drawing code is replaced by `FieldList`; grouped profile names |
| `prototype_actions.py` | `event_data` is schema-driven; `activate()` is a handler table |
| `test_prototype_actions.py`, `test_action_editor_logic.js` | Qt-free tests |
| `ElementBehaviour.qml`, `element_behaviour.py`, `wireframe_handoff.py`, `export_design.py` | Unchanged |

## Adding an action later (three steps)

1. `action_schema.json` → add to `actions` (`id`, `group`, `name`, optional `target`, `fields`, `transition`, `momentary`, `hint`).
2. Same file → add any new field under `fields` (type, label, base, limits).
3. `prototype_actions.py` → add one entry to `handlers` in the runtime.

`python -m unittest test_prototype_actions` fails if a step is missing (unknown field, missing handler, bad default).

## Integration

1. **`main.py`**, before the QML is loaded:
   ```python
   from pathlib import Path
   engine.rootContext().setContextProperty(
       "actionSchemaJson", Path(__file__).with_name("action_schema.json").read_text(encoding="utf-8"))
   ```
2. **`Panel.qml`**: replace `openLabelDialog`, `saveLabel` and the `labelDialog` block with `Actions.excerpts.qml`.
3. Register `ActionEditor.qml` and `FieldList.qml` wherever `ElementBehaviour.qml` is registered (qmldir / `.qrc` / import path).
4. Make sure `action_schema.json` ships next to `prototype_actions.py` (and in any packaged build's data files).

## Compatibility and behaviour notes

* **Saved projects open unchanged.** The event format is identical (same keys, page links still store the page id in both `targetPageId` and `targetId`). The editor now writes only the fields that matter for the chosen action instead of all of them.
* Exported `data-prototype` is validated exactly as before: 5,000 random inputs gave identical output from the old and new `event_data`. Two intentional edge differences: a missing `delay` now defaults to the editor default (500 ms, previously 0), and a non-numeric number falls back to the field default instead of 0.
* **Control `objectName`s changed** for the fields inside the Interaction tab (now `action-<key>`, e.g. `action-targetPageId`). `itemInteractionType`, `itemTargetType`, `actionTabs`, `itemLabelDialog`, `itemLabelName` and the Handoff `handoff-<key>` names are kept. Update any smoke tests that referenced `itemTargetPage`, `itemTargetAnchor`, `externalUrl`, etc.
* The README sections that say "Actions… → Element behaviour" should now say "Layout & states".

## What was verified

* Python validator: parity with the old one on 5,000 random inputs; 11 unit tests (`test_prototype_actions.py`).
* Exported-HTML runtime: old and new runtime run in headless Chromium through 20 scenarios (variables, conditions, overlay open/swap/close/Escape, change cycles, hover and press, key, delay, double-click, drag, state, toast, link, anchor). Behaviour is identical, with no page errors.
* Editor logic: `node test_action_editor_logic.js` lifts the real functions out of `ActionEditor.qml` and runs 10 checks (targets, filtering, validation messages, saved shape).
* **Not verified:** the QML has not been loaded in Qt. PySide6 was not available where this was built. Expect to spend a few minutes on first launch fixing any layout or syntax slip; the likeliest spots are the `onEdited:(key,value)=>...` handlers and the block-bodied `readonly property` bindings in `ActionEditor.qml`.


## Full-editor integration notes

The QML field components and Actions dialog are integrated and tested in the full desktop app. The editor wiring exists in `main.py` and `Panel.qml`; do not paste the excerpts a second time. A missing saved target now shows a validation message until explicitly replaced; changing to a different page resets its item picker. Hidden animation options are omitted when saving the interaction.
