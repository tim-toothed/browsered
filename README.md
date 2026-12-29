# Browsered

![Browsered](banner.png)

Give Hermes Agent a persistent Google Chrome browser you can access remotely, even on a headless Linux server.

## What changed in 1.5.5

On managed Linux Chrome (port 9222), select an existing internal profile with `/usr/local/libexec/hermes-browsered/browser-profile select agent --profile-directory "Profile 1"`. The choice survives idle restarts until another selection or reboot. Check `active_profile_directory` with `status`. Pass `profile_directory` to `browser_exec` to reject a different selection. Upgrading from an older release requires refreshing the Linux host scripts as well as the Hermes plugin.

## What changed in 1.5.4

Remote Access now ships with Browsered on Windows and Linux. Multiple profiles can share one listener. Linux starts additional Chrome instances on demand and shuts down idle instances independently. Browserface prefers Hermes Node.js and can install it through Hermes PM when needed.

## What changed in 1.5.3

`capture_screenshot()` now reports its file directly to the plugin. Large browser output can no longer stall the Gateway during screenshot detection. Printing a file path alone no longer attaches an image.

### Changes since the previous release (1.5.1)

Upgrading from 1.5.1? Read [the migration steps](#migration-from-browser-harness-151) before replacing the plugin. Existing jobs may refer to the old skill or installation paths.

- Each task opens its own foreground tab. If another tab takes focus, `scroll()` brings the task tab forward before sending wheel input. This can switch the visible tab during parallel work.
- Tasks sharing a browser use a per-site queue. Separate Chrome profiles are still the safest way to keep different signed-in accounts apart.
- Use `handoff_tab()` and `resume_tab()` for manual sign-in or verification. On Windows, `leave_open()` leaves the tab with the user.
- `browsered:operations` covers live DOM inspection, click diagnostics, downloads and drag-and-drop uploads. The tool exposed to the agent is still `browser_exec`.

## Highlights

- **Hermes integration.** `browser_exec` launches the bundled `browsered` module in a separate process using the Hermes interpreter. Hermes resolves dependencies from `pyproject.toml`. Development and CI use `uv.lock`.
- **Google Chrome over CDP.** Persistent logins, browser settings, and your configured extensions.
- **Managed profiles.** Separate browser environments for different accounts.
- **Tab cleanup.** Close task-owned tabs and popups automatically while preserving unrelated tabs.
- **Remote access on Linux.** Open the agent’s browser through a temporary, OTP-protected HTTPS link.
- **On-demand lifecycle on Linux.** Start Chrome when needed and shut it down after inactivity.

## Installation

### Install the plugin (fresh installation)

```bash
hermes plugins install tim-toothed/browsered
hermes plugins enable browsered --allow-tool-override
hermes plugins list --plain --no-bundled
```

Confirm `browsered` is enabled. Run the host installer below from the installed plugin directory. For links see [Remote Access](#remote-access-on-windows-and-linux).

**Upgrading Browser Harness?** Follow [migration](#migration-from-browser-harness-151) before enabling Browsered. Linux migration stops the legacy standalone broker. Restore Remote Access in the same maintenance window, proxy `/access/*` to the plugin and verify OTP, viewer control and revocation before resuming work.

The plugin registers `browsered:operations` directly with Hermes. No separate skill installation is required. Linux host setup stores the writable registry in `$HERMES_HOME/data/browsered/browser-profiles.json`. The old `skills/browser-harness/browser-profiles.json` remains readable before setup and on Windows.

### Entry points

| File | Purpose |
|---|---|
| `install-browser-linux.sh` | Chrome, display environment and Browsered host integration on Debian/Ubuntu amd64 with systemd |
| `install-browser-windows.py` | Windows host integration with Chrome discovery and optional installation |
| `remote-access/install-remote-access.py` | Legacy standalone deployment only |
| `installer/lib.py` | Shared implementation used by the component installers; not an installation command |

Target: Hermes Agent >=0.23.0 on Windows or Linux. Stock 1.0.0 rejects the built-in tool name overrides during catalog validation. This checkout requires explicit override support and is not a catalog release.

Browsered executes Python on the host as the Hermes user. Enable it only for trusted users. It launches Chrome and a local daemon, checks processes and profile preferences, and uses loopback CDP. Chrome retains site sessions and downloads in its dedicated profile. Page content and screenshots may reach your model provider. The optional viewer grants control of the managed browser, including other tabs. Keep links private. No plugin telemetry is sent.

Host setup runs system commands, including package installation and Linux service configuration. Missing Chrome is downloaded from dl.google.com with a pinned SHA-256 (also Authenticode on Windows). When Google replaces the package, install Chrome manually and retry. Optional viewer setup verifies and extracts the bundled Browserface ZIP. CI rebuilds it from pinned source and compares the bytes. Browser commands require no separate uv installation.

`plugins.entries.browsered.settings` accepts `name` (fallback: `agent`), `executable`, `user_data_dir`, `profile_directory` (fallback: `Default`), `extensions` (list), and `remote_access` (object: `public_url`, `port`). Each supplied key replaces the corresponding `browser.harness` key as a whole. Leave installer-managed paths in `browser.harness` unless you also update the host launcher. `browser.cdp_url` stays shared with Hermes.

Run from a complete repository checkout. Component scripts import `installer/lib.py` and copy their adjacent payloads; downloading one script alone is insufficient.

### Migration from Browser Harness 1.5.1

Treat the plugin ID change as a replacement. Pause browser jobs, finish active tabs and back up configuration, the profile registry and the complete managed Chrome data directory with Chrome closed. Keep the old plugin for rollback. Install Browsered inactive, then run `hermes plugins disable browser-harness` before enabling Browsered. Update scheduled skill names and old plugin paths. Never run both providers together.

Windows: reuse the same Hermes home and `Hermes Automation` directory. Run host setup only after confirming the registry points there. Installer-owned legacy policy is archived under `backups/browsered`; review any custom policy manually. Restart the consumer after switching. Verify the selected account before resuming jobs. To roll back, disable Browsered, restore the archived policy and saved configuration, re-enable the previous plugin with its original permissions and restart the consumer.

Linux (experimental, stock 1.5.1 systemd host, /root/.hermes): run `bash install-browser-linux.sh --migration-plan` before switching. Inventory jobs, services, keyrings and proxy flags. Stop dispatch, exit viewer sessions, take a host snapshot and ensure free space for a full offline copy. Keep the gateway stopped until verification. Switch the plugin IDs as above, then run `bash install-browser-linux.sh --migrate` from the installed checkout. This disables the old timer and share broker, stops the legacy target, copies the service home to a new UID, rewrites registered paths, runs host setup and checks Chrome/CDP. Existing destinations, mixed paths and custom drop-ins require manual review. Verify each account before resuming; external keyrings can require sign-in. Reconfigure optional remote access separately.

During the same maintenance window `bash install-browser-linux.sh --rollback-migration` restores the saved registry, config and old service state and quarantines the copy. A failed apply attempts this automatically. Keep the old home intact. Inspect the journal under `backups` after interruption. Restore plugin selection separately (config snapshot is after plugin switch). Package changes, installed files, service accounts and new units are not uninstalled. Do not roll back over subsequent edits or active jobs. Pilot on a disposable systemd host before fleet use.

### Linux host removal

Run `bash install-browser-linux.sh --uninstall-plan` as root to inspect the installed components, then `bash install-browser-linux.sh --uninstall` to stop and remove inventoried host files. The native Hermes plugin is managed separately. `/etc/hermes-browser/install.json` records installed file hashes, units and shared package versions. Changed payloads and untracked units require review. Chrome, profiles, shared packages, service accounts, proxy configuration and access secrets are retained. Run setup again to reinstall; repeat the optional remote stage if needed. Legacy migration moves recognized inactive service files and drop-ins into the rollback directory before host setup. Retain the backup until login and remote access are verified.

**Signing in from a messenger.** With tool overrides enabled Browsered disables `browser_vault` for the agent. Existing vault records are untouched. Never send passwords or verification codes in chat.

To sign in yourself, use the managed Chrome window locally or, if Remote Access is configured, request a temporary link in a private chat. Enter your credentials directly on the site. The agent pauses while you sign in and resumes after confirmation and link revocation. Manual sign-in does not require saving a login in Vault.

The repository is `browsered`; the plugin ID is `browsered`. Enable only one provider of `browser_exec`. If the installer resolves an older release, stop and check `plugin.yaml` before proceeding. Use the complete `main` checkout for the source installation. The existing `browser.harness` settings remain supported.

Linux:

```bash
cd ~/.hermes/plugins/browsered
sudo bash install-browser-linux.sh
```

Windows (PowerShell, from the plugin directory):

Run as your regular user. Setup checks standard Chrome paths and App Paths in the registry, verifies Google LLC Authenticode and reuses the installed browser with separate automation data. If missing on Windows x64, interactive setup offers the official system-wide Chrome MSI after terms acceptance. Only Windows Installer requests elevation. `--check-only` never installs Chrome. For unattended setup and other architectures, preinstall Chrome.

```powershell
python .\install-browser-windows.py
```

### Remote Access on Windows and Linux

The plugin prepares its bundled Browserface on demand. Browsered prefers Node.js 20+ from Hermes PM, then searches PATH. If neither works, it requests Node.js from Hermes PM. No npm, separate viewer installer or permanent broker is needed. Example Hermes config:

```yaml
browser:
  harness:
    remote_access:
      public_url: https://browser.example.com
```

Remove or clear `public_url` to disable new shares. The old `enabled` flag is ignored: remove any dormant URL before upgrading. Revoke active shares separately. Proxy `/access/*` unchanged, including WebSocket upgrades, to `127.0.0.1:6080` (optional `port` override). Preserve Host and Origin; disable path logging. Never expose CDP. Retire any legacy listener on that port before migration.

Profiles under one OS account share the listener. Give each independent Chrome a distinct loopback `browser.cdp_url` and `user_data_dir`. On Linux, port 9222 uses the primary systemd stack. For each additional Hermes profile set a unique port and a dedicated directory, for example:

```yaml
browser:
  cdp_url: http://127.0.0.1:9223
  harness:
    executable: /usr/bin/google-chrome-stable
    user_data_dir: /var/lib/hermes-browser/second
    profile_directory: Default
```

On first use Browsered starts a transient systemd service with its own Xvfb and Chrome under `hermes-browser`. Install the updated Linux host payload for independent idle cleanup. Keep the primary profile registry separate from these directories. These instances share an OS account; they are not a security boundary. Do not share a Chrome between owners: a viewer can switch tabs within its browser.

Use `remote_handoff()` last. In a new task call `revoke_remote(id)` then `resume_tab(id)`. Access lasts up to ten minutes, tab custody fifteen. Browserface is prepared from the updated plugin on the next share. Finish active shares before updating.

## Plugin lifecycle

Finish browser tasks and revoke temporary shares first. Run commands in the same Hermes profile. Restart any running gateway and use a fresh chat after each change.

### Update

For a branch-tracking Git install run `hermes plugins update browsered`. Review any new capability request. Check the installed revision with `git -C "<plugin-directory>" rev-parse HEAD`; the version string can stay unchanged. Verify the browser opens a page. Updating plugin files does not reinstall host services or Chrome.

### Disable and resume

Run `hermes plugins disable browsered`. New processes no longer load `browsered:operations`; the built-in browser and Vault handlers return where available. To resume, run `hermes plugins enable browsered --allow-tool-override`. Disabling leaves the installed files and managed profile in place. It does not revoke a live viewer link or reset shared browser settings.

### Remove

Disable first, then run `hermes plugins remove browsered`. Check that the plugin directory is gone. The managed Chrome profile contains sensitive site sessions; keep it private and outside the plugin directory. The profile registry, `browser.harness`, shared CDP settings, caches, toolset preferences and separately installed host services are outside plugin removal. Review `browser.cdp_url` before using the built-in browser: it may still point at the same profile. Reinstall and explicitly grant overrides again to reuse Browsered.

## Remote access

Browsered automation and the human viewer use the same managed Chrome. The plugin supplies temporary HTTPS links and OTP authentication; Browserface supplies the interactive page view. Credential intake and HTTPS provisioning are separate projects.

## Platform support

| Capability | Windows | Linux |
|---|---|---|
| Chrome through CDP | Yes | Yes |
| Persistent profiles and profile switching | Yes | Yes |
| Configured Chrome extensions | Yes | Yes |
| Task-owned tab cleanup | Yes | Yes |
| Temporary remote access | Opt-in | Yes |
| On-demand startup and idle shutdown | — | Yes |

## Limitations

- Only one managed profile can be active per node. Tasks requiring different profiles must not overlap.
- The Hermes Python environment needs `psutil` for managed listener verification. The plugin checks the listener PID, executable, debugging port, data root and profile directory before automation. The embedded runtime requires the verified endpoint supplied by the plugin. It does not discover, launch or update browsers independently.
- Tasks using the same profile have separate daemon and workspace keys derived from the full task ID and CDP endpoint. `BH_AGENT_WORKSPACE` selects the parent directory. Finish active tasks before upgrading; old workspace names are not migrated.
- Direct navigation, targeted attachment and timed handoff resumption wait for the site FIFO. On attached pages Browsered uses CDP Fetch for top-level documents. A redirect or page-driven navigation to a busy site is refused (`ERR_BLOCKED_BY_CLIENT`) before the destination request. Inspect the result; never replay a pending write. Do not override Fetch interception on managed sessions.
- This coordinates managed actions, not every network request. Subresources, embedded frames, unattended popups, detached tabs, raw target creation with a URL and manual browsing are outside the document gate. Prefer `new_tab(url)` to attach before navigating.
- After an execution timeout, daemon liveness does not establish the result of an action.
- The default Linux idle timeout is 60 minutes.
- Extensions are user-configured; none are bundled.

## Roadmap

Planned improvements; availability and scope may change.

- **Linux Browserface acceptance.** Exercise the full installation, OTP access and revocation path on a target node.
- **CAPTCHA and antibot workflows.** Evaluate supported automation, instruction-related limitations, and clear handoff to a human when manual verification is required.
- **Concurrent profiles.** Support multiple active browser profiles with memory-aware scheduling and account isolation, including on resource-constrained Linux hosts.
- **Windows access tools.** Bring Secret Intake to Windows.
- ~~**Unambiguous version identification.** Show the Browsered version in agent-facing descriptions and skills without mixing it with the bundled dependency's version.~~

## Credits and license

Uses Browser Use’s Browser Harness runtime, distributed under its upstream MIT license.

Hermes integration and host orchestration are MIT licensed. Third-party data and adapters retain their terms: [Public Suffix List](https://publicsuffix.org/list/) and `browsered/autoconsent.js` (MPL-2.0, see `browsered/autoconsent.LICENSE`), and the filtered [AdGuard Cookie Notices](https://github.com/AdguardTeam/AdguardFilters) index ([GPL-3.0](https://www.gnu.org/licenses/gpl-3.0.html), generated by `ci/update_cookie_index.py`).

The bundled browser implementation includes code from Browser Use Browser Harness, licensed under MIT:

```text
MIT License

Copyright (c) 2026 Browser Use

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## Cookie banners (experimental)

Only when blocked by a cookie banner, probe with `autoconsent()`. If `detected` and refusal is authorized, `autoconsent(reject=True)` attempts one direct refusal. For `notice` only when authorized to acknowledge cookie notices, use `autoconsent(reject=True, acknowledge=True)` once. Prefer refusal; never acknowledge unrelated dialogs. After `dismissed` verify the intended control again. On uncertainty inspect without replay. Skip sign-in, challenges and checkout. Selected top-document selectors from DuckDuckGo Autoconsent 19.4.0 (browsered/autoconsent.js, MPL-2.0); no full engine or multistep flows. The offline AdGuard Cookie Notices index (GPL-3.0, https://filters.adtidy.org/extension/chromium/filters/18.txt) supplies domain-specific CSS lookups only. Refresh with `python ci/update_cookie_index.py`.
