# Wireframes

Schematic wireframes of the **current** Task Manager UI (`static/index.html`). They are drawn from the page's markup, CSS classes and script, not from a design tool. Layout proportions are approximate, and Bootstrap styling (colours, spacing, rounded corners) is only indicated in words.

**Conventions:** `[ ... ]` is a text input, `[ Button ]` is a button, `[x]` / `[ ]` is a checked / unchecked checkbox, and `(id)` names the HTML element id where relevant.

The UI is one page at `/`. There are no other screens, no modal dialogs, and no navigation beyond the page title bar.

## 1. Page structure

```
+--------------------------------------------------------------+
|  [list icon] Task Manager                    (navbar, purple  |
|                                               gradient)       |
+--------------------------------------------------------------+
|                                                              |
|        +------------------------------------------+          |
|        |  CARD (centered, about 7/12 page width)  |          |
|        |                                          |          |
|        |  1. Error alert           (task-error)   |          |
|        |  2. Edit Task form        (hidden)       |          |
|        |  3. New task form                        |          |
|        |  4. Task list             (tasks-list)   |          |
|        |                                          |          |
|        +------------------------------------------+          |
+--------------------------------------------------------------+
```

Order inside the card, top to bottom: error alert, edit form (only when editing), add-task form, task list. The edit form therefore appears *above* the add-task form.

## 2. Initial state (no tasks)

```
+--------------------------------------------------------------+
|  [list icon] Task Manager                                    |
+--------------------------------------------------------------+
|        +------------------------------------------+          |
|        | [ Add a new task...                    ] |          |
|        |   (task-title, required, max 100 chars)  |          |
|        |                                          |          |
|        | Deadline (Optional)                      |          |
|        | [ dd/mm/yyyy [cal] ][ + Add Task ]       |          |
|        |   (task-deadline)    (submit button)     |          |
|        |                                          |          |
|        |  (task list is empty - nothing shown)    |          |
|        +------------------------------------------+          |
+--------------------------------------------------------------+
```

There is no "empty state" message. The date field's display format depends on the browser's locale.

## 3. Task list with different task states

```
+------------------------------------------------------------------+
| [ ] Buy milk                                [Edit] [Delete]      |
|     (open task, no deadline)                                     |
+------------------------------------------------------------------+
| [ ] Pay bills                               [Edit] [Delete]      |
|     Deadline: 2026-12-31                                         |
|     (open, deadline today or in the future: grey text)           |
+------------------------------------------------------------------+
| [ ] Submit report                           [Edit] [Delete]      |
|     Deadline: 2026-12-14 - OVERDUE                               |
|     (open, deadline before today: red bold text)                 |
+------------------------------------------------------------------+
| [x] ~~Send invoice~~                        [Edit] [Delete]      |
|     Deadline: 2026-12-01                                         |
|     (completed: title struck through and grey; never OVERDUE)    |
+------------------------------------------------------------------+
```

Each row is one `task-item`: checkbox and title on the left (with the optional deadline line underneath), and the Edit (pencil icon) and Delete (trash icon) buttons on the right. Clicking the title text also toggles the checkbox because the title is the checkbox's label. Rows lift slightly on mouse hover.

Interactions on a row:

| Action | Result |
|---|---|
| Click the checkbox | Sends `completed` to the server and redraws the list. |
| Click **Edit** | Opens the edit form (section 4) filled with this task's title and deadline. |
| Click **Delete** | Deletes immediately (no confirmation) and redraws the list. |

## 4. Edit form open

The form appears inline at the top of the card, above the add-task form. It is not a modal.

```
+------------------------------------------+
|  +------------------------------------+  |
|  | Edit Task                          |  |
|  | [ Pay bills                      ] |  |  (edit-task-title, max 100)
|  | Deadline (Optional)                |  |
|  | [ 31/12/2026 [cal] ]               |  |  (edit-task-deadline)
|  |                                    |  |
|  | [ Save Changes ]  [ Cancel ]       |  |
|  +------------------------------------+  |
|                                          |
|  [ Add a new task...                   ] |
|  Deadline (Optional)                     |
|  [ dd/mm/yyyy [cal] ][ + Add Task ]      |
|                                          |
|  (task list ...)                         |
+------------------------------------------+
```

- The deadline field is pre-filled with the task's deadline, or left empty if there is none.
- To **clear** a deadline, the user empties the date field and clicks Save Changes.
- **Cancel** closes the form and sends nothing.
- The page does not scroll to the form, so in a long list the form may be out of view after clicking Edit.

## 5. Error states

### 5.1 Add-task error (from the server)

Shown in a red alert at the top of the card, above the forms:

```
+------------------------------------------+
| +--------------------------------------+ |
| | Title is required.                   | |   (task-error, red)
| +--------------------------------------+ |
| [   (whitespace only)                  ] |
| ...                                      |
+------------------------------------------+
```

Possible messages come from the API: for example `Title is required.`, `Title must not exceed 100 characters.`, or the deadline messages. If the server cannot be reached, the text is `Unable to connect to the server.`

### 5.2 Edit-form error

The message appears inside the edit form, above the buttons, and the form stays open:

```
|  +------------------------------------+  |
|  | Edit Task                          |  |
|  | [                                ] |  |
|  | Deadline (Optional)                |  |
|  | [ 31/12/2026 [cal] ]               |  |
|  | +--------------------------------+ |  |
|  | | Title is required.             | |  |  (edit-task-error, red)
|  | +--------------------------------+ |  |
|  | [ Save Changes ]  [ Cancel ]       |  |
|  +------------------------------------+  |
```

### 5.3 Browser validation on an empty add-task title

If the title field is empty and the user clicks **Add Task**, the browser shows its own "Please fill out this field" bubble and no request is sent. This does not happen in the edit form (its buttons are not form submit buttons), so an empty edit title is sent to the server and the red message above is shown.

## 6. Notes on what the UI does not have

- No filter, search or sort controls.
- No pagination or "empty list" message.
- No confirmation before delete.
- No separate page for a single task, and no login.
- No inline editing in the list rows; editing always uses the edit form above.

## 7. Differences between documentation and implementation

- The README (Web UI Usage, step 2) says to click "+" to add a task. The button shows a plus icon followed by the text **Add Task**.

The wireframes follow the implementation.
