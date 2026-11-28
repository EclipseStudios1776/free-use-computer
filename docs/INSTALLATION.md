# Installation and connection

This build targets Windows 10/11. I recommend starting with a small project you own and a harmless test application. Do not grant access to a folder containing passwords, API keys or unrelated personal files.

## 1. Install prerequisites

- Python 3.10+ available in PowerShell as `python`, with Tk for the optional setup dialog.
- Git if you want Git and GitHub tools.
- A compatible MCP client or eligible ChatGPT connection. The ZIP is not a hosted MCP service.
- Docker Desktop or another compatible local Docker installation only if you want the optional sandbox. You do not need Docker for file operations.

Download [the inner release ZIP](../free-computer-use-0.1.0.zip) and extract it. The folder must contain `plugin.json`, `mcp.json` and `server/bridge.py`. Open PowerShell there.

```powershell
python --version
python -m pip install -r server/requirements-windows.txt
python server/manage.py add my-project "C:\Projects\MyProject"
python server/manage.py doctor
```

Use your real project path. `doctor` reports Python, Git, Docker, Pillow, pywinauto, tool count and workspace configuration. A missing optional component does not mean the entire server failed.

## 2. Register additional projects

```powershell
python server/manage.py add frontend "C:\Projects\Frontend"
python server/manage.py add backend "C:\Projects\Backend"
python server/manage.py list
python server/manage.py select frontend
```

Up to ten registered directories are supported. The latest registration becomes the active project unless changed. Alternatively, run `python server/setup.py` for a local folder selection dialog. The settings are saved to `%USERPROFILE%\.free-computer-use\config.json`; keep them private and do not commit this file.

## 3. Verify the local protocol

```powershell
'{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}' | python server/manage.py serve
```

For an interactive diagnostic only, run:

```powershell
python server/manage.py serve
```

The process waits for newline-delimited JSON-RPC. It does not print a server URL, open a TCP port, or show a graphical interface. An empty Enter can produce a JSON parse error; it has not necessarily crashed. Stop it with Ctrl+C before setting up a client-managed process.

## 4. Choose one connection method

### A. Compatible local MCP executor

If your desktop host supports local plugin execution, install/import the inner archive using its supported plugin interface, or configure the stdio process in the host's MCP settings. The included manifest defines the command `python -u ${PLUGIN_ROOT}/server/bridge.py` with the plugin root as working directory. For a host that accepts direct stdio settings, use the actual absolute path instead of the placeholder. For example:

```json
{
  "mcpServers": {
    "free-computer-use": {
      "command": "python",
      "args": ["-u", "C:/Tools/free-computer-use-0.1.0/server/bridge.py"]
    }
  }
}
```

Configuration formats vary; follow the client documentation. A client-managed stdio process normally needs no manually open PowerShell window. The process is started by the client when supported. Merely seeing a plugin card is not evidence that its local process is running.

### B. OpenAI Secure MCP Tunnel (eligible accounts only)

Use the official tunnel mechanism if the ChatGPT connection interface requires a tunnel or remote endpoint. This path depends on the account, product, workspace and Platform permissions. The local bridge has no paid model API requirement of its own, but the tunnel requires a separately issued runtime API credential and OpenAI access; pricing and eligibility are not controlled by this project.

1. Open [Platform Tunnels](https://platform.openai.com/settings/organization/tunnels), create or select a tunnel with the correct organization/workspace association, and copy its ID. Tunnel management requires the relevant permission.
2. Obtain the restricted runtime API key through the Platform organization settings, with permission to read and use tunnels. Use a runtime key, not an organization admin key. Never put it in GitHub, chat, a screenshot or the plugin ZIP.
3. Download the matching Windows binary from [official Tunnel Client releases](https://github.com/openai/tunnel-client/releases/latest), extract it and put `tunnel-client.exe` in the plugin's extracted root or adjust its path in the commands below.
4. In PowerShell in the extracted plugin root, check the installed client's help. Then configure the current session as follows:

```powershell
.\tunnel-client.exe help quickstart
$env:CONTROL_PLANE_TUNNEL_ID = Read-Host "Tunnel ID"
$key = Read-Host "Restricted tunnel runtime API key" -AsSecureString
$env:CONTROL_PLANE_API_KEY = [System.Net.NetworkCredential]::new("", $key).Password
$python = ((Get-Command python -ErrorAction Stop).Source).Replace('\', '/')
$bridge = (Resolve-Path .\server\bridge.py).Path.Replace('\', '/')
$env:MCP_COMMAND = '"' + $python + '" -u "' + $bridge + '"'
.\tunnel-client.exe doctor --explain
.\tunnel-client.exe run
```

The absolute command paths avoid depending on the tunnel client's working directory. The client should launch the stdio MCP server; do not run a second copy of the stdio server manually. Keep this PowerShell window running for the duration of your connection. Use the local health/readiness UI advertised by the client, if available, to confirm it is ready. Follow the official client help if its flags differ from this example.

5. In eligible ChatGPT settings, go to **Plugins → Add custom MCP server** (labels may vary). Give it a name, select **Tunnel**, and select or paste the same authorized tunnel ID. This stdio server has no separate upstream OAuth or API-key layer; only choose no upstream authentication for a private, access-controlled tunnel you own. The tunnel runtime itself still authenticates with its restricted key. Do not share access with untrusted users.
6. Review the warning, confirm the connection, inspect the discovered tools, then select the resulting plugin in a new conversation.

Only the official transport is documented here; this release does not bundle the tunnel binary, provide a remote hosted service, or prove that the user's ChatGPT plan permits custom MCP execution.

References: [OpenAI Secure MCP Tunnel guide](https://developers.openai.com/api/docs/guides/secure-mcp-tunnels), [Tunnel Client end-user guide](https://github.com/openai/tunnel-client/blob/master/docs/end-user-guide.md), [ChatGPT custom MCP connections](https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt). The Help Center describes full custom MCP support for eligible Business/Enterprise/Edu web workspaces and limited read/fetch connections for Pro; plan and feature availability can change. A Free account is not guaranteed to have these permissions.

## 5. Prove the connection

In the selected ChatGPT conversation, ask:

> Call the real `status` tool and `projects_list`. Return the configured project ID, workspace path and platform. Do not guess or infer them from my message. Then call `project_map` without editing anything.

Check the actual tool invocation and its output against `doctor`. If the tool is not available, the assistant cannot access the computer through this bridge. Do not confuse the plugin's written instructions with working tool calls.

## 6. Stop or revoke access

For a tunnel session, stop the foreground client with Ctrl+C, then remove runtime credentials from the shell or close it:

```powershell
Remove-Item Env:CONTROL_PLANE_API_KEY -ErrorAction SilentlyContinue
Remove-Item Env:CONTROL_PLANE_TUNNEL_ID -ErrorAction SilentlyContinue
Remove-Item Env:MCP_COMMAND -ErrorAction SilentlyContinue
Remove-Variable key -ErrorAction SilentlyContinue
```

For local executor mode, close/disconnect the relevant session. Remove the plugin or revoke its access using the host's settings. Remove or edit the local config only when the process has stopped; this removes registration, not your actual project files. Revoke exposed keys through the issuing Platform settings. Stopping a local process does not delete information already returned to the host.
