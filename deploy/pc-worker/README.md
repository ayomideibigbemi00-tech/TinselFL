# The content worker on your PC, overnight

Your PC writes the topics waiting in the queue (other subjects as well as
Maths) at night, using the same open models through Ollama. It uses none of
the Cloudflare allowance, so GitHub's runs on Cloudflare keep going during
the day as well. Both take topics from the same queue, and a topic is only
ever given to one of them.

What it needs: Windows, 32 GB of RAM, about 35 GB of free disk space, the PC
plugged in and left on (locked is fine) with you signed in.

## Once: install

1. Install **Python 3.12** from python.org (tick "Add python.exe to PATH"),
   **Git for Windows** (git-scm.com) and **Ollama** (ollama.com).
2. Open **PowerShell** and run, one line at a time:

   ```powershell
   cd $HOME
   git clone https://github.com/ayomideibigbemi00-tech/TinselFL.git
   cd TinselFL
   py -3.12 -m venv .venv
   .venv\Scripts\python -m pip install -e .
   ollama pull gemma4:26b
   ollama pull gpt-oss:20b
   setx OLLAMA_MAX_LOADED_MODELS 1
   ```

   The two models are about 17 GB and 13 GB. `OLLAMA_MAX_LOADED_MODELS 1`
   keeps only one model in memory at a time, because both together would
   nearly fill 32 GB. After `setx`, quit Ollama from the tray (the icon by
   the clock) and open it again from the Start menu.
3. Check that the models answer (the first answer can take a minute while
   the model loads):

   ```powershell
   .venv\Scripts\python -m tools.generate ping --runner ollama
   ```

4. Copy `deploy\pc-worker\worker.env.example` to `deploy\pc-worker\worker.env`
   and fill in `TINSEL_WORKER_TOKEN`: the same value as in
   `deploy/pythonanywhere.env` on PythonAnywhere. This file stays on your
   PC; Git never uploads it.

## First night: measure this PC's speed

```powershell
powershell -ExecutionPolicy Bypass -File deploy\pc-worker\run-overnight.ps1 -Trial 3
```

This writes one JSS1 English topic on your PC without touching the live
site, and says how long each step took. In the morning, send the two files
in `build\generated\schemes\` (`jss1-english-studies-03.toml` and its
`.report.md`) to the Tinsel project so they can be checked.

## Every night after that

```powershell
powershell -ExecutionPolicy Bypass -File deploy\pc-worker\install-schedule.ps1
```

This starts the worker every night at 23:00. It takes no new topics after
06:30; one it has already started is finished first. Other times:
`... install-schedule.ps1 -Start 22:00 -Until 07:00`. To stop it:
`... install-schedule.ps1 -Remove`.

To run it once now instead: `powershell -ExecutionPolicy Bypass -File
deploy\pc-worker\run-overnight.ps1` (add `-Until 07:00` for another stop time).

Each run first updates the code (`git pull`), keeps the PC awake while it
works (the screen can still turn off), and writes a log to
`deploy\pc-worker\logs\`. Logs hold counts only, never your token.

**Sleep.** If the PC goes to sleep before 23:00, Windows wakes it only
when wake timers are allowed: Control Panel > Power Options > Change plan
settings > Change advanced power settings > Sleep > Allow wake timers >
Enable. Or set Sleep to "Never" while plugged in.

## When something goes wrong

- **Ollama is not running**: the script starts it. If models still cannot
  be reached, each topic goes back to the queue (no attempt is used up) and
  the worker tries again 15 minutes later.
- **No internet**: the worker waits and tries again every 15 minutes.
- **Nothing in the queue**: same; it checks every 15 minutes until 06:30.
- **The PC was switched off mid-topic**: the server puts that topic back in
  the queue after 3 hours.
