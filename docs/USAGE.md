# Using free-computer-use

Once the real MCP connection is established, use normal language. The calling model can select the relevant tool instead of asking you to attach individual source files manually. The assistant should report actual tool results and ask before doing anything that needs approval.

## Explore a project

> /map — Select project `frontend`, build a project map, list the key manifests and tests, and explain the main entrypoints. Do not write files.

`project_map` indexes up to 5,000 permitted files and reports a summary. `project_find` searches indexed paths; `search_text` searches a bounded set of supported text files. Results can be incomplete. Ask for specific files and ranges, or refresh the map after edits made outside the bridge. Tools accept an optional `project` ID to address a registered workspace directly. The active selection is not ten concurrent execution sessions.

## Make a small code change

> /fix — Find the cause of the failing unit test. Read the relevant source, preview your proposed change and show the validation plan. After I approve the local write, run the configured test and report the real exit code.

`write_text` uses an expected SHA-256 hash to detect changes before writing; new files use the literal `NEW`. It supports bounded text replacements, not arbitrary binary patching or whole-repository writes. `copy_project_file` copies within one registered project after approval, without overwriting, for files up to 64 MiB. `read_many` accepts a JSON-encoded array of 1–12 file paths as its `paths` string argument. Use version control and review diffs before applying changes.

## Run a build, test or trusted executable

Register a specific command locally first. In PowerShell from the bridge folder:

```powershell
python server/manage.py task my-project test -- python -m unittest discover
python server/manage.py task my-project build -- cargo build
```

The second example requires a Rust project and Cargo; choose a command appropriate to your own project. A configured executable can also be registered with its absolute path. The assistant cannot register arbitrary commands remotely. Each `run_task` call requires local confirmation and runs the exact registered argument list with the current Windows user's privileges. The process has a 60-second wait limit; a timed-out parent process may leave descendants, so check locally before retrying. Only register commands you trust.

> /test — Run the registered `test` task in `my-project`. Report the exit code, output tail, timeout status and anything that was not tested.

## Review an application's interface

First select a trusted executable, for example a small local test app you developed:

```powershell
python server/manage.py ui my-project "C:\Projects\MyProject\bin\MyTestApp.exe"
```

Launch the app locally (or use a locally registered task), bring its window into the foreground, and ask:

> /ui — Inspect my selected test application using UI Automation. Request one screenshot only if necessary. Do not click or enter text until I approve.

The tools can read a bounded accessibility tree, obtain window geometry, request one or up to six still images, click relative window coordinates, press a single supported navigation key or set text in an identified non-password edit control. Coordinates from downscaled screenshots must be mapped back to the actual window rectangle before clicking. Each operation requires local consent and the selected executable must remain in the foreground. Some custom-rendered applications expose little or no UI Automation data. This build is not a live video streamer, desktop surveillance system or unrestricted keyboard automation service.

## Read an image from a project

> In project `my-project`, use `read_project_image` on `assets/preview.png`. Ask for local approval and describe only the returned image.

Supported formats are PNG, JPEG and WebP (input up to 15 MB and 20 million pixels). The bridge returns a bounded JPEG preview, with dimensions capped at 1280 pixels per side. This tool result is still processed by the host and subject to its image, tool and retention rules. It cannot bypass attachment or model quotas.

## Use the GitHub tools

> /git — Show the current Git status and recent commits, without editing the repository. If I approve, clone `https://github.com/owner/repository` into a new subfolder of my registered project.

Replace the illustrative URL with an actual public repository. `clone_github` accepts public HTTPS GitHub repository URLs, shallow clones without submodules, and requires consent. It does not automatically install dependencies or execute downloaded code. Network availability, GitHub limits and a 90-second clone timeout still apply.

## Use the optional Python sandbox

Install Docker separately and obtain a trusted image yourself. For example:

```powershell
docker pull python:3.12-slim
python server/manage.py sandbox my-project python:3.12-slim
```

> Run a small Python calculation through `sandbox_python`, then report its output and exit code.

The approved container uses no network and no project mounts, with a read-only root filesystem, limited temporary space, non-root user, dropped capabilities, 256 MiB memory, one CPU, 64 PIDs and a maximum tool timeout of 60 seconds. Docker must already have the image. This is intended for short trusted experiments, not an absolute security guarantee; it does not compile arbitrary languages or run arbitrary host programs. Docker execution has not been integration-tested in this release.

## Load engineering workflows on demand

> Find a workflow for Python regression testing with `catalog_search`, then load the matching ID using `catalog_load`. Apply it to the registered project.

The catalog contains 1,500 cards. It is indexed locally, and only matching IDs or selected cards are returned to the model. Each card suggests a task, relevant project files, a starting tool, a procedure and acceptance criteria. This is a way to organize work, not to add 1,500 separately executing tools.

## Coordinate up to ten sub-agent roles

> /agents — Create three roles: Architect, Implementer and Tester. Assign goals and instructions to each, track their state, and record the evidence from actual tool calls. Keep all writes subject to local approval.

Role records can contain a name, project, goal, instructions, policy, state and short log. The host model performs the tasks itself. Roles do not create extra model inference, new conversations or background execution. Up to ten role records can exist in a server session; finish or block a role before removing it. Records are in memory and disappear when the MCP process restarts.

## Work toward a goal

> /goal — Define the smallest working version of my application. Inspect the project, outline measurable acceptance criteria, propose changes, and run approved tests. Report confirmed results and blockers. Do not continue beyond the current host limits.

Longer workflows depend on the calling model's turn duration, allowed tools, context and plan. The bridge does not keep a model running after the host stops the turn.
