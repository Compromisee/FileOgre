Here's a full `README.md` for the project:

---

```markdown
# 📁 Organize GUI

A simple, cross-platform desktop app for **rule-based file organization** — inspired by
[tfeldmann/organize](https://github.com/tfeldmann/organize), but with a point-and-click
GUI instead of a CLI/YAML workflow.

Define rules like:
> *"Move all `.pdf` files in `~/Downloads` to `~/Documents/PDFs`"*
> *"Delete any file in `~/Temp` whose name contains `_old`"*
> *"Rename every `.jpeg` in `~/Photos` to `{stem}_backup{suffix}`"*

...and run them instantly — or simulate them first to see exactly what would happen
before touching a single file.

---

## 📸 Interface Overview

```
┌─────────────────────────────────────────────────────────────────┐
│ ⚙ Organize GUI                                                  │
├──────────────────┬──────────────────────────────────────────────┤
│                  │  ┌─ Rule Editor ──────────────────────────┐  │
│  Rules           │  │  Rule Name     [                     ] │  │
│  ┌────────────┐  │  │  Watch Folder  [                  ] […]│  │
│  │ Move PDFs  │  │  │  □ Include subfolders                  │  │
│  │ Del Temp   │  │  │  ── Filters ──────────────────────     │  │
│  │ Rename Jpg │  │  │  Extensions    [pdf, jpg           ]   │  │
│  └────────────┘  │  │  Name contains [                   ]   │  │
│                  │  │  Min size (MB) [                   ]   │  │
│  [+New][Edit][✕] │  │  ── Action ───────────────────────     │  │
│                  │  │  Action        [move         ▾]        │  │
│                  │  │  Destination   [                  ] […]│  │
│                  │  │              [ 💾 Save Rule ]          │  │
│                  │  └────────────────────────────────────────┘  │
│                  │  [☑ Simulate]  [▶ Run Selected]  [▶ Run All] │
│                  │  ┌─ Output Log ───────────────────────────┐  │
│                  │  │  > Rule: 'Move PDFs'  (~/Downloads)    │  │
│                  │  │  [SIM] MOVE report.pdf → ~/Docs/PDFs   │  │
│                  │  │  → 3 file(s) matched.                  │  │
│                  │  │  ✅ Done. 3 total file(s) processed.   │  │
│                  │  └────────────────────────────────────────┘  │
└──────────────────┴──────────────────────────────────────────────┘
```

---

## ✨ Features

- 📋 **Rule-based** — define multiple rules, each with their own folder, filters, and action
- 🔍 **Filters** — match files by extension, name keyword, or minimum file size
- ⚡ **Actions** — `move`, `copy`, `delete`, or `rename`
- 🔁 **Recursive** — optionally scan subfolders
- 🧪 **Simulate mode** — dry-run that logs what *would* happen without touching any files
- 💾 **Persistent rules** — rules are saved automatically to `~/.organize_gui_rules.json`
- 🧵 **Non-blocking UI** — file operations run in a background thread
- 🖥️ **Cross-platform** — works on Windows, macOS, and Linux (pure `tkinter`)
- 📦 **Minimal dependencies** — only Python's standard library required

---


## 🛠 How to Use

### Step 1 — Create a Rule

Click **＋ New** to start a new rule, then fill in the editor:

| Field | Description |
|---|---|
| **Rule Name** | A label for this rule (e.g. `"Move PDFs"`) |
| **Watch Folder** | The folder to scan (click `…` to browse) |
| **Include subfolders** | If checked, scans recursively |
| **Extensions** | Comma-separated list (e.g. `pdf, jpg, png`) |
| **Name contains** | Only match files whose name includes this string |
| **Min size (MB)** | Only match files larger than this size |
| **Action** | What to do: `move`, `copy`, `delete`, or `rename` |
| **Destination / Pattern** | Target folder, or rename pattern (see below) |

Click **💾 Save Rule** when done.

---

### Step 2 — Simulate First

Make sure **☑ Simulate (dry run)** is checked (it is by default).

Click **▶ Run All Rules** or **▶ Run Selected Rule**.

The log panel will show exactly which files would be affected and how — without
modifying anything on disk. Every line is prefixed with `[SIM]`.

---

### Step 3 — Run For Real

Once you're happy with the simulation output, **uncheck** Simulate and run again.

---

## 🎨 Rename Patterns

When using the `rename` action, the **Destination** field is treated as a pattern.
The following placeholders are available:

| Placeholder | Meaning | Example input | Example output |
|---|---|---|---|
| `{stem}` | Filename without extension | `report` | — |
| `{suffix}` | File extension (with dot) | `.pdf` | — |
| `{name}` | Full filename | `report.pdf` | — |

**Example patterns:**

| Pattern | Input file | Output file |
|---|---|---|
| `{stem}_backup{suffix}` | `report.pdf` | `report_backup.pdf` |
| `{stem}_2024{suffix}` | `photo.jpg` | `photo_2024.jpg` |
| `archived_{name}` | `notes.txt` | `archived_notes.txt` |

---

## 📖 Example Rules

### 📄 Move all PDFs from Downloads

| Field | Value |
|---|---|
| Watch Folder | `~/Downloads` |
| Extensions | `pdf` |
| Action | `move` |
| Destination | `~/Documents/PDFs` |

---

### 🖼 Move large images to an archive

| Field | Value |
|---|---|
| Watch Folder | `~/Photos` |
| Extensions | `jpg, jpeg, png` |
| Min size (MB) | `5` |
| Action | `move` |
| Destination | `~/Photos/Archive` |

---

### 🗑 Delete temp files containing "_old"

| Field | Value |
|---|---|
| Watch Folder | `~/Temp` |
| Name contains | `_old` |
| Action | `delete` |

---

### ✏️ Rename all draft Word docs

| Field | Value |
|---|---|
| Watch Folder | `~/Documents/Drafts` |
| Extensions | `docx` |
| Name contains | `draft` |
| Action | `rename` |
| Pattern | `{stem}_FINAL{suffix}` |

---

## 📂 Project Structure

```
organize-gui/
│
├── organize_gui.py       # Main application (single file)
├── README.md             # This file
│
└── ~/.organize_gui_rules.json   # Auto-generated rules file (in your home dir)
```

---

## 🧩 How It Works

```
┌──────────┐     reads      ┌──────────────┐    filters     ┌──────────┐
│  Rules   │ ────────────▶  │  Files in    │ ─────────────▶ │ Matched  │
│  (JSON)  │                │  Watch Folder│                │  Files   │
└──────────┘                └──────────────┘                └────┬─────┘
                                                                 │
                                                    ┌────────────▼────────────┐
                                                    │  Action                 │
                                                    │  move / copy /          │
                                                    │  delete / rename        │
                                                    └─────────────────────────┘
```

Each rule is evaluated independently. Filters are combined with **AND** logic —
a file must pass **all** active filters to be matched.

---

## ⚙️ Rules File Format

Rules are stored in `~/.organize_gui_rules.json`. You can also edit this file
manually if you prefer:

```json
[
  {
    "name": "Move PDFs",
    "folder": "/home/user/Downloads",
    "recursive": false,
    "extension": "pdf",
    "name_contains": "",
    "min_size": "",
    "action": "move",
    "dest": "/home/user/Documents/PDFs"
  },
  {
    "name": "Delete old temp files",
    "folder": "/home/user/Temp",
    "recursive": true,
    "extension": "",
    "name_contains": "_old",
    "min_size": "",
    "action": "delete",
    "dest": ""
  }
]
```

---

## 🔒 Safety Notes

- ✅ **Always simulate first.** The dry-run mode is enabled by default for a reason.
- ⚠️ **Delete is permanent.** Files removed with the `delete` action are not sent to
  the Recycle Bin / Trash — they are deleted immediately.
- ⚠️ **Rename modifies in-place.** Files are renamed inside their current folder.
- 💡 **Destination folders are created automatically** if they don't exist when
  using `move` or `copy`.

---

## 🗺 Roadmap

- [ ] Drag-and-drop rule reordering
- [ ] Name regex filter
- [ ] Date-based filters (created / modified before or after)
- [ ] Filename templating with `{date}`, `{counter}`
- [ ] Schedule rules to run automatically (cron / Task Scheduler integration)
- [ ] Import/export rules as JSON
- [ ] Light/dark theme toggle
- [ ] System tray mode (run silently in background)

---

## 🤝 Credits

Inspired by [tfeldmann/organize](https://github.com/tfeldmann/organize) —
an excellent CLI file organizer. This project reimagines it with a graphical
interface for users who prefer point-and-click workflows.

---

## 📄 License

MIT License — free to use, modify, and distribute.
See [`LICENSE`](LICENSE) for details.
```

---

### 📝 Notes on the README

| Section | Purpose |
|---|---|
| **ASCII mockup** | Gives viewers an instant feel for the UI without needing a screenshot |
| **Quick Start** | Gets someone running in 3 commands |
| **Example Rules** | Most README readers just want copy-paste examples |
| **Rename Patterns** | The `{stem}`/`{suffix}` system needs its own explanation |
| **Safety Notes** | Critical — especially that delete is permanent |
| **Rules File Format** | Power users will want to edit JSON directly |
| **Roadmap** | Shows the project is alive and sets expectations |
