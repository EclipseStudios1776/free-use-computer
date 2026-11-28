# Troubleshooting

| Symptom | What to check |
| --- | --- |
| `python` is not recognized | Install Python and ensure its executable is on PATH. Open a new terminal. |
| `serve` shows nothing | Normal for stdio: it waits for JSON-RPC input, not HTTP requests. |
| `-32600` / `Expecting value` after pressing Enter | The empty line was not a JSON request. Use the one-line protocol check in the installation guide. |
| `doctor` reports missing Docker | Only the Docker sandbox needs it. Install/configure Docker separately if desired. |
| Plugin appears but tools are unavailable | Check whether the host supports local execution, whether a tunnel is required and whether the account permits custom MCP tools. A plugin card is not proof of a connection. |
| The connection screen reports rate limit exceeded | Check official service status and tunnel readiness; respect the retry delay. Do not repeatedly create connections or try to evade the limit. |
| Tunnel ID exists but discovery fails | Verify organization/workspace association, runtime credentials and permission, then inspect the running client's readiness. |
| `Window or geometry changed` | Bring the registered test app to the foreground and retry the approved operation. Do not switch windows while it executes. |
| `Foreground executable not selected` | Register the exact trusted executable locally with `manage.py ui`. |
| Image tool fails | Use an approved PNG, JPEG or WebP within the documented size/pixel limits. The host must support image tool results. |
| `Task is not locally configured` | Register the exact trusted command with `manage.py task`. |
| Map misses files | Check the 5,000-file scan cap, exclusions and cached-map freshness; request refresh. |
| A request returns truncated output | Request a narrower file range or search. Truncation is intentional. |

For a bug report, include the release manifest version, Windows/Python version, `doctor` output with private paths redacted, exact operation, expected behavior and actual error. Do not include API keys, tunnel IDs, project contents, screenshots containing private data or personal files.

Official references: [Tunnel Client troubleshooting](https://github.com/openai/tunnel-client/blob/master/docs/troubleshooting.md), [OpenAI Status](https://status.openai.com/).
