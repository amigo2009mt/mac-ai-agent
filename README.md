# Mac AI Agent — v0.1

A local-first macOS AI agent with:
- natural-language commands
- app launching
- file operations
- shell commands
- browser opening
- screenshots
- explicit approval for risky actions
- persistent conversation memory
- tool loop architecture

## Requirements
- macOS 13+
- Python 3.11+
- An AI provider API key (or adapt `agent.py` to a local model)
- Accessibility permission for Terminal/your Python app if you later add mouse/keyboard automation.

## Setup
```bash
cd mac_ai_agent
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Put your API key in `.env`, then:
```bash
python3 app.py
```

## Safety
The agent does NOT silently perform destructive shell commands. Risky operations require a visible confirmation.
For maximum control, keep the allowlist in `tools.py` narrow and expand it deliberately.

## Next upgrades
1. Native Swift menu-bar UI.
2. AppleScript/JXA app control.
3. Browser automation with Playwright.
4. Voice input/output.
5. Local model fallback.
6. Scheduled/background jobs.
7. Screen/GUI computer-use loop with approval gates.


## Voice Mode

Run:
```bash
chmod +x run_voice.command
./run_voice.command
```

Or:
```bash
source .venv/bin/activate
python3 voice_app.py
```

The agent records up to 8 seconds, transcribes the speech, runs the same
Mac tools/agent loop, then speaks the answer using macOS `say`.

### macOS permissions
The first time, macOS may ask for Microphone permission. Allow Terminal
(or the application you use to launch the agent).

For mouse/keyboard/screen automation later, grant Accessibility and Screen
Recording permissions to the application that runs the agent.

### Important
The current voice mode is push-to-listen (press Enter), intentionally.
A later always-listening wake-word mode can be added without changing the
agent/tool architecture.

## Known issue
`tools.py` line 161 (right click) has a syntax error on Python versions before 3.12 and needs fixing before the first run.
