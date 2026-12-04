import os
from pathlib import Path
from dotenv import load_dotenv
import numpy as np
import sounddevice as sd
import soundfile as sf
import assemblyai as aai

from langchain.agents.middleware import FilesystemFileSearchMiddleware
from langchain.chat_models import init_chat_model
from langchain_core.messages import (
    HumanMessage,
    SystemMessage,
    ToolMessage
)
from langchain.tools import tool
from langchain_community.agent_toolkits import FileManagementToolkit
from langchain_community.tools import ShellTool
from langchain_tavily import TavilySearch

from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command, interrupt

from rich.console import Console
from rich.markup import escape
from rich.panel import Panel

# --------------------------------------------------
# ENVIRONMENT & API KEYS
# --------------------------------------------------

console = Console()
WORKDIR = Path.cwd().resolve()
CLAUDE_MD = WORKDIR / "CLAUDE.md"
MEMORY_MD = WORKDIR / "MEMORY.md"

os.chdir(WORKDIR)
load_dotenv()

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
ASSEMBLYAI_API_KEY = os.getenv("ASSEMBLYAI_API_KEY")

if not GOOGLE_API_KEY:
    raise ValueError("Google Gemini API key is missing.")

if ASSEMBLYAI_API_KEY:
    aai.settings.api_key = ASSEMBLYAI_API_KEY

# --------------------------------------------------
# VOICE RECORDING & TRANSCRIPTION
# --------------------------------------------------

def record_voice():
    chunks = []
    def save_chunk(indata, frames, time, status):
        chunks.append(indata.copy())
    
    try:
        with sd.InputStream(samplerate=16000, channels=1, callback=save_chunk):
            console.input("\n[bold red]🔴 Recording... Press Enter to stop.[/] ")
    except Exception as e:
        console.print(f"[bold red]Audio recording error: {e}[/]")
        return None

    if not chunks:
        return None

    audio_data = np.concatenate(chunks)
    audio_path = WORKDIR / "voice.wav"
    sf.write(audio_path, audio_data, 16000)
    return str(audio_path)

def speech_to_text(audio_path):
    if not ASSEMBLYAI_API_KEY:
        console.print("[bold red]AssemblyAI API key is missing. Cannot transcribe voice.[/]")
        return ""
    try:
        console.print("[cyan]Transcribing audio...[/]")
        transcriber = aai.Transcriber()
        transcript = transcriber.transcribe(audio_path)
        if transcript.status == aai.TranscriptStatus.error:
            console.print(f"[bold red]Transcription error: {transcript.error}[/]")
            return ""
        return transcript.text
    except Exception as e:
        console.print(f"[bold red]Transcription failed: {e}[/]")
        return ""

# --------------------------------------------------
# MODEL
# --------------------------------------------------

model = init_chat_model(
    "google_genai:gemini-3.5-flash-lite",
    api_key=GOOGLE_API_KEY
)

# --------------------------------------------------
# FILE TOOLS
# --------------------------------------------------

read_file, write_file = FileManagementToolkit(
    root_dir=str(WORKDIR),
    selected_tools=["read_file", "write_file"]
).get_tools()

glob_search, grep_search = FilesystemFileSearchMiddleware(
    root_path=str(WORKDIR)
).tools

@tool
def edit_file(file_path: str, old_text: str, new_text: str) -> str:
    """Replace old_text with new_text in a file. old_text must appear exactly once."""
    p = (WORKDIR / file_path).resolve()
    if not p.is_relative_to(WORKDIR):
        return f"Error: {file_path} is outside the workspace."
    if not p.is_file():
        return f"Error: {file_path} does not exist."
    content = p.read_text(encoding="utf-8")
    count = content.count(old_text)
    if count != 1:
        return f"Error: old_text found {count} times in {file_path}; it must appear exactly once."
    p.write_text(content.replace(old_text, new_text), encoding="utf-8")
    return f"Updated {file_path}."

# --------------------------------------------------
# SHELL AND WEB SEARCH
# --------------------------------------------------

shell = ShellTool()
web_search = TavilySearch(max_results=5, tavily_api_key=TAVILY_API_KEY) if TAVILY_API_KEY else None

# --------------------------------------------------
# MEMORY TOOL
# --------------------------------------------------

@tool
def save_memory(note: str) -> str:
    """Save a short note for future conversations."""
    with MEMORY_MD.open("a", encoding="utf-8") as f:
        f.write(f"- {note.strip()}\n")
    return "Saved 1 memory."

# --------------------------------------------------
# REGISTER ALL TOOLS
# --------------------------------------------------

TOOLS = [
    read_file,
    write_file,
    glob_search,
    grep_search,
    edit_file,
    shell,
    save_memory
]

if web_search is not None:
    TOOLS.append(web_search)

console.print("[green]Registered tools:[/]")
for t in TOOLS:
    console.print(f"  [cyan]• {t.name}[/]")

tool_node = ToolNode(TOOLS, handle_tool_errors=True)

def tools(state: MessagesState):
    return tool_node.invoke(state)

# --------------------------------------------------
# PERMISSION MANAGEMENT
# --------------------------------------------------

RISKY_TOOL_NAMES = {
    "write_file",
    "edit_file",
    "terminal",
    "shell",
    "tavily_search",
    "web_search",
    "save_memory"
}

NEEDS_PERMISSION = {t.name for t in TOOLS if t.name in RISKY_TOOL_NAMES}
ALLOWED_THIS_SESSION = set()

def permission_key(call):
    tool_name = call["name"]
    if tool_name in {"terminal", "shell"}:
        return (tool_name, str(call["args"].get("commands")))
    return (tool_name, None)

def needs_asking(call):
    return (
        call["name"] in NEEDS_PERMISSION
        and permission_key(call) not in ALLOWED_THIS_SESSION
    )

# --------------------------------------------------
# SYSTEM PROMPT
# --------------------------------------------------

def system_prompt() -> SystemMessage:
    rules = CLAUDE_MD.read_text(encoding="utf-8") if CLAUDE_MD.exists() else "No project rules yet."
    notes = MEMORY_MD.read_text(encoding="utf-8") if MEMORY_MD.exists() else "No agent memories yet."

    return SystemMessage(content=f"""
You are a coding agent similar to Claude Code.
You work inside this workspace: {WORKDIR}

TOOLS:
- read_file: Read files.
- write_file: Create or overwrite files.
- edit_file: Modify existing files.
- glob_search: Search files by pattern.
- grep_search: Search file contents.
- shell: Execute terminal commands.
- web_search: Search the internet.
- save_memory: Save useful user preferences and corrections.

RULES:
1. Always inspect existing code before modifying it.
2. Explain what you are going to change.
3. Never claim that a file was modified unless the tool confirms it.
4. Use Python 3.
5. Keep functions short and readable.
6. Remove the leading "/" from paths returned by glob_search and grep_search before using file tools.
7. Save useful user preferences and corrections using save_memory.
8. Do not save information already present in the code or CLAUDE.md.
9. Do not execute destructive commands without explicit approval.
10. Respect the project instructions below.

PROJECT RULES:
{rules}

AGENT MEMORY:
{notes}
""")

def agent(state: MessagesState):
    response = model.bind_tools(TOOLS).invoke([system_prompt()] + state["messages"])
    return {"messages": [response]}

def route(state: MessagesState):
    calls = state["messages"][-1].tool_calls
    if not calls:
        return END
    if any(needs_asking(call) for call in calls):
        return "human_review"
    return "tools"

def human_review(state: MessagesState):
    calls = state["messages"][-1].tool_calls
    risky_calls = [call for call in calls if needs_asking(call)]
    answer = interrupt([{"tool": call["name"], "args": call["args"]} for call in risky_calls])

    if answer == "no":
        return {
            "messages": [
                ToolMessage(content="User denied permission. No tools in this batch were executed.", tool_call_id=call["id"])
                for call in calls
            ]
        }
    if answer == "always":
        ALLOWED_THIS_SESSION.update(permission_key(call) for call in risky_calls)
    return {}

def after_review(state: MessagesState):
    if state["messages"][-1].type == "tool":
        return "agent"
    return "tools"

builder = StateGraph(MessagesState)
builder.add_node("agent", agent)
builder.add_node("human_review", human_review)
builder.add_node("tools", tools)

builder.add_edge(START, "agent")
builder.add_conditional_edges("agent", route, ["human_review", "tools", END])
builder.add_conditional_edges("human_review", after_review, ["tools", "agent"])
builder.add_edge("tools", "agent")

checkpointer = InMemorySaver()
claude_code = builder.compile(checkpointer=checkpointer)

# --------------------------------------------------
# DISPLAY MESSAGES & PERMISSIONS
# --------------------------------------------------

def show_messages(messages, already_shown):
    for m in messages[already_shown:]:
        if m.type == "ai":
            if m.text:
                console.print(f"\n⚪ {escape(m.text)}")
            for call in m.tool_calls:
                console.print(f"\n🟢 [bold]{call['name']}[/] {escape(str(call['args']))}")
        elif m.type == "tool":
            first_line = str(m.content).split("\n")[0]
            console.print(f"   [grey50]{escape(first_line)}[/]")
    return len(messages)

def ask_permission(calls):
    text = "\n\n".join(f"[bold cyan]{c['tool']}[/]\n{escape(str(c['args']))}" for c in calls)
    console.print(
        Panel(
            f"{text}\n\n[bold yellow]Do you want to proceed?[/]\n\n"
            "[green]1.[/] Yes\n[green]2.[/] Yes, and don't ask again\n[red]3.[/] No",
            title="[bold]Permission Required[/]",
            border_style="yellow"
        )
    )
    while True:
        choice = console.input("\n[bold cyan]Choose 1, 2, or 3: [/]").strip()
        if choice == "1":
            return "yes"
        elif choice == "2":
            return "always"
        elif choice == "3":
            return "no"
        else:
            console.print("[red]Invalid choice. Please enter 1, 2, or 3.[/]")

# --------------------------------------------------
# MAIN CHAT FUNCTION
# --------------------------------------------------

def chat():
    console.print(
        Panel.fit(
            "[bold green]Welcome to Your Claude Code Agent with Voice Support![/]\n"
            "Powered by Gemini + LangGraph + AssemblyAI\n\n"
            "Type your prompt or type [bold cyan]/voice[/] to record audio.\n"
            "Type [bold yellow]/exit[/] to quit.",
            border_style="green"
        )
    )

    config = {"configurable": {"thread_id": "1"}}
    shown = 0

    while True:
        try:
            task = console.input("\n[bold cyan]You > [/]").strip()

            if task.lower() == "/exit":
                console.print("[yellow]Goodbye![/]")
                break

            if task.lower() == "/voice":
                audio_path = record_voice()
                if not audio_path:
                    continue
                task = speech_to_text(audio_path)
                console.print(f"\n[bold green]🗣️ Transcribed:[/] {task}")
                if not task.strip():
                    console.print("[yellow]No speech detected or transcription was empty.[/]")
                    continue

            if not task:
                continue

            # Send user request to agent
            result = claude_code.invoke(
                {"messages": [HumanMessage(content=task)]},
                config
            )

            # Handle permission interruptions
            while "__interrupt__" in result:
                interrupted_calls = result["__interrupt__"][0].value
                answer = ask_permission(interrupted_calls)
                result = claude_code.invoke(Command(resume=answer), config)

            shown = show_messages(result["messages"], shown)

        except KeyboardInterrupt:
            console.print("\n[yellow]Agent stopped by user.[/]")
            break
        except Exception as e:
            console.print(f"\n[bold red]Error:[/] {escape(str(e))}")

if __name__ == "__main__":
    chat()
