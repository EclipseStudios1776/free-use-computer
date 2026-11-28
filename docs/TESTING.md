# Testing and verification

## Reproduce the automated suite

Extract the nested release or use the checked-in `source` directory. Run these commands from the directory containing `server/`:

```powershell
python -m pip install -r server/requirements-windows.txt
python -m unittest discover -s server -v
```

On Linux, the cross-platform suite can be run with Python, Git and Pillow installed; the Windows-only pywinauto dependency is not required by the Linux test run.

## Recorded release result

The unchanged release ZIP was extracted and re-tested on November 28, 2026, using Python 3.13.5 on Linux. **56 tests ran; 56 passed.** See the [recheck log](./TEST-RESULTS.txt) and the original [release test log](../source/TEST-RESULTS.txt).

The suite includes local file operations, path validation, approved-write behavior with mocked consent, Git against a local test repository, catalog enumeration, project selection and maps, role limits and protocol subprocess tests. It also checks image encoding and several invalid/denied operation paths. This is not a full security audit.

| Check | Status |
| --- | --- |
| Local MCP discovery and request handling | Automated tests passed |
| 40 tool definitions | Verified in automated suite |
| 1,500 catalog entries | Verified in automated suite |
| Workspace isolation and role coordination | Automated tests passed |
| Real Windows GUI input and screenshots | Integration test pending |
| Actual Docker container execution | Integration test pending |
| Network GitHub clone | Integration test pending |
| ChatGPT ordinary chat with an active connection | Not verified end-to-end |
| ChatGPT Free access to the full tool set | Not verified; subject to host eligibility |

## Manual Windows acceptance checklist

Use a disposable project and trusted test application. Confirm Python/Git prerequisites, run `doctor`, and test the local protocol. Establish a supported connection and verify real `status` and project-map outputs. Preview and approve a harmless text change, run a configured unit test, and verify the exit status. Confirm that denying a write or GUI operation prevents that operation. Inspect one trusted foreground window, test one approved click or navigation key, and confirm that switching to an unregistered application blocks GUI access. Test optional Docker and repository operations separately. Finally disconnect the runtime and confirm that new tool calls fail.

Do not label the release fully Windows-verified until these checks have actual evidence.
