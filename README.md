# Messenger Edge Tool

A Windows desktop app for reviewing a single Messenger conversation and composing a reply. You can write the reply yourself or request a draft from a model provider you choose. The app checks the open thread again before it presses Enter.

![Choose a chat, edit the draft, and confirm the recipient](assets/messenger-edge-motion.svg)

## Install on Windows

Install Microsoft Edge and Python 3.10 or later with Tkinter. Extract the [source archive](https://github.com/lhlizdabezt/messenger-edge-tool/releases/latest), open PowerShell in its top folder, and run the following commands.

```powershell
.\setup.ps1
.\run.bat
```

Setup creates a local virtual environment, installs the Playwright version in [requirements.txt](requirements.txt), and checks the installed packages. On later launches, open `run.bat`.

## Review a conversation

1. Enter a Messenger thread link or ID in **Thread URL or ID**. Choose **Open chat** and sign in manually in the separate Edge window. Check the person's name and the address bar. **Save contact** stores an entry on this computer.
2. Write a reply. **Insert draft** puts the text in the Messenger editor for inspection. You can finish editing in Edge.
3. To send a short reply through the app, choose **Review and send**. Check the recipient and every line of the message before confirming. The dialog defaults to **No**. Send appended drafts and messages longer than 500 characters manually in Edge.
4. Check Messenger for the delivery status. A request to send does not establish delivery.

## Optional model assistance

Enter a trusted HTTPS base URL, API key, and model for a provider that supports Chat Completions. The client adds `/chat/completions` to the base URL. Enter a goal alone or choose **Read chat** to inspect up to 30 lines of visible context. Remove private details and anything you lack permission to share. Choose **Request draft** and review the destination before approving the request.

The provider receives the API key, selected model, tone, goal, and reviewed context. Its data retention terms apply. **Watch locally** detects changes and prompts you to read the conversation again. It does not call a model or send a reply. Keep `edge_profile/`, `contacts.json`, and any credentials private. The Edge profile can contain active sessions.

## Troubleshooting

**Why did the recipient check fail?** A redirect or a manually selected chat may have changed the open thread. Copy its address, verify the person, and reopen the intended conversation.

**Why did the editor check fail?** Messenger may have changed the text or its editor. Inspect the current draft and the thread before retrying to avoid sending a duplicate.

## Offline tests

Run `.\.venv\Scripts\python.exe -m unittest discover -s tests -v`. The tests use simulated inputs and do not sign in to a real account. See the [release notes](RELEASE_NOTES.md) for the scope of verification.
