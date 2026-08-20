"""Tracks per-user document reading sessions (PDF/DOCX/PPTX/TXT/MD uploads)."""
import os

from study.loader import load_document
from study.session import StudySession


class StudyManager:
    SUPPORTED_EXTENSIONS = (".pdf", ".docx", ".pptx", ".txt", ".md")

    def __init__(self):
        self.sessions = {}

    def get_session(self, user_id: str) -> StudySession:
        if user_id not in self.sessions:
            self.sessions[user_id] = StudySession()
        return self.sessions[user_id]

    def has_session(self, user_id: str) -> bool:
        return user_id in self.sessions

    async def process_upload(self, message) -> bool:
        attachment = message.attachments[0]

        if not attachment.filename.lower().endswith(self.SUPPORTED_EXTENSIONS):
            return False

        await message.channel.send("📚 Reading your document...")

        os.makedirs("temp", exist_ok=True)
        save_path = f"temp/{attachment.filename}"
        await attachment.save(save_path)

        text = load_document(save_path)

        session = self.get_session(str(message.author.id))
        session.add_document(attachment.filename, text)

        await message.channel.send(
            f"Done! I finished reading **{attachment.filename}**.\n"
            f"It contains about **{len(text.split())} words**.\n\n"
            f"What would you like to do with it?"
        )

        return True

    def get_context(self, user_id: str) -> str:
        session = self.get_session(user_id)
        text = session.get_current_text()

        if not text:
            return ""

        return (
            "Current Study Document\n"
            f"Filename: {session.get_current_document()}\n\n"
            f"Document:\n{text[:12000]}"
        )
