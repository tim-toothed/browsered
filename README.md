# Browsered

![Browsered](banner.png)

Give Hermes Agent a persistent Google Chrome browser you can access remotely, even on a headless Linux server.

## Highlights

- **Hermes integration.** Use `browser_exec` to navigate pages, fill forms and transfer files.
- **Google Chrome over CDP.** Persistent logins, browser settings, and your configured extensions.
- **Managed profiles.** Separate browser environments for different accounts.
- **Parallel tasks.** Each task gets its own tab. On Windows, new task tabs open in the background.
- **Tab cleanup.** Close task-owned tabs and popups automatically while preserving unrelated tabs.
- **Remote access on Windows and Linux.** Open the agent’s browser through a temporary, OTP-protected HTTPS link.
- **On-demand lifecycle on Linux.** Start Chrome when needed and shut it down after inactivity.

## Installation

Requires Hermes Agent. Browsered runs Python under your user account.

```bash
hermes plugins install tim-toothed/browsered
hermes plugins enable browsered --allow-tool-override
```

Then install the Chrome host package for your platform.

### Verify activation

Run `hermes plugins list --plain --no-bundled` and check that `browsered` is enabled. After platform setup, try the [first run](#first-run) in a new chat.

### Windows

Uses installed Google Chrome and a persistent agent-owned profile.

```powershell
cd "$env:LOCALAPPDATA\hermes\plugins\browsered"
python .\install-browser-windows.py
```

### Linux

Supports Debian/Ubuntu amd64 with systemd.

```bash
cd ~/.hermes/plugins/browsered
sudo bash install-browser-linux.sh
```

The host installers configure the browser toolset for CLI and Telegram. Restart the active Hermes process through your installation’s normal launcher after setup.

### First run

Ask Hermes:

```text
Use Browsered to open https://example.com
and report the page title and visible text.
```

## Remote access

On Windows or Linux, use Browserface to connect to the same Chrome session the agent is using. Open a temporary HTTPS link, authenticate with an OTP, and complete a login or another manual step. The agent can then continue in that session.

### Setup

Set the public HTTPS address in your Hermes configuration:

```yaml
browser:
  harness:
    remote_access:
      public_url: https://browser.example.com
```

Route `/access/*` to `127.0.0.1:6080` on the browser host. Preserve the path, Host and Origin headers, and WebSocket upgrades.

**Anyone with the link and OTP can access all tabs in that Chrome instance.** Share them only with someone you trust.

### Verify

Ask Hermes:

```text
Open https://example.com and give me browser access for 10 minutes.
```

Open the returned link from another device, enter the OTP, and confirm that Chrome is visible and interactive. Ask Hermes to revoke access and resume the task.

## Platform support

| Capability | Windows | Linux |
|---|---|---|
| Chrome through CDP | Yes | Yes |
| Persistent profiles and profile switching | Yes | Yes |
| Configured Chrome extensions | Yes | Yes |
| Task-owned tab cleanup | Yes | Yes |
| Temporary remote access | Optional | Optional |
| On-demand startup and idle shutdown | — | Yes |

## Limitations

- Tabs in the same profile share cookies and sign-in state.
- On Windows, switching profiles restarts the shared browser. Schedule tasks that need different profiles separately.
- Automatic cookie rejection covers known banners in the main document. Browsered skips ambiguous choices.

## Roadmap

- **Focused page reads.** Evaluate whether Hermes can check updated rows on large dashboards without repeatedly reading the entire page.

## Credits and license

Browsered is based on Browser Use’s Browser Harness. See the [MIT license](LICENSE) and [third-party notices](THIRD_PARTY_NOTICES.md).
