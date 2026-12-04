import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4


DEFAULT_SETTINGS = {
    "microphone": None,
    "record_seconds": 10,
    "input_gain": 1.0,
    "tts_enabled": False,
    "read_only": False,
}


def capture_audio(recorder, waiter, duration, sample_rate, device=None):
    audio = recorder(
        int(duration * sample_rate),
        samplerate=sample_rate,
        channels=1,
        dtype="float32",
        device=device,
    )
    waiter()
    return audio


def transcribe_audio(audio_path, transcriber, error_status):
    if not audio_path:
        return ""
    transcript = transcriber(audio_path)
    if transcript.status == error_status:
        raise RuntimeError(
            transcript.error or "Transcription service returned an error."
        )
    return transcript.text or ""


def collect_stream(chunks, emit_text):
    response = None
    for chunk in chunks:
        response = chunk if response is None else response + chunk
        if chunk.text:
            emit_text(chunk.text)
    if response is None:
        raise RuntimeError("The model returned no response.")
    return response


class ChatStore:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS sessions (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL REFERENCES sessions(id)
                        ON DELETE CASCADE,
                    role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                """
            )

    @contextmanager
    def _connect(self):
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    @staticmethod
    def _now():
        return datetime.now(timezone.utc).isoformat()

    def create_session(self, title="New chat"):
        session_id = uuid4().hex
        now = self._now()
        with self._connect() as connection:
            connection.execute(
                "INSERT INTO sessions (id, title, created_at, updated_at) "
                "VALUES (?, ?, ?, ?)",
                (session_id, title, now, now),
            )
        return session_id

    def list_sessions(self):
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT id, title, created_at, updated_at "
                "FROM sessions ORDER BY updated_at DESC"
            ).fetchall()
        return [dict(row) for row in rows]

    def resolve_session(self, reference):
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT id FROM sessions WHERE id = ? OR id LIKE ?",
                (reference, f"{reference}%"),
            ).fetchall()
        if not rows:
            raise ValueError(f"No session matches '{reference}'.")
        if len(rows) > 1:
            raise ValueError(f"Session id '{reference}' is ambiguous.")
        return rows[0]["id"]

    def load_messages(self, session_id):
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT role, content FROM messages "
                "WHERE session_id = ? ORDER BY id",
                (session_id,),
            ).fetchall()
        return [(row["role"], row["content"]) for row in rows]

    def save_message(self, session_id, role, content):
        if role not in {"user", "assistant"}:
            raise ValueError("Message role must be 'user' or 'assistant'.")
        now = self._now()
        with self._connect() as connection:
            connection.execute(
                "INSERT INTO messages (session_id, role, content, created_at) "
                "VALUES (?, ?, ?, ?)",
                (session_id, role, content, now),
            )
            if role == "user":
                title = content.strip().replace("\n", " ")[:60] or "New chat"
                connection.execute(
                    "UPDATE sessions SET title = ?, updated_at = ? "
                    "WHERE id = ? AND title = 'New chat'",
                    (title, now, session_id),
                )
            else:
                connection.execute(
                    "UPDATE sessions SET updated_at = ? WHERE id = ?",
                    (now, session_id),
                )

    def clear_session(self, session_id):
        now = self._now()
        with self._connect() as connection:
            connection.execute(
                "DELETE FROM messages WHERE session_id = ?",
                (session_id,),
            )
            connection.execute(
                "UPDATE sessions SET title = 'New chat', updated_at = ? "
                "WHERE id = ?",
                (now, session_id),
            )


def load_settings(path):
    settings_path = Path(path)
    if not settings_path.exists():
        return DEFAULT_SETTINGS.copy()
    with settings_path.open("r", encoding="utf-8") as settings_file:
        loaded = json.load(settings_file)
    if not isinstance(loaded, dict):
        raise ValueError("Settings file must contain a JSON object.")
    settings = DEFAULT_SETTINGS.copy()
    settings.update(loaded)
    return settings


def save_settings(path, settings):
    settings_path = Path(path)
    settings_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = settings_path.with_suffix(settings_path.suffix + ".tmp")
    with temporary_path.open("w", encoding="utf-8") as settings_file:
        json.dump(settings, settings_file, indent=2)
        settings_file.write("\n")
    temporary_path.replace(settings_path)


def list_memories(path):
    memory_path = Path(path)
    if not memory_path.exists():
        return []
    return [
        line[2:].strip()
        for line in memory_path.read_text(encoding="utf-8").splitlines()
        if line.startswith("- ") and line[2:].strip()
    ]


def write_memories(path, memories):
    memory_path = Path(path)
    memory_path.parent.mkdir(parents=True, exist_ok=True)
    content = "# Project Memory\n\n"
    if memories:
        content += "".join(f"- {memory.strip()}\n" for memory in memories)
    memory_path.write_text(content, encoding="utf-8")


def add_memory(path, note):
    note = note.strip()
    if not note:
        raise ValueError("Memory note cannot be empty.")
    memories = list_memories(path)
    memories.append(note)
    write_memories(path, memories)


def edit_memory(path, index, note):
    note = note.strip()
    if not note:
        raise ValueError("Memory note cannot be empty.")
    memories = list_memories(path)
    if index < 1 or index > len(memories):
        raise IndexError("Memory number is out of range.")
    memories[index - 1] = note
    write_memories(path, memories)


def delete_memory(path, index):
    memories = list_memories(path)
    if index < 1 or index > len(memories):
        raise IndexError("Memory number is out of range.")
    del memories[index - 1]
    write_memories(path, memories)
