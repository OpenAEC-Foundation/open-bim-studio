# Open BIM Studio automation

The editor has a native model API, a stdio MCP adapter, and an optional
loopback HTTP adapter. Model operations run inside the editor and do not
require mouse input or window focus. Windows UI tools additionally capture
and operate the visible application window.

```text
MCP client -- stdio --> open_bim_studio_mcp.py -- UTF-8 folder --> editor
HTTP client -- 127.0.0.1 --> open_bim_studio_http.py -----------^
                              Windows capture/input --> bound app window
```

## Start with the command line

Run these examples from the repository root with Python 3.10 or later.
On Linux and macOS, use `python3` in place of `python`.

```powershell
$cli = 'automation/mcp/bim-cli'
python $cli commands
python $cli commands --search wall
python $cli commands --json
```

The first command lists one identifier per line. Use `--json` for descriptions,
parameters, keywords and the launcher's `needsApp` flag. The older
`needs_app` flag is also returned. The catalogue lists `sheet.placeView`.
Scripts can still call `sheet.place_view` through the CLI, MCP or HTTP.

With a Studio executable that supports `--model-stdio`, create a project
and inspect it without opening a window. Set `OPEN_BIM_STUDIO_BINARY`
to the executable first. Preview 2026.51.0 predates this option.

```powershell
python $cli run --cmd document.inspect --out 'First model.ifcx'
python $cli run --in 'First model.ifcx' --cmd document.inspect --out 'Second model.ifcx'
```

Repeat `--cmd NAME` or `--cmd 'NAME={"key":"value"}'` to work on one model.
The CLI checks every command before running the first one and prints a
JSON line for each result, including file actions. Invalid input returns
exit code 2. A runtime refusal returns 1 and stops the sequence. Without
these options, `run` still takes a JSON batch on stdin.

`--in` opens an existing project. `--out` creates a new copy. Existing
destinations are protected. These flags select the corresponding folders
for this run only. Use `--read-root` and `--write-root` to choose existing
folders for a private `run`, `serve` or `mcp` session. Configured restrictions
still apply to every command. With a saved policy, the selected folders
must fall within its grants. Neither the app nor launcher policy is changed.

## Connect an assistant

Preview a connection without changing settings. Replace `cursor` with
`claude`, `codex`, `gemini` or `claude-desktop` as appropriate.

```powershell
python $cli connect cursor --dry-run
```

Run the same command without `--dry-run` to register the server for your
user account. Cursor and Claude Desktop use their user settings files.
Claude Code, Codex and Gemini CLI use their installed registration commands.
When the launcher manages Studio, it handles registration. If registration
fails, check the existing connection before retrying.

`connect` without a name detects a single supported assistant from its
environment. Otherwise it prints the available names and a manual
`mcpServers` entry. With automation disabled, registration is refused.
Start a new assistant session and look for `bim_command_search` and
`bim_command_run`. The client needs access to Studio and the registered
CLI path. Use `mcp --headless` for a private session without an API folder.

## Versioned commands for a running editor

Open an example model and enable the native API as described below. Keep its
folder private. In another terminal, pass that same folder to the CLI.
This first set of commands uses the Python 3 standard library.

```powershell
$cli = 'automation/mcp/bim-cli'
$env:OPEN_BIM_STUDIO_API_FOLDER = 'C:\path\api'
python $cli commands --search wall
'{"commands":[{"command":"document.inspect"}]}' | python $cli run --app
'{"commands":[{"command":"document.elements"}]}' | python $cli send
python $cli serve --app
```

On Linux and macOS use `python3 automation/mcp/bim-cli`. Pass
`--api-folder /path/to/api` after the subcommand or set
`OPEN_BIM_STUDIO_API_FOLDER`. Listing commands works offline.
A private session starts with an empty model in memory. It needs a Studio
executable with `--model-stdio` support from the new source. Preview
2026.51.0 predates this option. Set `OPEN_BIM_STUDIO_BINARY` to its path
or put `open-bim-studio` on PATH. The following example creates a five-metre
wall, reads the total length, then discards the model when the command ends.

```powershell
$cli = 'automation/mcp/bim-cli'
$env:OPEN_BIM_STUDIO_BINARY = 'C:\path\bin\open-bim-studio.exe'
$wall = @{ command = 'wall.create'; params = @{ x1 = 0; y1 = 0; x2 = 5; y2 = 0 } }
$query = @{ command = 'schedule.query'; params = @{ sql = 'SELECT SUM(length) AS metres FROM walls' } }
@{ commands = @($wall, $query) } | ConvertTo-Json -Depth 4 -Compress | python $cli run
```

`run` uses one private session per batch. `serve` and `mcp` each keep a
single model across calls for the lifetime of that server. A new process
starts fresh. The adapters share the same command table and editor code.
No window or display server is opened. Use `--app` and the API folder to
target a running editor. For compatibility `mcp` also attaches when an API
folder is configured. Clear `OPEN_BIM_STUDIO_API_FOLDER` for private MCP.

A command marked `needs_app` requires a window. A private session rejects
the entire batch before executing any action if a screen command is present.
A broken pipe or timeout closes the session. Restart the adapter to create
a new one. To keep the model, include `file.save` in the same private
session. It creates a new IFCX copy and refuses to replace an existing file.
Use `app.folders` to check the configured `writeFolder`. For example, if
the permitted folder is `C:\Projects`, run this after defining `$wall` above.

```powershell
$save = @{ command = 'file.save'; params = @{ path = 'C:\Projects\wall-copy.ifcx' } }
@{ commands = @($wall, $save) } | ConvertTo-Json -Depth 4 -Compress | python $cli run
```

The destination must be an absolute path under the configured write
folder. Its parent must exist and support hard links. Windows accepts
Unicode destination paths when the temporary directory has an ASCII path.
For a new export, non-ASCII characters in the file identifier are
percent-encoded. The destination keeps the name you typed. Copying an
unchanged project preserves the original bytes and file identifier.

Use `file.new` to create a blank project and get its initial state.
`file.new` and `file.open` can replace an unedited private model. A failed
replacement keeps the previous model available. After an edit, even after
undo or saving a copy, start a separate private session for another project.
This protects the current model and its undo and redo history. Save any work
you want to keep before ending a session.

Use `file.open` with an absolute path to an uncompressed `.ifcx` inside
the configured `readFolder`. The editor checks a temporary
copy so the source directory stays untouched. A failed open allows a retry.
For example, replace these paths with paths inside your granted folders.

```json
{"commands":[
  {"command":"file.open","params":{"path":"C:/Models/source.ifcx"}},
  {"command":"document.inspect"},
  {"command":"file.save","params":{"path":"C:/Copies/review.ifcx"}}
]}
```

Windows allows Unicode source names and requires an ASCII temporary
directory path for the native reader. Use the desktop for binary IFCX or
to update an existing destination.

Use `ifc.export` in a private session for an IFC exchange document. It
returns the current model as STEP text in `step` and the IFC identifier
in `schema`. The default is `IFC4`. For IFC 4.3, use `IFC4.3` or its
canonical identifier `IFC4X3_ADD2`. The command accepts no input or output
path and writes no file on the service. Decide where to keep the returned
text in your own client. Use `file.save` for an editable IFCX copy.

```json
{"commands":[
  {"command":"file.new"},
  {"command":"wall.create","params":{"x1":0,"y1":0,"x2":5,"y2":0}},
  {"command":"ifc.export","params":{"schema":"IFC4.3"}}
]}
```

To edit one element without a window, read `document.elements`, pass its
ID to `selection.set` and look up the editable codes in `selection.inspect`.
Check `tool.options` and the unit shown for the property before entering a
length. For a wall height of 2.8 metres, use `2.8` in a metre project or
`2800` in a millimetre project. Do not rely on a unit suffix to convert a value.
`document.undo` reverses the edit. `ribbon.buttons` lists the available
buttons without opening a window. Pressing a button still needs the desktop.

Run `bim-cli commands --json` for the offline launcher catalogue, including
English keywords. `bim-cli commands --search "grid spacing"` ranks matching
commands using names, keywords and descriptions. An exact ID selects one
command. Calling `bim_command_search` without arguments returns names only.
Supply `search` for descriptions and parameters. Use `max` to set a positive
limit (default 20). A truncated response includes `total`. If nothing
matches, the response lists the available groups.

Use `bim-cli mcp` to advertise `bim_command_search` and `bim_command_run`
over stdio. The existing MCP adapter still provides its original tools.
The new command list deliberately excludes program launch, raw keyboard
input, unrestricted file paths and free-form sentences.

Generate a Markdown reference from the same command list without opening
Studio. Replace the sample identifiers and names before trying a command.

```powershell
python $cli commands --markdown
python $cli commands --search grid.repeat --markdown
```

Both stdio adapters support `resources/list` and `resources/read`. Listing
resources works offline. Reading one requests the current editor state.

| Resource URI | Command | Result |
|---|---|---|
| `bim://document/elements` | `document.elements` | Model elements and their IDs as JSON |
| `bim://document/preview` | `document.preview` | SVG plan of the current storey in a private session |
| `bim://selection/properties` | `selection.inspect` | Properties of the current selection as JSON |
| `bim://app/screenshot` | `app.screenshot` | PNG of the Studio window |

Use `document.preview` with no parameters in a private session to get a
vector plan of the current storey. Studio records the plan, slab edges and
symbols using its native drawing code. The result contains `storeyId`,
`mimeType` (`image/svg+xml`) and base64 `data`. The MCP resource returns
the same SVG as a `blob`. An empty plan gives a blank SVG. The preview
does not write a file or capture a desktop. It is limited to vector plans.
It excludes window controls and 3D views and refuses embedded images.

The screenshot command takes no parameters and returns `mimeType` and
base64 `data`. An MCP resource read returns the same image as a `blob`.
Use it with a connected editor on Windows or X11. On Windows, capture
can bring Studio to the foreground. Anyone with access to the adapter can
read the visible model. Keep the connection private. The command accepts
neither output paths nor whole-screen capture.

The command server binds to 127.0.0.1 on an available port unless
`--port` selects one. Read its first stdout line as JSON. It contains the
server URL (without the `/v1` suffix) and a temporary key. Keep keys out of
logs. To use your own key, set `API_KEY_SHA256` to its 64-digit hexadecimal
SHA-256 digest. The older `OPENAEC_API_KEY` setting is also accepted. Use only
one of the two. Neither setting prints the key. Send the original key in
`Authorization: Bearer <key>`.

- `GET /v1/health` and `GET /v1/openapi.json` are public on loopback.
- `GET /v1/tools` lists commands and their input schemas.
- `POST /v1/tools/document.inspect` with `{}` returns the active model state.
  Substitute another command ID and its parameters for other operations.
- `POST /mcp` accepts one JSON-RPC message per request. It uses the two
  command tools of `bim-cli mcp` and responds with JSON. Notifications return
  202 without a body. This endpoint provides no event stream.

Use `Content-Type: application/json`. The request body limit is 1 MiB.
One editor operation can run and another can wait. A third receives 503.
All authorised clients of the same server share its current document.
Keep the service local. SuperCloud deployment is pending.

The following batch routes are also available. Earlier clients that append
`/commands` or `/run` to the announced URL can continue to do so.

- `GET /v1/commands?search=wall` lists matching commands and parameter schemas.
- `POST /v1/run` accepts the same JSON as `run` with `Content-Type: application/json`.
- Invalid batch parameters return 400 before any command runs. Missing or
  invalid credentials return 401. On a runtime refusal, 422 includes the
  error and completed results. Earlier changes remain undoable in the editor.

The command server does not serve the older HTTP routes. The separate legacy
HTTP adapter described below retains its previous behaviour.

## Read a schedule from the active model

Ask `schedule.schema` for the available tables and their current column
names. The command works even on an empty model. It returns a `tables`
object keyed by table name, with columns in their native order. No model
values are included. Omit `table` for all tables or supply one lowercase
name for faster hints. For a private session, run the following in PowerShell.

```powershell
$cli = 'automation/mcp/bim-cli'
'{"commands":[{"command":"schedule.schema"}]}' | python $cli run
'{"commands":[{"command":"schedule.schema","params":{"table":"walls"}}]}' | python $cli run
```

Use `run --app` for a connected editor. MCP accepts the same batches
through `bim_command_run`. For HTTP, send `{}` or `{"table":"walls"}`
to `POST /v1/tools/schedule.schema` with the configured bearer token.

Use `schedule.query` in the CLI, MCP or versioned API. Enter one line of
SQL, up to 1024 UTF-8 bytes. Studio reads one table from the current
model and returns the number of data rows in `rows` and UTF-8 CSV text
including the header in `csv`. The command does not write a file or add an
undo step.

| Table | Columns |
|---|---|
| `walls` | `id`, `type`, `level`, `length`, `height`, `type_id`, `level_id`, `ifc_class`, `thickness` |
| `slabs` | `id`, `type_id`, `level_id`, `thickness`, `area`, `net_area`, `ifc_class`, `type`, `level` |
| `columns`, `beams` | `id`, `type_id`, `level_id`, `length`, `ifc_class`, `type`, `level`, `width`, `depth`, `material` |
| `openings` | `id`, `type_id`, `host_id`, `offset`, `ifc_class`, `width`, `height`, `sill`, `type`, `level_id`, `level`, `frame` |
| `spaces` | `id`, `level_id`, `room_number`, `name`, `area`, `height`, `volume`, `ifc_class`, `level` |
| `types` | `id`, `name`, `ifc_class` |
| `levels` | `id`, `name`, `elevation`, `ifc_class` |
| `properties` | `element_id`, `set_name`, `name`, `value_type`, `value` |
| `groups` | `id`, `name`, `member_count` |
| `group_members` | `group_id`, `name`, `member_id` |

Lengths are in metres, areas in m² and volumes in m³. Walls use centreline
length and beams and columns use the 3D distance between their ends.
For floors, `SELECT SUM(net_area) FROM slabs` deducts the holes from the
plan area. These slab quantities are separate from storey area calculations.
Spaces use the outline area multiplied by the room height.
The `openings` table lists hosted windows and doors. The `types` table
covers planar, linear and opening types and gives the IFC class of their
instances. IDs are decimal strings.
Use quotes when filtering by ID. The following PowerShell example uses
the API folder configured above.

```powershell
$sql = 'SELECT type, COUNT(*) AS n, SUM(length) AS metres FROM walls GROUP BY type'
$batch = @{ commands = @(@{ command = 'schedule.query'; params = @{ sql = $sql } }) }
$reply = $batch | ConvertTo-Json -Depth 4 -Compress | python $cli send | ConvertFrom-Json
$reply.results[0].csv
```

For a group, try `SELECT member_id FROM group_members WHERE name = 'West wing'`.
This interface supports the native SELECT subset, including filtering,
grouping, sorting, aggregates and one inner join on IDs. For example,
to look up the fire rating of each wall with an explicit rating, send
this query on one line.

```sql
SELECT walls.id, properties.value FROM walls JOIN properties ON walls.id = properties.element_id WHERE properties.set_name = 'Pset_WallCommon' AND properties.name = 'FireRating'
```

Qualify both keys with table names and use `id` on at least one side.
The result includes one row per match. Filter by set and name before
summing lengths to avoid counting the same wall for each property.
Values retain the original text, including leading zeroes. Type properties
can be read by joining `types.id` to `properties.element_id`.
Assembly tables and placing a query on a drawing sheet are still pending.

## Assistant access

The Python adapters read the OpenAEC settings before each operation,
including every command in a batch. The common settings directory is
`%APPDATA%/OpenAEC` on Windows, `~/Library/Application Support/OpenAEC` on
macOS and `$XDG_CONFIG_HOME/openaec` on Linux (default `~/.config/openaec`).

The launcher owns `launcher/agents.json`. Its version 1 entry for `apps.bim`
takes precedence over `bim/agents.json`. With no entry, the BIM switch
applies. A missing launcher executable is tolerated during a ten-minute
update window. After that, its file is ignored while the program is missing.

To disable assistant commands without a launcher, set `allow` to `false`
in the BIM file. Preserve any other settings. With no file Studio keeps
its existing behaviour. An unreadable or malformed choice blocks commands.
The offline `commands --json` list remains available. The adapters never
write the choices. When `whenAppClosed` is `error`, open Studio yourself
and specify `--app` and the private API folder. The `headless` setting
prevents the legacy MCP tool from launching a window.

Use `app.folders` in the CLI, MCP or HTTP API to read the current
`readFolder` and `writeFolder` without starting Studio. An empty value
means no available folder was configured. The command never creates folders.

When an agent choice is active, the legacy MCP tools require an existing
`writeFolder` for file output. Pass an absolute path inside that folder to
`save` (`.ifcx` or `.ifcxb`) or `screenshot` (`save_to` ending in `.png`).
The parent directory must exist. Implicit saves, paths outside the folder
and linked destination files are refused. Capturing a screenshot without
writing a file is still possible. With no settings, the legacy tools keep
their previous behaviour.

These checks cover the Python adapters. Keep the native API directory
private. Automatic desktop launch from the command adapter, a settings
panel and full desktop command coverage are still pending.

## Managed desktop sessions

Set `OPENAEC_BEHEERD=1` in the session that starts Studio to open an empty
editor without the start screen or a recent model. For example, on a
Linux desktop with a running display server, start from the extracted
Studio directory.

```sh
OPENAEC_BEHEERD=1 OPENAEC_TAAL=nl ./bin/open-bim-studio
```

With a managed session, `--api FOLDER` also starts with an empty document.
An explicit file argument or `--example` still takes priority. The supported
language codes are `nl`, `en` and `lo`, including regional forms such as
`nl-NL`. An unknown or missing code keeps the saved language. Ordinary
sessions ignore `OPENAEC_TAAL`.

This setting only controls startup. It does not enable automation, grant
folder access or provide a headless session. SuperCloud integration and
opening and saving documents in its Docs workspace still need verification
in the target environment.

## Start the editor and attach

Start the editor with `--api FOLDER`, using an absolute folder path whose
parent already exists. For a native Windows development build:

```powershell
& 'C:\path\open-bim-studio-dev.exe' --example --api 'C:\path\api'
```

Alternatively, switch on **Collaborate > Automation > API / MCP** in the
editor. Its default folder is `open-bim-studio-api` under the editor's
working directory. The status bar shows `API FOLDER` while enabled.

Use Python 3.10 or later. Run the MCP adapter with:

```powershell
python -u C:\path\mcp\open_bim_studio_mcp.py --api-folder C:\path\api
```

Configure those command/arguments in an MCP client; the client starts the
stdio server on demand. `OPEN_BIM_STUDIO_API_FOLDER` is an alternative to
`--api-folder`. Without either setting, call the `connect` tool with
`{"folder":"C:/path/api"}`. A configured folder is used when the first model
tool is called; MCP initialization does not wait for the editor.

For multiple Windows app instances, pass `--pid 1234` or supply `pid` to
`connect` / `ui_window`. An existing instance must have the executable name
`open-bim-studio.exe` or `open-bim-studio-dev.exe` and the app window title.
Instances started by `launch` bind to the exact executable and process id.
Native file handling currently works best with an ASCII API-folder path on
Windows; request and response contents are UTF-8.

## MCP tools

| Tools | Purpose |
|---|---|
| `launch`, `connect`, `close` | Start/attach; close only processes this adapter launched |
| `state`, `elements`, `properties`, `buttons`, `system_types` | Inspect the model/editor |
| `create_wall`, `create_floor`, `create_building_system`, `create_linear` (after `use_profile` or `apply_type`) | Native model creation, one undo step each |
| `create_grid`, `repeat_grid`, `set_cursor` | Grid creation/repetition and the model cursor |
| `select`, `set_property`, `undo`, `redo` | Native selection, properties and transactions |
| `list_types`, `create_type`, `duplicate_type`, `set_type_field`, `apply_type`, `delete_type` | Native IfcTypes library and undoable definition edits |
| `tool_options` | Active numerical input, units, ortho and modification options |
| `press_button`, `key`, `click`, `move_pointer` | Native editor commands and plan points in metres |
| `fit_view`, `ribbon_tab` | Native view fitting and ribbon tab selection |
| `screenshot` | MCP `image/png` content; optional `save_to` path |
| `run_sentence` | One sentence of the command line, e.g. `draw a wall from (0, 0) to (5, 0)` |
| `bending_schedule` | The reinforcement bending schedule written as HTML and TSV, without the window |
| `ui_window`, `ui_click`, `ui_move`, `ui_drag`, `ui_key`, `ui_type`, `ui_scroll` | Windows window binding and visible UI control |

Model creation and plan coordinates use metres. `set_property` values use
the project's displayed unit, millimetres by default. `create_grid` accepts
`name, x1, y1, x2, y2, low, high` in metres. `repeat_grid` accepts `source`
(the grid id as a string, or `selected`), a `pattern` such as `5000 3x5400`,
and optional `unit_code` (0 mm, 1 cm, 2 m; otherwise the project unit).
`set_cursor` accepts `x,y` in metres and places the 3D cursor at z=0;
`state` returns `cursor3D: [x,y,z]`.

`press_button` sends editor commands; window/chrome-only buttons require
`ui_click`. `elements` lists storeys, walls, floors, systems, openings and
grids.

### Save a project

Use `save` for an existing IFCX project. For a new model or an older
`house.bim`, supply a destination such as `save C:/Projects/house.ifcx`
(MCP tool `save` with `path` set to `C:/Projects/house.ifcx`). The window
reports the saved path after writing. A request that needs a file dialog
returns an error so an unattended session can continue.

The native API and MCP accept only `.ifcx` or the explicit binary option
`.ifcxb` as project destinations. Keep the original `.bim` alongside the
new project. Use the export commands for exchange formats such as `.ifc`.

### Sentences: the command line's language

`run_sentence` (native verb `run SENTENCE`) runs the sentence a user would type
on the command line at the bottom left of the window, through the same
dispatch (`automation/bim_sentences.dl`): each sentence is one row of a table,
a pattern with slots and an action of native verbs. The answer is
`{"ok":true,"message":…}`, or `{"ok":false,"error":…}` naming the closest
sentence when it is not understood. A sentence that needs the window (press,
open, export, a tab, fit) normally answers at once and takes effect on the
window's next frame, as `ribbon` and `open` do. A save waits for the result
described above.

Points are `(x, y)` in metres, a coordinate optionally with `mm`, `cm` or `m`;
property values are in the project's length unit. Articles are optional.

```text
draw a wall from (0, 0) to (5, 0)            draw a floor from (0, 0) to (5, 4)
draw a section from (2, -1) to (2, 5)        draw a grid from (0, 0) to (0, 10)
place a door at (2.5, 0)                     place a window at (2.5, 4)
place the cursor at (1, 2)                   start the wall tool
press "View/Section"                         select the wall 162 / select 162 / select nothing
set the height of the selected wall to 3000  set the name of the selected space to "Küche"
set the name to "Ground floor"               delete the selected wall
open the view "A-A"                          open the sheet "A-101"
export the sheet to PDF / SVG                show the View tab
fit the view   save   undo   redo   escape
```

A new sentence is one line in `the bim sentence rules`. A line starting with
`>` is reserved for real DynLex code once a JIT can run it; the dispatch
(`run bim command sentence`) is where that mode plugs in.

### Windows screenshot and UI coordinates

Windows capture and input use `ctypes` and the standard library, without
extra Python packages. `screenshot` restores/focuses the bound app and
captures its **visible client area**, including the rendered Vulkan canvas.
The whole client area must be on screen and uncovered. This visible-screen
capture avoids the black Vulkan content produced by offscreen GDI window
rendering. `whole_screen: true` is refused on Windows.

`ui_window` returns the bound process/window identity and `client_width` /
`client_height`. All UI coordinates are **physical pixels relative to the
top-left corner of the screenshot**, excluding the operating system title
bar. Mixed-DPI displays use the same physical coordinate space for capture
and input. Reinspect after resizing the window.

Example MCP tool arguments:

```json
{"name":"screenshot","arguments":{}}
{"name":"ui_click","arguments":{"x":120,"y":80}}
{"name":"ui_key","arguments":{"key":"ctrl+a"}}
{"name":"ui_type","arguments":{"text":"Ground floor"}}
{"name":"ui_key","arguments":{"key":"enter"}}
{"name":"ui_scroll","arguments":{"x":250,"y":400,"steps":-3}}
```

UI calls verify process identity and foreground focus. They refuse ambiguous
instances, out-of-bounds/covered click points, physical modifier keys held
by the user, and system/window-switching shortcuts. Focus changes abort
subsequent input. Modal dialogs are not targeted; close them before using
these tools. A closed/replaced window requires an explicit reconnect.
Screenshots and UI calls need an interactive desktop; model tools can work
while the app is covered or minimized.

### Launch and Linux support

`launch` finds the binary through its `binary` argument,
`OPEN_BIM_STUDIO_BINARY`, or `open-bim-studio` on PATH. Windows opens the
native app visibly. Linux retains the nested Xephyr display (default `:97`)
and optional `display`, `width`, `height` arguments. Linux screenshots need
`python-xlib` and Pillow; native `ui_*` tools are Windows-only.

An uninstalled binary finds `fonts/` and `shaders/` through
`OPEN_BIM_STUDIO_HOME`. Windows also detects those folders beside the
executable. Output goes to `modeller.log` in the temporary launch folder;
a stopped process is reported with the end of that log. `close` and stdio
EOF terminate only processes launched by this adapter.

### Edit groups, tags and the status line

Native verbs `begin [NAME]`, `commit` and `rollback` make the changes of several
requests one undo step (or take them back); one group is open at a time and
`undo`/`redo` are refused inside it. `tag ID X Y` tags an element, `tags` lists
the tags, `message TEXT` writes on the status line. They are reachable through
HTTP `POST /api`; the MCP adapter has no tools for them yet.

## Extensions

An extension is a program the editor starts when its ribbon button is pressed
and that uses this API from a folder of its own: `bim_extensions.dl`, the
manager in `ui/panels/bim_extensions_window.dl`, the example in
[`examples/extensions/tag-columns/`](examples/extensions/tag-columns/README.md)
and [`docs/wiki/Extensions.md`](../docs/wiki/Extensions.md).

## Example: a building rebuilt through the UI

[`examples/fzk-haus/`](examples/fzk-haus/README.md) rebuilds the KIT FZK-Haus from its IFC through
the MCP server, the way a user works (ribbon, clicks, properties), and draws it: rooms, exterior
dimensions and two technical floor plans on A3 sheets, exported as PDF.

## Optional loopback HTTP API

```powershell
python C:\path\mcp\open_bim_studio_http.py --api-folder C:\path\api --pid 1234 --port 8765
Invoke-RestMethod http://127.0.0.1:8765/health
Invoke-RestMethod http://127.0.0.1:8765/api -Method Post -ContentType application/json -Body '{"verb":"state"}'
Invoke-RestMethod http://127.0.0.1:8765/api -Method Post -ContentType application/json -Body '{"verb":"wall","arguments":[0,0,5,0]}'
Invoke-RestMethod http://127.0.0.1:8765/tools/screenshot -Method Post -ContentType application/json -Body '{}'
```

- `GET /health`: adapter status/configuration; use native `ping` to check
  that the editor is actually answering.
- `POST /api`: `{"verb":"state","arguments":[]}` forwards a native command
  and returns its JSON response. Supported verbs: `ping`, `state`,
  `elements`, `buttons`, `button`, `key`, `pointer`, `click`, `press`,
  `release`, `drag`, `select`, `properties`, `property`, `wall`, `slab`, `system`,
  `systemtypes`, `grid`, `gridrepeat`, `cursor`, `types`, `typeadd`,
  `typeduplicate`, `typeset`, `typeapply`, `typedelete`, `options`, `undo`,
  `redo`, `fit`, `tab`, `run`.
- `POST /tools/NAME`: the body is the MCP tool's argument object; returns
  its MCP content blocks, including base64 PNGs for screenshots.

The HTTP server binds only `127.0.0.1`; there is no external bind option.
It accepts JSON POST bodies up to 1 MiB with a single Content-Length,
rejects browser Origin/cross-site requests and unexpected Host values, and
does not enable CORS. It has no authentication layer; callers are local
processes in the user's session. Stop it with Ctrl+C or terminate the helper
process when finished.

## Native folder transport and verification

A request contains an id, verb and arguments, one per line. Publish
`request.tmp` by atomically renaming it to `request`. The editor removes it
and publishes `response`: the same id followed by a JSON object with `ok`
and result fields, or `error`. Arguments cannot contain embedded newlines.

The adapters serialize calls using a thread lock plus an OS-owned
`transport.lock` file in the API folder. Separate MCP/HTTP processes using
these adapters can safely share the single native slot; locks are released
automatically when a process exits. Raw folder clients must implement the
same locking protocol or run without other clients. The lock file itself
may remain after exit. Model selection/state is shared across clients.

Headless Python verification from the repository root, without opening or
controlling the editor:

```powershell
python -B -m unittest discover -s automation/mcp -p test_mcp.py -v
```

The checks cover protocol validation, Unicode/framing, real loopback HTTP
forwarding to a stub native responder, concurrent bridge processes, window
identity/coordinate checks and refusal paths. A live native Windows smoke
test must additionally check screenshot contents (including the canvas),
UI input and a create/undo model roundtrip on the target graphics driver.

## Background IfcTypes editing

`list_types` reads definitions directly; `create_type`, `duplicate_type`,
`set_type_field`, `apply_type` and `delete_type` reuse the native IfcTypes
manager. Library editing creates no temporary model occurrences. IDs are
stable native model IDs, not row positions. A deletion refuses referenced
types. Successful definition changes have a native undo step.

Tabs: 0 Wall, 1 Slab, 2 Roof, 3 Ceiling, 4 Column, 5 Beam, 6 Pile,
7 Opening, 8 Profiles. Omitting `tab` from `list_types` lists all tabs;
catalog profiles also occur under their role tab. Creating on tab 8 makes
a plain beam type, editable on tab 5, matching the manager's Add action.

`list_types` returns `id`, `tab`, `family`, `role`, `name`, `ifcClass`,
`material`, `width`, `depth`, `sill`, `round`, `layerCount`, `useCount`,
`nlsfb`, `omniclass` and `layers` (material/thickness). Returned dimensions
are **metres**. For openings, depth is height and round identifies a door;
for planar types, width is total thickness.

`set_type_field` accepts a string value. Field 0 is name, 1 material,
2 width or planar layer thickness, 3 depth or opening height, 4 opening
sill, 5 NL-SfB, 6 OmniClass. Optional `layer` is zero-based and defaults to
0. Editing lengths uses **project units**, reported as `lengthUnit`:
0 millimetres, 1 centimetres, 2 metres. Unsupported fields are refused.

Native folder verbs are `types [TAB]`, `typeadd TAB`,
`typeduplicate TAB ID`, `typeset TAB ID FIELD VALUE [LAYER]`,
`typeapply TAB ID` and `typedelete TAB ID`. For example, HTTP POST `/api`
with `{"verb":"typeset","arguments":[0,123,2,"250",0]}` changes the
first wall layer to 250 project units. `typeapply` sets the drawing default
and changes a compatible selected occurrence; an incompatible selection
is retained.

`tool_options` (native `options`) reads the current tool, numeric input,
lengthUnit, orthoOn/orthoHeld, modify count/radial/sweep/copyMode/factor/
radius/chamfer/axis, and snap label/point. It does not change editor state.

### Hover and drag gestures

`ui_move {"x":400,"y":300}` moves the pointer without clicking, for hover
and native snapping. `ui_drag` operates in screenshot/client pixels, for
example `{"from_x":400,"from_y":300,"to_x":700,"to_y":500,"button":"left"}`.
Use left for selection/gizmos, or the app's configured middle/right button
for pan. The optional `steps` is 1–120 (default 12); `duration_ms` is
0–2000 (default 180). Normal app gestures should use a visible duration so
the app can process its mouse-down and intermediate frames.

Both drag endpoints and the interpolated path are checked before pressing.
Each step rechecks app identity, foreground, client geometry and occlusion.
If focus changes or the window moves/resizes, the gesture stops without
refocusing another window. A finally block releases the synthetic button
on success or failure, including failed movement or mouse-down injection.
Release physical modifier keys and mouse buttons before either tool;
modifier injection is unsupported. HTTP uses the same tools at
`POST /tools/ui_move` and `POST /tools/ui_drag`.

Click and key/chord tools send down and up in separate Windows input calls,
with a fixed 80 ms hold for the native editor's frame polling and a 40 ms
released interval between gestures. Focus/identity are checked throughout;
on failure, finally blocks release every synthetic key/button, including
partially accepted input batches. Unicode text still uses character events.
Drag also holds its initial point for 80 ms before motion, even with
`duration_ms: 0`, and allows a released frame after the gesture.

While the editor has a provisional move, rotate, drag, grab or push gesture,
native `wall`, `slab`, `system`, `property`, `grid`, `gridrepeat`, type-library
writes, `select`, `undo` and `redo` return `ok:false` with an active-gesture
error. Their MCP tools report the same refusal. Finish or cancel the gesture
first; refusal preserves geometry, selection, input and undo/redo state.
Read operations, `tool_options`, cursor placement and native
`key`/`pointer`/`click`/`press`/`release` gesture controls remain available;
`key` with Escape (256) cancels the original provisional transaction.

The pointer verbs (`pointer X Y`, `click X Y`, `press`, `release` and
`drag X1 Y1 X2 Y2 [STEPS]`, which presses, moves in STEPS steps and releases
in one request) hit-test and hover at their own plan coordinates: until the
real pointer moves, or a real button goes down, the window leaves the
editor's pointer where the last of them put it, wherever the real pointer
rests over the plan.
