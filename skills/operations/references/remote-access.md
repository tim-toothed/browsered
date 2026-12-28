# Temporary browser control on Windows and Linux

Use `print(remote_handoff())` last for an authorized remote handoff. The viewer can access all tabs in this Chrome. Anyone with the link and OTP can use them; confirm the audience is trusted before sharing. Keep the handoff ID internal. Never observe manual input. If sharing fails, do not reopen the URL or switch profiles. For a local handoff use `print(handoff_tab(900))` instead.

When the user finishes or cancels, start a new task, confirm `revoke_remote(handoff_id)` for remote access, then `resume_tab(handoff_id)`. Verify only nonsecret state. Viewer access lasts up to ten minutes, tab custody fifteen. An empty public_url disables new shares. Never accept secrets in chat.

## Reply format (Windows and Linux)

Reply in the original chat and thread unless asked otherwise. Use the user's language, exact HTTPS link, OTP with leading zeros and expiry with time zone.

```text
🌐 [Открыть браузер](ACCESS_URL)
Одноразовый код: `OTP`
Доступ действителен до EXPIRY.
Когда закончите, напишите мне, чтобы я закрыл доступ.
```
