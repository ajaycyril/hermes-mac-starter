# Stop, restore, remove

- Stop foreground Hermes with its native exit command; stop the foreground Splash terminal with Ctrl+C. This starter installs no launch agent, cron job or daemon.
- `scripts/configure.py --apply` copies the existing selected profile config into `HermesLab/backups/TIMESTAMP/PROFILE/config.yaml` before native edits. Stop the selected profile before restoring that file. Authentication files are not backed up or modified by the overlay tool.
- Keep models, vault and memory data when rolling back code. A Hindsight database created separately needs its own backup and shutdown process.
- A scoped `caffeinate -i -w PID` ends when that native Hermes process exits. Do not use a guessed PID. Display sleep is still allowed; this does not guarantee operation with a closed lid.
- To remove the lab, stop its processes, back up your vault/memory, then move the exact `HermesLab` folder to Trash in Finder. No recursive deletion command is supplied. If you reused an existing model cache, retain it.
- If the official upstream installer added shell shortcuts, remove only shortcuts you verified point to the removed installation. This repository does not edit your shell profile or install global Python/npm dependencies.
- Review macOS Accessibility/Screen Recording permissions separately if you uninstall computer use. Do not bypass macOS security protections.
