import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from assistant_features import (
    ChatStore,
    add_memory,
    capture_audio,
    collect_stream,
    delete_memory,
    edit_memory,
    list_memories,
    load_settings,
    save_settings,
    transcribe_audio,
)


class AssistantFeatureTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_chat_sessions_persist_and_clear_messages(self):
        database_path = self.root / "sessions.sqlite3"
        store = ChatStore(database_path)
        session_id = store.create_session()
        store.save_message(session_id, "user", "Hello")
        store.save_message(session_id, "assistant", "Hi there")

        restored_store = ChatStore(database_path)
        self.assertEqual(
            restored_store.load_messages(session_id),
            [("user", "Hello"), ("assistant", "Hi there")],
        )
        self.assertEqual(restored_store.list_sessions()[0]["title"], "Hello")

        restored_store.clear_session(session_id)
        self.assertEqual(restored_store.load_messages(session_id), [])

    def test_streaming_emits_text_and_aggregates_response(self):
        class Chunk:
            def __init__(self, text):
                self.text = text

            def __add__(self, other):
                return Chunk(self.text + other.text)

        emitted = []
        response = collect_stream(
            [Chunk("Hello"), Chunk(" there")],
            emitted.append,
        )

        self.assertEqual(emitted, ["Hello", " there"])
        self.assertEqual(response.text, "Hello there")

    def test_session_can_be_loaded_by_displayed_id_prefix(self):
        store = ChatStore(self.root / "sessions.sqlite3")
        session_id = store.create_session()

        self.assertEqual(store.resolve_session(session_id[:8]), session_id)

    def test_audio_capture_uses_selected_duration_device_and_rate(self):
        recorder = Mock(return_value="audio-buffer")
        waiter = Mock()

        audio = capture_audio(recorder, waiter, 4, 16000, 2)

        self.assertEqual(audio, "audio-buffer")
        recorder.assert_called_once_with(
            64000,
            samplerate=16000,
            channels=1,
            dtype="float32",
            device=2,
        )
        waiter.assert_called_once_with()

    def test_transcription_skips_empty_path(self):
        transcriber = Mock()

        self.assertEqual(transcribe_audio(None, transcriber, "error"), "")
        transcriber.assert_not_called()

    def test_transcription_returns_text_and_surfaces_service_errors(self):
        success = Mock(status="completed", text="Recognized words", error=None)
        error = Mock(status="error", text=None, error="Bad audio")
        transcriber = Mock(side_effect=[success, error])

        self.assertEqual(
            transcribe_audio("voice.wav", transcriber, "error"),
            "Recognized words",
        )
        with self.assertRaisesRegex(RuntimeError, "Bad audio"):
            transcribe_audio("voice.wav", transcriber, "error")

    def test_settings_round_trip(self):
        path = self.root / "settings.json"
        settings = load_settings(path)
        settings["record_seconds"] = 12
        save_settings(path, settings)

        self.assertEqual(load_settings(path)["record_seconds"], 12)

    def test_memory_add_edit_and_delete(self):
        path = self.root / "MEMORY.md"
        add_memory(path, "First note")
        add_memory(path, "Second note")
        edit_memory(path, 1, "Updated note")

        self.assertEqual(
            list_memories(path),
            ["Updated note", "Second note"],
        )

        delete_memory(path, 2)
        self.assertEqual(list_memories(path), ["Updated note"])


if __name__ == "__main__":
    unittest.main()
