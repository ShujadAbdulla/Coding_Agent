# Voice Coding Assistant

A Python coding assistant that accepts typed or spoken requests, sends them to
Gemini, and can use workspace tools to search and modify files. It uses
AssemblyAI for speech transcription and LangGraph to run the agent and request
approval for sensitive tool calls.

## What it can do

- Record speech, transcribe it, and let you send, edit, or cancel the transcript
  before it reaches the agent.
- Stream the assistant's text response as Gemini generates it.
- Optionally read responses aloud using local text-to-speech.
- Read and search workspace files; write or edit files; run shell tools; and
  search the web when a Tavily key is configured.
- Ask for approval before sensitive tools run. Read-only mode disables file
  writes, edits, shell commands, and memory writes.
- Save chat sessions and restore them after restarting the app.
- Save settings such as microphone, recording duration, gain, text-to-speech,
  and read-only mode.
- View, add, edit, and delete notes in `MEMORY.md`.

## Setup

Use Python 3 and install the dependencies:

```powershell
python -m pip install -r requirements.txt
```

Create a `.env` file next to `single_cell_working.py`:

```text
GOOGLE_API_KEY=your_gemini_api_key
ASSEMBLYAI_API_KEY=your_assemblyai_api_key
TAVILY_API_KEY=your_tavily_api_key
```

`GOOGLE_API_KEY` is required. `ASSEMBLYAI_API_KEY` is required for voice
transcription. `TAVILY_API_KEY` is optional and enables web search. Keep `.env`
private; do not share or commit API keys.

Start the app:

```powershell
python single_cell_working.py
```

## Commands

| Command | Description |
| --- | --- |
| `/help` | Show available commands. |
| `/voice` | Record for the configured duration, transcribe, then review the transcript. Press Enter to send, `e` to edit, or `c` to cancel. |
| `/mic list` | List available input microphones. |
| `/mic <id>` | Select a microphone by its listed device ID. |
| `/mic default` | Use the system's default microphone. |
| `/duration <seconds>` | Set recording length from 1 to 120 seconds. Default: 10 seconds. Press Ctrl+C while recording to cancel. |
| `/gain <value>` | Adjust recording gain from `0.1` to `3.0`. |
| `/tts on` or `/tts off` | Enable or disable spoken responses. Off by default. |
| `/readonly on`, `/readonly off`, `/readonly status` | Control or check read-only mode. |
| `/status` | Show model, API-key presence, audio, TTS, and safety-mode status. Keys themselves are never displayed. |
| `/new [title]` | Start a new saved chat session. |
| `/sessions` | List saved chat sessions and their short IDs. |
| `/load <id>` | Resume a session using its displayed ID or a unique prefix. |
| `/clear` | Clear messages in the current session. |
| `/memory list` | List saved memory notes. `/memory` by itself does the same. |
| `/memory add <text>` | Add a memory note. |
| `/memory edit <number> <text>` | Replace a note by its displayed number. |
| `/memory delete <number>` | Delete a note by its displayed number. |
| `/exit` | Quit the app. |

## Files and saved data

The app uses the folder containing `single_cell_working.py` as its workspace.
It reads project instructions from `CLAUDE.md` and memory notes from
`MEMORY.md`. It creates these data files there as needed:

- `assistant_sessions.sqlite3` — saved sessions and text messages.
- `assistant_settings.json` — user settings.
- `voice.wav` — the most recent recording; each new recording replaces it.

## Notes

- Audio is recorded at 16 kHz when the selected microphone supports it;
  otherwise the microphone's default sample rate is used and written to the
  WAV file.
- Read-only mode is a tool restriction: it blocks the assistant's file-writing,
  file-editing, shell, and memory-writing tools. Sensitive tools otherwise
  require approval.
- TTS uses the local `pyttsx3` engine and the voices installed on your system.
