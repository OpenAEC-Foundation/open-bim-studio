# Extensions

An extension adds buttons to the ribbon. Pressing one starts the extension's own program, which
drives the editor through the [automation API](Automation-API.md): it reads the model, changes
it, and reports on the status line. The design and the alternatives that were weighed are in
[`docs/research/hosts-and-engines/extension-model.md`](https://github.com/OpenAEC-Foundation/open-bim-studio/blob/main/docs/research/hosts-and-engines/extension-model.md)
and ADR-0018 (proposed).

## For users

**Where extensions live.** Each extension is a folder in your extensions folder:

| System | Folder |
|---|---|
| Linux | `~/.config/open-bim-studio/extensions/` |
| Windows | `%APPDATA%\Open BIM Studio\extensions\` |

The environment variable `OPEN_BIM_STUDIO_EXTENSIONS` names another folder (for developing an
extension). The folder is outside any model and outside the program's own files.

**Installing.** Copy the extension's folder there. There is no installer and no catalogue yet.

**The Extensions manager.** *Collaborate > Automation > Extensions* lists what is installed:
name, version, author, what the extension says of itself, and how it stands. **Enable** turns
an extension on, **Disable** off; **Reload** reads the folder again after you added, changed or
removed one. An extension whose manifest cannot be used is listed with the reason and cannot be
enabled. The last run of each extension is shown, with what it printed when it failed.

**What an enabled extension shows.** Its buttons: in a tab of its own after the application's
tabs, or in a group of one of the application's tabs, as its manifest says.

**What you are trusting.** An extension is a program. Read this before enabling one:

- Nothing is enabled until you enable it in the manager. A newly copied extension does nothing.
- Nothing starts until you press one of its buttons. No extension runs at start-up.
- **A model file cannot install, enable or start an extension.** Opening a model never runs
  anything.
- A running extension can do to the open model whatever the automation API allows: read it,
  change it, press ribbon buttons, save.
- It runs **with your rights on this computer**, like any program you start: it can read and
  write your files and use the network. The application does not sandbox it. Enable only
  extensions from people you trust, as you would with any download.
- It cannot crash the application or freeze the window: it is a separate process. One that
  fails or takes longer than its timeout is stopped, the status line says so, and the changes
  of the edit group it had open are taken back.

## For authors

An extension is a folder named by its id, holding `manifest.json` and whatever its program
needs. The example in the repository,
[`automation/examples/extensions/tag-columns/`](https://github.com/OpenAEC-Foundation/open-bim-studio/tree/main/automation/examples/extensions/tag-columns),
tags every column and counts them; copy it to start.

### The manifest

```json
{
  "id": "tag-columns",
  "name": "Tag columns",
  "version": "0.1.0",
  "author": "OpenAEC Foundation",
  "description": "Tags every column that has no tag yet.",
  "apiVersion": 1,
  "run": ["python3", "main.py"],
  "runWindows": ["python", "main.py"],
  "timeout": 60,
  "commands": [
    { "id": "tag-all", "label": "Tag columns", "tooltip": "Tag every column",
      "icon": "tag", "tab": "Extensions", "group": "Columns", "size": "large" }
  ]
}
```

| Key | Meaning |
|---|---|
| `id` | The extension's id and its folder's name: 1 to 64 of `a-z 0-9 . _ -`. Required. |
| `name`, `version` | Shown in the manager. One line each. Required. |
| `author`, `description` | Shown in the manager. Optional. |
| `apiVersion` | The automation API version the extension was written for. It must equal the application's (1, what `ping` answers as `open-bim-studio-api 1`); otherwise the extension is listed with that reason and cannot be enabled. Required. |
| `run` | The program and its arguments, 1 to 32 texts. It is started in the extension's folder; a program name without a slash is looked up on the PATH. Required. |
| `runWindows` | The same for Windows, when it differs. Optional. |
| `timeout` | Seconds one command may take, 1 to 600; 30 when left out. |
| `commands` | 1 to 32 commands, each a ribbon button. |
| command `id` | Passed to the program. Same characters as the extension's id. |
| command `label` | The button's text, at most 40 bytes. |
| command `tab` | The ribbon tab. The name of one of the application's tabs (`Home`, `View`, `Collaborate`, ...) puts the button there; any other name is a tab of the extension's own. `Extensions` when left out. At most four tabs of their own show across all extensions. |
| command `group` | The group in that tab; an existing group's title adds the button to it. The extension's name when left out. |
| command `size` | `large` (the default) or `small`. |
| command `icon` | One of the application's icons by name: `tag`, `column`, `beam`, `wall`, `floor`, `roof`, `door`, `window`, `grid`, `section`, `table`, `schedule`, `sheet`, `dimension`, `text`, `measure`, `import`, `export`, `settings`, `search`, `quantity`, `material`, `clash`, `space`, `level`, `link`, `help`. Another name, or none, gives the component icon. An extension cannot bring its own picture yet. |
| command `tooltip` | Read and checked, not shown yet. |

The names follow the sister applications of the OpenAEC Blueprint (`manifest.json`; `id`,
`name`, `version`, `author`, `description`; ribbon contributions by `tab`, `group`, `label`,
`size`, `icon`, `tooltip`).

### How a command runs

When the button is pressed the application starts `run` with the command's id as an extra last
argument, in the extension's folder, with these in its environment:

| Variable | Value |
|---|---|
| `OPEN_BIM_STUDIO_API_FOLDER` | The folder to send requests to (the [folder protocol](Automation-API.md#the-folder-protocol)). It is the extension run's own; the API need not be switched on in the ribbon. |
| `OPEN_BIM_STUDIO_API_VERSION` | `1` |
| `OPEN_BIM_STUDIO_EXTENSION_ID` | The extension's id |
| `OPEN_BIM_STUDIO_EXTENSION_COMMAND` | The command's id |

The program has no input; what it prints goes to `.run/<id>.log` in the extensions folder. One
command runs at a time. The window serves one request per frame while it runs.

- Exit with 0 when done. Put your result on the status line with the `message` verb; without
  one the status line says the command finished.
- Any other exit code is a failure: the status line and the manager show the code and the last
  line you printed.
- A command still running after `timeout` seconds is stopped.

### One undo step

Wrap your changes in an edit group: `begin NAME`, your requests, `commit`. The user then undoes
the whole command with one Undo. `rollback` takes the group's changes back. If your program
fails or is stopped with a group open, the application rolls it back; if it exits with 0 and
forgot to commit, the group is kept. `undo` and `redo` are refused inside a group, and one
group is open at a time.

### With Python

`obs_extension.py` in the example is a client in one file, standard library only:

```python
from obs_extension import App

app = App()                                   # reads OPEN_BIM_STUDIO_API_FOLDER
columns = [m for m in app.elements()["linears"] if m["role"] == 0]
with app.group("Tag columns"):                # one undo step; rolled back on an error
    for column in columns:
        app.tag(column["id"], column["start"][0] + 0.45, column["start"][1] + 0.45)
app.message(f"Tagged {len(columns)} columns")
```

`app.request(verb, *arguments)` sends any verb of the [automation API](Automation-API.md) and
returns the answer; a refused request raises `ApiError`. Any language that can write a file can
do the same: the test's stand-in extension is a shell script
(`automation/tests/fixtures/fake_extension.sh`).

### Developing

Start the editor with `--api FOLDER`, set `OPEN_BIM_STUDIO_API_FOLDER` to that folder and run
your script from a terminal: the same requests, without installing anything. To try it from the
ribbon, set `OPEN_BIM_STUDIO_EXTENSIONS` to a folder holding your extension, start the editor,
enable it in the manager and press its button; after a change to the manifest press Reload.

## What is not there yet

- Content extensions (types, components, title blocks, drawing rules, catalogues as data).
- Panels or dialogs of an extension's own, its own icons, shown tooltips.
- A catalogue, installing from an archive, updates, signing.
- A sandbox for the extension's process, and permissions in the manifest.
- Batch verbs: one request is served per frame, so thousands of single changes are slow.
- Windows: the process handling is written for it and has not been run there.
