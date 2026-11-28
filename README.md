# free-computer-use

**A local computer-use and coding bridge for ChatGPT.**

I started this project because I wanted more than a chat window that could explain code. I wanted a way to let an AI assistant inspect a real project on my computer, understand its structure, make approved changes, run tests, and check the interface of an application I was building.

The goal is to bring a Codex-style development workflow to ordinary ChatGPT conversations, including Free wherever the platform allows the necessary custom tools. The bridge itself is free to use for noncommercial purposes. It does not unlock paid ChatGPT features, remove limits, or make unsupported Free accounts capable of running custom MCP servers. Full end-to-end ChatGPT Free access has not been verified.

## Download

[**Download free-computer-use-0.1.0.zip**](./free-computer-use-0.1.0.zip)

The release archive contains the complete local MCP implementation and plugin manifests. Extract it before running the installation commands. You can also browse the implementation in [`source/`](./source/). The archive filename is intentionally kept at `0.1.0`; the plugin manifest inside this build is `0.3.0`.

Read the [license](./LICENSE) and [security notes](./SECURITY.md) before using the software.

## What is included

| Feature | Current build |
| --- | --- |
| MCP tools | 40 implemented tool endpoints |
| On-demand workflows | 1,500 indexed cards across 30 technology profiles and 50 procedures |
| Projects | Up to 10 explicitly registered local workspaces |
| Sub-agent coordination | Up to 10 task/role records for the calling model |
| Workflow modes | 15 slash-style commands |
| Project intelligence | Cached file maps, manifest detection, tests and search |
| Coding | Read and search source, inspect Python symbols and JSON, preview diffs, approve file edits |
| Execution | User-configured local build/test tasks and optional Docker Python sandbox |
| GitHub | Approved public repository cloning; Git status, history and change statistics |
| Computer use | Approved screenshots and accessibility-tree inspection of a selected foreground application; mouse clicks, navigation keys and non-password edit controls |
| Tests | 56/56 automated tests passed on Linux in the release recheck |

The 1,500 cards are engineering recipes loaded by ID as needed, not 1,500 separate executable programs. The sub-agents are organizational roles of a single calling model, not ten separate AI processes. The interface inspector uses Windows UI Automation; it is not a continuous video feed.

## Quick start (Windows)

Install [Python 3.10 or newer](https://www.python.org/downloads/) and, for repository features, [Git](https://git-scm.com/downloads). Open PowerShell in the **extracted inner archive** and run:

```powershell
python -m pip install -r server/requirements-windows.txt
python server/manage.py add my-project "C:\Projects\MyProject"
python server/manage.py doctor
```

Replace `C:\Projects\MyProject` with a real directory you own and want the assistant to inspect. Do not register your entire drive or user profile.

To test the local MCP transport:

```powershell
'{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}' | python server/manage.py serve
```

A JSON response containing tool definitions confirms the local server can answer a request. It does not confirm a connection to ChatGPT.

## Connecting ChatGPT

The packaged server uses MCP over standard input/output (stdio). A compatible local MCP executor can start it using the included manifest. For eligible ChatGPT accounts that connect through a remote MCP interface, use an authorized OpenAI Secure MCP Tunnel. Do not expose a computer-control server directly to the public internet.

Uploading the plugin ZIP, starting the local server, or creating a tunnel ID alone does not establish a connection. See the [complete installation and connection guide](./docs/INSTALLATION.md), including runtime-key setup, tunnel readiness and a real tool-call check.

Once connected, select the plugin in an eligible chat and try:

> Call `status` and `projects_list`. Report the real configured workspace and project IDs. Then build a project map and explain the entrypoints. Do not modify files.

## How I use the workflow modes

| Mode | Purpose |
| --- | --- |
| `/goal` | Define a measurable goal and acceptance criteria |
| `/plan` | Plan implementation and verification |
| `/build` | Run an approved configured build task |
| `/test` | Execute configured tests and inspect output |
| `/debug` | Reproduce and isolate an error |
| `/review` | Review source and changes |
| `/fix` | Prepare a fix and regression test |
| `/refactor` | Improve structure while preserving behavior |
| `/audit` | Review dependencies and trust boundaries |
| `/map` | Understand project structure |
| `/ui` | Inspect the approved application interface |
| `/git` | Review Git state or request a repository clone |
| `/bench` | Run configured measurements |
| `/agents` | Organize work into specialized roles |
| `/status` | Summarize progress and blockers |

These are prompt conventions backed by `workflow_mode`, not native ChatGPT commands. They do not extend conversation or model limits.

## Documentation

- [Installation, local MCP and ChatGPT connection](./docs/INSTALLATION.md)
- [Usage and practical examples](./docs/USAGE.md)
- [Architecture and tool groups](./docs/ARCHITECTURE.md)
- [Testing and verification](./docs/TESTING.md)
- [Troubleshooting](./docs/TROUBLESHOOTING.md)
- [Security and privacy](./SECURITY.md)
- [Contributing](./CONTRIBUTING.md) and [changelog](./CHANGELOG.md)

## Release status

The local protocol, catalog, project operations and role coordination have automated test coverage. Windows GUI interaction, actual Docker execution, GitHub network cloning and a full ChatGPT connection are still awaiting dedicated integration verification. A passing test suite is not proof that every feature works in every host or on every subscription plan.

## License and contributions

I want people to be able to study the code, fork it, improve it and share their improvements for free. I do not give permission to sell this software, monetize its distribution or use it commercially. The [Free Computer Use Noncommercial License 1.0](./LICENSE) sets out the terms. This is source-available software, not an OSI-approved open-source license.

This is an independent project by **Eclipse Studios**, not an official OpenAI or Codex product. Contributions, reproducible bug reports and noncommercial forks are welcome.
