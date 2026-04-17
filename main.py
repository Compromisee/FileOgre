"""
organize_gui.py
───────────────
A GUI-based file organizer inspired by tfeldmann/organize.
Rules: match files by extension/name keyword → move/copy/delete/rename them.

Dependencies:
    pip install pyyaml

Run:
    python organize_gui.py
"""

import os
import shutil
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk
import json
from pathlib import Path
import re

# ─────────────────────────────────────────────
# CORE ENGINE
# ─────────────────────────────────────────────

class Rule:
    def __init__(self, name, folder, recursive, filters, action, dest, simulate):
        self.name      = name
        self.folder    = folder
        self.recursive = recursive
        self.filters   = filters   # list of dicts
        self.action    = action    # "move" | "copy" | "delete" | "rename"
        self.dest      = dest      # destination folder or rename pattern
        self.simulate  = simulate

    def matches(self, path: Path) -> bool:
        for f in self.filters:
            kind  = f.get("type")
            value = f.get("value", "")

            if kind == "extension":
                exts = [e.strip().lower().lstrip(".") for e in value.split(",")]
                if path.suffix.lower().lstrip(".") not in exts:
                    return False

            elif kind == "name_contains":
                if value.lower() not in path.stem.lower():
                    return False

            elif kind == "name_regex":
                if not re.search(value, path.name):
                    return False

            elif kind == "min_size_mb":
                try:
                    if path.stat().st_size < float(value) * 1024 * 1024:
                        return False
                except OSError:
                    return False

        return True

    def apply(self, path: Path, log):
        tag = "[SIM] " if self.simulate else ""
        try:
            if self.action == "move":
                dest = Path(self.dest) / path.name
                log(f"{tag}MOVE  {path}  →  {dest}")
                if not self.simulate:
                    Path(self.dest).mkdir(parents=True, exist_ok=True)
                    shutil.move(str(path), str(dest))

            elif self.action == "copy":
                dest = Path(self.dest) / path.name
                log(f"{tag}COPY  {path}  →  {dest}")
                if not self.simulate:
                    Path(self.dest).mkdir(parents=True, exist_ok=True)
                    shutil.copy2(str(path), str(dest))

            elif self.action == "delete":
                log(f"{tag}DELETE  {path}")
                if not self.simulate:
                    path.unlink()

            elif self.action == "rename":
                # self.dest is a pattern, e.g. "{stem}_done{suffix}"
                new_name = self.dest.replace("{stem}", path.stem)\
                                    .replace("{suffix}", path.suffix)\
                                    .replace("{name}", path.name)
                dest = path.parent / new_name
                log(f"{tag}RENAME  {path.name}  →  {dest.name}")
                if not self.simulate:
                    path.rename(dest)

        except Exception as e:
            log(f"  ERROR: {e}")


def run_rules(rules, log):
    total = 0
    for rule in rules:
        folder = Path(rule.folder)
        if not folder.exists():
            log(f"[SKIP] Folder not found: {folder}")
            continue
        log(f"\n▶ Rule: {rule.name!r}  ({folder})")
        pattern = "**/*" if rule.recursive else "*"
        matched = 0
        for p in folder.glob(pattern):
            if p.is_file() and rule.matches(p):
                rule.apply(p, log)
                matched += 1
        log(f"  → {matched} file(s) matched.")
        total += matched
    log(f"\n✅ Done. {total} total file(s) processed.")


# ─────────────────────────────────────────────
# PERSISTENCE (simple JSON rules file)
# ─────────────────────────────────────────────

RULES_FILE = Path.home() / ".organize_gui_rules.json"

def load_rules_json():
    if RULES_FILE.exists():
        with open(RULES_FILE) as f:
            return json.load(f)
    return []

def save_rules_json(data):
    with open(RULES_FILE, "w") as f:
        json.dump(data, f, indent=2)


# ─────────────────────────────────────────────
# GUI
# ─────────────────────────────────────────────

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Organize GUI")
        self.geometry("960x680")
        self.resizable(True, True)
        self.configure(bg="#f0f0f0")

        self.rules_data = load_rules_json()   # list of raw dicts
        self._build_ui()
        self._refresh_rule_list()

    # ── Layout ──────────────────────────────

    def _build_ui(self):
        # Top bar
        top = tk.Frame(self, bg="#2c3e50", pady=6)
        top.pack(fill="x")
        tk.Label(top, text="⚙ Organize GUI", fg="white", bg="#2c3e50",
                 font=("Helvetica", 16, "bold")).pack(side="left", padx=12)

        # Main paned window
        pane = tk.PanedWindow(self, orient="horizontal", sashrelief="raised")
        pane.pack(fill="both", expand=True, padx=8, pady=8)

        # ── Left: rule list ──
        left = tk.Frame(pane, bg="#f0f0f0")
        pane.add(left, minsize=240)

        tk.Label(left, text="Rules", font=("Helvetica", 12, "bold"),
                 bg="#f0f0f0").pack(anchor="w", padx=6, pady=(4,0))

        list_frame = tk.Frame(left, bg="#f0f0f0")
        list_frame.pack(fill="both", expand=True, padx=6)

        self.rule_listbox = tk.Listbox(list_frame, selectmode="single",
                                       font=("Helvetica", 10),
                                       activestyle="none",
                                       relief="flat", bd=1,
                                       highlightthickness=1)
        sb = ttk.Scrollbar(list_frame, command=self.rule_listbox.yview)
        self.rule_listbox.config(yscrollcommand=sb.set)
        self.rule_listbox.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.rule_listbox.bind("<<ListboxSelect>>", self._on_rule_select)

        btn_row = tk.Frame(left, bg="#f0f0f0")
        btn_row.pack(fill="x", padx=6, pady=4)
        tk.Button(btn_row, text="＋ New",   command=self._new_rule,    width=8).pack(side="left")
        tk.Button(btn_row, text="✎ Edit",   command=self._edit_rule,   width=8).pack(side="left", padx=4)
        tk.Button(btn_row, text="✕ Delete", command=self._delete_rule, width=8).pack(side="left")

        # ── Right: editor + log ──
        right = tk.Frame(pane, bg="#f0f0f0")
        pane.add(right, minsize=580)

        # Rule editor card
        card = tk.LabelFrame(right, text=" Rule Editor ",
                             font=("Helvetica", 10, "bold"),
                             bg="#f0f0f0", padx=8, pady=8)
        card.pack(fill="x", padx=6, pady=(0,6))

        self._build_editor(card)

        # Run bar
        run_row = tk.Frame(right, bg="#f0f0f0")
        run_row.pack(fill="x", padx=6, pady=4)

        self.sim_var = tk.BooleanVar(value=True)
        tk.Checkbutton(run_row, text="Simulate (dry run)", variable=self.sim_var,
                       bg="#f0f0f0", font=("Helvetica", 10)).pack(side="left")
        tk.Button(run_row, text="▶ Run All Rules",
                  command=self._run_all,
                  bg="#27ae60", fg="white",
                  font=("Helvetica", 11, "bold"),
                  padx=10).pack(side="right")
        tk.Button(run_row, text="▶ Run Selected Rule",
                  command=self._run_selected,
                  bg="#2980b9", fg="white",
                  font=("Helvetica", 11, "bold"),
                  padx=10).pack(side="right", padx=6)

        # Log area
        log_label = tk.Label(right, text="Output Log", bg="#f0f0f0",
                             font=("Helvetica", 10, "bold"))
        log_label.pack(anchor="w", padx=6)

        self.log_box = scrolledtext.ScrolledText(right, height=12,
                                                 font=("Courier", 9),
                                                 state="disabled",
                                                 bg="#1e1e1e", fg="#d4d4d4",
                                                 insertbackground="white")
        self.log_box.pack(fill="both", expand=True, padx=6, pady=(0,6))

        btn_clear = tk.Button(right, text="Clear Log", command=self._clear_log,
                              bg="#95a5a6", fg="white")
        btn_clear.pack(anchor="e", padx=6, pady=(0,4))

    def _build_editor(self, parent):
        # Grid layout
        fields = [
            ("Rule Name",    "name"),
            ("Watch Folder", "folder"),
        ]
        self.ev = {}   # entry vars

        for row, (label, key) in enumerate(fields):
            tk.Label(parent, text=label+":", bg="#f0f0f0",
                     font=("Helvetica", 9)).grid(row=row, column=0,
                                                  sticky="e", padx=4, pady=3)
            if key == "folder":
                f = tk.Frame(parent, bg="#f0f0f0")
                f.grid(row=row, column=1, columnspan=3, sticky="ew", padx=4)
                var = tk.StringVar()
                e = tk.Entry(f, textvariable=var, width=40)
                e.pack(side="left", fill="x", expand=True)
                tk.Button(f, text="…", command=lambda: self._browse_folder(var),
                          width=2).pack(side="left", padx=2)
                self.ev[key] = var
            else:
                var = tk.StringVar()
                tk.Entry(parent, textvariable=var, width=46).grid(
                    row=row, column=1, columnspan=3, sticky="ew", padx=4, pady=3)
                self.ev[key] = var

        parent.columnconfigure(1, weight=1)

        # Recursive
        self.recursive_var = tk.BooleanVar(value=False)
        tk.Checkbutton(parent, text="Include subfolders",
                       variable=self.recursive_var,
                       bg="#f0f0f0").grid(row=2, column=0, columnspan=2,
                                          sticky="w", padx=4)

        # ── Filters ──
        sep_row = 3
        tk.Label(parent, text="── Filters ──────────", bg="#f0f0f0",
                 fg="#555", font=("Helvetica", 9, "italic"))\
            .grid(row=sep_row, column=0, columnspan=4, sticky="w", padx=4, pady=(6,0))

        filter_row = sep_row + 1
        # Filter 1 – Extension
        tk.Label(parent, text="Extensions:", bg="#f0f0f0",
                 font=("Helvetica", 9)).grid(row=filter_row, column=0,
                                              sticky="e", padx=4, pady=3)
        self.ev["extension"] = tk.StringVar()
        tk.Entry(parent, textvariable=self.ev["extension"], width=22)\
            .grid(row=filter_row, column=1, sticky="ew", padx=4)
        tk.Label(parent, text="(e.g. pdf, jpg, txt)", bg="#f0f0f0",
                 fg="#888", font=("Helvetica", 8))\
            .grid(row=filter_row, column=2, sticky="w")

        # Filter 2 – Name contains
        tk.Label(parent, text="Name contains:", bg="#f0f0f0",
                 font=("Helvetica", 9)).grid(row=filter_row+1, column=0,
                                              sticky="e", padx=4, pady=3)
        self.ev["name_contains"] = tk.StringVar()
        tk.Entry(parent, textvariable=self.ev["name_contains"], width=22)\
            .grid(row=filter_row+1, column=1, sticky="ew", padx=4)

        # Filter 3 – Min size
        tk.Label(parent, text="Min size (MB):", bg="#f0f0f0",
                 font=("Helvetica", 9)).grid(row=filter_row+2, column=0,
                                              sticky="e", padx=4, pady=3)
        self.ev["min_size"] = tk.StringVar()
        tk.Entry(parent, textvariable=self.ev["min_size"], width=10)\
            .grid(row=filter_row+2, column=1, sticky="w", padx=4)

        # ── Action ──
        tk.Label(parent, text="── Action ───────────", bg="#f0f0f0",
                 fg="#555", font=("Helvetica", 9, "italic"))\
            .grid(row=filter_row+3, column=0, columnspan=4,
                  sticky="w", padx=4, pady=(6,0))

        action_row = filter_row + 4
        tk.Label(parent, text="Action:", bg="#f0f0f0",
                 font=("Helvetica", 9)).grid(row=action_row, column=0,
                                              sticky="e", padx=4, pady=3)
        self.action_var = tk.StringVar(value="move")
        action_cb = ttk.Combobox(parent, textvariable=self.action_var,
                                 values=["move", "copy", "delete", "rename"],
                                 state="readonly", width=10)
        action_cb.grid(row=action_row, column=1, sticky="w", padx=4)
        self.action_var.trace_add("write", self._on_action_change)

        tk.Label(parent, text="Destination / Pattern:", bg="#f0f0f0",
                 font=("Helvetica", 9)).grid(row=action_row+1, column=0,
                                              sticky="e", padx=4, pady=3)
        dest_frame = tk.Frame(parent, bg="#f0f0f0")
        dest_frame.grid(row=action_row+1, column=1, columnspan=3,
                        sticky="ew", padx=4)
        self.ev["dest"] = tk.StringVar()
        self.dest_entry = tk.Entry(dest_frame, textvariable=self.ev["dest"], width=38)
        self.dest_entry.pack(side="left", fill="x", expand=True)
        self.dest_browse_btn = tk.Button(dest_frame, text="…", width=2,
                                         command=lambda: self._browse_folder(self.ev["dest"]))
        self.dest_browse_btn.pack(side="left", padx=2)
        tk.Label(parent,
                 text='rename pattern: {stem}_backup{suffix}  |  delete: leave blank',
                 bg="#f0f0f0", fg="#888", font=("Helvetica", 8))\
            .grid(row=action_row+2, column=1, columnspan=3, sticky="w", padx=4)

        # Save button
        tk.Button(parent, text="💾 Save Rule",
                  command=self._save_rule,
                  bg="#e67e22", fg="white",
                  font=("Helvetica", 10, "bold"),
                  padx=8)\
            .grid(row=action_row+3, column=0, columnspan=4,
                  pady=8)

        self._editing_index = None   # None = new rule

    # ── Helpers ─────────────────────────────

    def _browse_folder(self, var):
        d = filedialog.askdirectory()
        if d:
            var.set(d)

    def _on_action_change(self, *_):
        if self.action_var.get() == "delete":
            self.dest_entry.config(state="disabled")
            self.dest_browse_btn.config(state="disabled")
        else:
            self.dest_entry.config(state="normal")
            self.dest_browse_btn.config(state="normal")

    def _refresh_rule_list(self):
        self.rule_listbox.delete(0, "end")
        for r in self.rules_data:
            self.rule_listbox.insert("end", f"  {r.get('name', '(unnamed)')}")

    def _log(self, msg):
        self.log_box.config(state="normal")
        self.log_box.insert("end", msg + "\n")
        self.log_box.see("end")
        self.log_box.config(state="disabled")

    def _clear_log(self):
        self.log_box.config(state="normal")
        self.log_box.delete("1.0", "end")
        self.log_box.config(state="disabled")

    # ── Rule CRUD ───────────────────────────

    def _clear_editor(self):
        for k, v in self.ev.items():
            v.set("")
        self.recursive_var.set(False)
        self.action_var.set("move")
        self._editing_index = None

    def _on_rule_select(self, _event=None):
        sel = self.rule_listbox.curselection()
        if not sel:
            return
        idx = sel[0]
        self._editing_index = idx
        r = self.rules_data[idx]
        self.ev["name"].set(r.get("name", ""))
        self.ev["folder"].set(r.get("folder", ""))
        self.recursive_var.set(r.get("recursive", False))
        self.ev["extension"].set(r.get("extension", ""))
        self.ev["name_contains"].set(r.get("name_contains", ""))
        self.ev["min_size"].set(r.get("min_size", ""))
        self.action_var.set(r.get("action", "move"))
        self.ev["dest"].set(r.get("dest", ""))

    def _collect_editor(self):
        return {
            "name":          self.ev["name"].get().strip(),
            "folder":        self.ev["folder"].get().strip(),
            "recursive":     self.recursive_var.get(),
            "extension":     self.ev["extension"].get().strip(),
            "name_contains": self.ev["name_contains"].get().strip(),
            "min_size":      self.ev["min_size"].get().strip(),
            "action":        self.action_var.get(),
            "dest":          self.ev["dest"].get().strip(),
        }

    def _new_rule(self):
        self._clear_editor()
        self.rule_listbox.selection_clear(0, "end")

    def _save_rule(self):
        d = self._collect_editor()
        if not d["name"]:
            messagebox.showwarning("Missing", "Please enter a Rule Name.")
            return
        if not d["folder"]:
            messagebox.showwarning("Missing", "Please enter a Watch Folder.")
            return
        if d["action"] != "delete" and not d["dest"]:
            messagebox.showwarning("Missing",
                                   "Please enter a Destination / Rename Pattern.")
            return

        if self._editing_index is not None:
            self.rules_data[self._editing_index] = d
        else:
            self.rules_data.append(d)
            self._editing_index = len(self.rules_data) - 1

        save_rules_json(self.rules_data)
        self._refresh_rule_list()
        self.rule_listbox.selection_set(self._editing_index)
        self._log(f"✔ Rule saved: {d['name']!r}")

    def _delete_rule(self):
        sel = self.rule_listbox.curselection()
        if not sel:
            messagebox.showinfo("Select", "Please select a rule to delete.")
            return
        idx = sel[0]
        name = self.rules_data[idx].get("name", "")
        if messagebox.askyesno("Delete", f"Delete rule {name!r}?"):
            del self.rules_data[idx]
            save_rules_json(self.rules_data)
            self._refresh_rule_list()
            self._clear_editor()

    def _edit_rule(self):
        self._on_rule_select()

    # ── Execution ───────────────────────────

    def _dict_to_rule(self, d, simulate):
        filters = []
        if d.get("extension"):
            filters.append({"type": "extension", "value": d["extension"]})
        if d.get("name_contains"):
            filters.append({"type": "name_contains", "value": d["name_contains"]})
        if d.get("min_size"):
            filters.append({"type": "min_size_mb", "value": d["min_size"]})
        return Rule(
            name      = d.get("name", ""),
            folder    = d.get("folder", ""),
            recursive = d.get("recursive", False),
            filters   = filters,
            action    = d.get("action", "move"),
            dest      = d.get("dest", ""),
            simulate  = simulate,
        )

    def _run_all(self):
        if not self.rules_data:
            messagebox.showinfo("No rules", "Add at least one rule first.")
            return
        sim = self.sim_var.get()
        rules = [self._dict_to_rule(d, sim) for d in self.rules_data]
        self._log(f"\n{'='*50}\n▶▶ Running ALL rules  (simulate={sim})\n{'='*50}")
        threading.Thread(target=run_rules, args=(rules, self._log),
                         daemon=True).start()

    def _run_selected(self):
        sel = self.rule_listbox.curselection()
        if not sel:
            messagebox.showinfo("Select", "Please select a rule to run.")
            return
        sim = self.sim_var.get()
        d = self.rules_data[sel[0]]
        rule = self._dict_to_rule(d, sim)
        self._log(f"\n{'='*50}\n▶ Running rule: {d['name']!r}  (simulate={sim})\n{'='*50}")
        threading.Thread(target=run_rules, args=([rule], self._log),
                         daemon=True).start()


# ─────────────────────────────────────────────
if __name__ == "__main__":
    app = App()
    app.mainloop()
