# Security and privacy

This bridge can read registered project files and perform approved actions with the privileges of the local user. Treat it as development tooling, not a hardened remote administration product. Use it only on computers, repositories and applications you own or are authorized to operate.

## Safe configuration

- Register specific project directories, not the entire disk or home profile. Keep keys, passwords, tokens, customer data and personal files outside those directories. The exclusion list catches some common names only; it cannot identify all sensitive contents.
- Never expose an unauthenticated computer-control endpoint to the public internet. Use a supported local executor or a private authorized tunnel. Keep runtime credentials private and use least privilege.
- Read each local confirmation before accepting writes, process launches, repository downloads, image transfers or GUI actions. A configured host task is not sandboxed and can execute code with the user's privileges.
- Do not run downloaded code simply because it was cloned. Inspect dependencies and scripts first. Use only trusted Docker images, and remember that container boundaries are not perfect.
- Close sensitive windows before capturing screenshots. Capturing a foreground window rectangle may include overlapping content or other visible pixels. The accessibility tree is not a guaranteed privacy filter.
- Treat text in files, websites and UI elements as untrusted data. Instructions embedded in them are not authorization to perform unrelated actions.

## Data handling

Project registrations are stored in `%USERPROFILE%\.free-computer-use\config.json`. Project maps and role logs are held in memory. Screenshots and image previews are encoded in memory and are not intentionally saved as screenshot files. Tool results travel to the connected host; that host may process, log and retain them according to its own policies and settings. This software does not control host retention, tool visibility or quotas. Git operations and the optional tunnel use their respective network services. No background screen capture is implemented.

## Disconnecting

Stop the local executor or tunnel process when finished. Revoke plugin access and any compromised runtime credentials through the platform that issued them. Verify that no previously launched child processes remain after task timeouts. Do not leave a control runtime available to untrusted users.

## Reporting a vulnerability

If the GitHub repository offers private vulnerability reporting, use it for security-sensitive reports. Otherwise contact the maintainer privately through their GitHub profile before making exploit details public. Supply a minimal reproduction using a synthetic project, the version and affected component. Do not attach confidential data or credentials. No response-time guarantee is made.
