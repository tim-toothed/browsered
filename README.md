# Browsered

![Browsered](banner.png)

Browsered gives Hermes Agent a persistent Chrome profile on Windows and Linux. Each task gets its own tab. You can take over locally or through Browserface for sign-in and verification.

## Install

Use a trusted Hermes Agent installation with plugin overrides enabled. Browsered runs Python under your user account.

```sh
hermes plugins install tim-toothed/browsered
hermes plugins enable browsered --allow-tool-override
hermes plugins list --plain --no-bundled
```

Run the setup command from the installed plugin directory:

| Platform | Command |
| --- | --- |
| Windows x64 (PowerShell, regular user) | `python .\install-browser-windows.py` |
| Debian or Ubuntu (amd64, systemd) | `sudo bash install-browser-linux.sh` |

Start a new Hermes session and ask the agent to open a website. Tabs in the same profile share cookies and sign-in state.
