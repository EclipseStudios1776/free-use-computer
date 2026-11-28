# free-computer-use — 0.1.0 archive / release 0.3.0

Local Windows 10/11 development MCP bridge, Python 3.10+. No hosted relay, no paid API dependency, no background capture or unrestricted desktop control. The **ZIP filename** remains `free-computer-use-0.1.0.zip` by request; the account manifest uses monotonically increasing release numbers. A supported local executor must start the MCP process. The stdio server itself is free; platform availability, model limits, file/image and tool quotas still apply. It cannot enable unavailable features in Free web chat, start parallel model inference, or keep a chat model working after the host stops the turn.

## Quick start (PowerShell)

Extract this package, install Python and optionally Git, then open a terminal in the extracted package directory:

```powershell
python -m pip install -r server/requirements-windows.txt
python server/manage.py add my-project "C:\Users\1\Documents\MyProject"
python server/manage.py doctor
```

For a manual MCP protocol session (not a ChatGPT connection): `python server/manage.py serve`. In a supported local ChatGPT/Codex executor, select/install the account plugin; it launches `python -u server/bridge.py` via the manifest. Do not start an extra process. If the host cannot discover local tools, no access exists from that host. `python server/setup.py` is an optional GUI setup alternative. 

From the root of an existing project, use `python "C:\path\to\free-computer-use\server\manage.py" add my-project .`. Repeat with another ID and path, up to 10. The model can use `projects_list`, `project_select` or pass `project` to individual tools. No drive-wide search or automatic expansion to unrelated directories. `project_select` builds a map; `project_map` and `project_find` expose cached bounded results. The map scans up to 5000 permitted files and excludes common dependency/build/secret paths. It is invalidated on supported changes; refresh after external edits. Exclusions are best effort, not secret detection; keep sensitive files outside authorized projects.

## Configure optional local execution

```powershell
python server/manage.py task my-project test -- python -m unittest discover
python server/manage.py ui my-project "C:\path\to\trusted-test-app.exe"
python server/manage.py sandbox my-project python:3.12-slim
```

`task` registers exact trusted argv locally; each run requires local approval. Commands run with the user's OS privileges, not sandboxed. The model cannot add arbitrary host shell commands or tasks through MCP. Docker Python is separate and requires Docker plus a locally obtained trusted image (e.g. manually `docker pull python:3.12-slim`); no automatic pull, no network, no mounts, read-only root filesystem, CPU/memory/process and time limits. Docker is not a perfect security boundary. Only run code you trust; check timeout cleanup warnings. No Windows Docker integration test was possible in the build environment.

## On-demand catalog

40 real MCP tools. `catalog-index.json` is an index of exactly 1500 workflow cards (30 technology profiles × 50 engineering procedures). They are parameterized skill-like recipes, not 1500 separate executables or 1500 separately installed native ChatGPT skills. `catalog_search` returns a bounded page of IDs; `catalog_load` returns one card's task, relevant ecosystem files, first tool, procedure and acceptance criteria. No automatic third-party code installation. `clone_github` downloads public GitHub source into a new authorized project subfolder after consent, with a timeout and no submodules; inspect before execution. No promises of unlimited GitHub requests.

## Workflow commands / roles

`workflow_mode` supports `/goal`, `/plan`, `/build`, `/test`, `/debug`, `/review`, `/fix`, `/refactor`, `/audit`, `/map`, `/ui`, `/git`, `/bench`, `/agents`, `/status`. These are text conventions and tool-provided guides, not native slash commands or changes to host scheduling, model capability or quotas. `role_create`, `role_list`, `role_read`, `role_update`, `role_remove` support up to 10 in-memory role/task records with goals, instructions, policies, project IDs, state and short logs. The calling model executes tasks within its own session. No independent or parallel LLM agents are created, no model API keys used. Logs are lost on server restart.

## Screen and files

Original window tools preserved: `window_info`, `observe_window` (Windows UI Automation semantic tree, not a live visual stream), `capture_window` (1–6 frames, bounded response, in RAM), `click_window`, `press_window_key`, `set_edit_text`. Only selected foreground executable, interactive approval and scope checks. Close sensitive windows; capture can include overlapping windows or other visible content. `read_project_image` transfers one approved image as image content via MCP; normal host quotas and retention apply. `read_text`, `read_many`, `copy_project_file`, `write_text` support scoped reads, copying and approved updates; no hidden transfers or bypass of limits. Stop/remove local plugin session to disconnect. No continuous background access.

## Verification

Run `python -m unittest discover -s server -v`. `TEST-RESULTS.txt` includes the actual build test log. The tests run on Linux, including a real subprocess MCP handshake, local Git repository, catalog enumeration, workspace separation, mock local approvals and image encoding. No real interactive Windows GUI, Docker runtime, GitHub network clone or target ChatGPT Free integration tested. Use `python server/manage.py doctor` for local prerequisites; test UI and host separately. 
