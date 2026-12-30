import tempfile
import unittest
from pathlib import Path

from src.core.database import Recording, Summary, Transcript, TranscriptSegment
from src.export import export_transcript


class TranscriptExportTest(unittest.TestCase):
    def setUp(self):
        self.recording = Recording(id=1, title="План", audio_path="meeting.wav")
        self.transcript = Transcript(id=2, recording_id=1, full_text="План на пятницу")

    def export(self, format_type, segments=(), summary=None):
        with tempfile.TemporaryDirectory() as directory:
            path = export_transcript(
                self.recording,
                self.transcript,
                list(segments),
                summary,
                format_type,
                Path(directory),
            )
            return path.read_text(encoding="utf-8")

    def test_txt_groups_consecutive_segments_by_display_name(self):
        segments = [
            TranscriptSegment(
                transcript_id=2, speaker="S1", speaker_name="Анна",
                start_time=59, end_time=61, text="Начнём.",
            ),
            TranscriptSegment(
                transcript_id=2, speaker="S3", speaker_name="Анна",
                start_time=61, end_time=62, text="Кто готов?",
            ),
            TranscriptSegment(
                transcript_id=2, speaker="S2",
                start_time=62, end_time=64, text="Я.",
            ),
        ]

        text = self.export("txt", segments)

        self.assertIn("[Анна]\n  [0:59] Начнём.\n  [1:01] Кто готов?", text)
        self.assertIn("[S2]\n  [1:02] Я.", text)
        self.assertNotIn("[S1]", text)
        self.assertNotIn("[S3]", text)
        self.assertNotIn(self.transcript.full_text, text)

    def test_markdown_summary_uses_lists_and_task_boxes(self):
        summary = Summary(
            recording_id=1,
            summary="Проверка макета",
            key_points=["Вариант A", "Вариант B"],
            decisions=["Выбрать B"],
            action_items=["Отправить plan_B"],
        )

        text = self.export("md", summary=summary)

        self.assertIn("## Краткое содержание\n\nПроверка макета", text)
        self.assertIn("### Ключевые темы\n\n- Вариант A\n- Вариант B", text)
        self.assertIn("### Принятые решения\n\n- Выбрать B", text)
        self.assertIn("### Задачи\n\n- [ ] Отправить plan\\_B", text)

    def test_without_segments_exports_the_full_text(self):
        for format_type in ("txt", "md"):
            with self.subTest(format_type=format_type):
                text = self.export(format_type)
                self.assertEqual(text.count(self.transcript.full_text), 1)
