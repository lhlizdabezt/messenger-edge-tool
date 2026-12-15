# Messenger Edge Tool 1.2.0

- Check the conversation address before reading the thread and again before sending. Stop if the editor text differs from the approved reply.
- Ask for approval before transmitting reviewed context to a model provider. Reject redirects and URLs containing embedded credentials.
- Keep conversation monitoring local. Leave longer replies and appended drafts for manual review in Edge.
- Install the pinned Playwright dependency in a project environment and check it before launching.

All 16 offline tests passed with simulated data. The release does not include a browser session, contact list, or API key. Live delivery and third-party model responses were outside the test run.
