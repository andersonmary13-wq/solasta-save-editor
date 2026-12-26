# Contributing

## Report a problem

Tell us which editor version you used, whether you opened the browser or desktop app, and which operating system and game version you run. For web issues, include the browser and version. Mention the campaign, DLC, mods and any difficulty setting that affects the result.

Give the shortest sequence of edits that reproduces the problem. What did you expect? What did the editor show? Did the game load the copy? Explain whether the result persisted after another save and reload or changed later in the campaign.

Keep personal saves, screenshots with private information and proprietary game assets out of public issues. Follow [Security](SECURITY.md) for suspected vulnerabilities.

## Change the code

Keep translated labels separate from serialized names and GUIDs. Document the source of new identifiers and use a synthetic example whenever possible. For browser edits, keep save processing in the worker and add any required runtime files to the explicit list in [the site builder](tools/build.mjs).

Run the relevant [tests](TESTING.md). If you use a real save for local checks, work on a copy and keep it outside the repository. Explain what the tests verified, what you observed in Solasta and what still needs a game check. Be specific about level-up choices, spell preparation and quest events that can occur after a successful export.
