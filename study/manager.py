# study/manager.py

import config

from .loader import load_document
from .session import StudySession

STUDY_EXTENSIONS = (".pdf", ".docx", ".pptx", ".txt", ".md")


class StudyManager:
    def __init__(self):
        self.sessions = {}

    def get_session(self, user_id) -> StudySession:
        if user_id not in self.sessions:
            self.sessions[user_id] = StudySession()
        return self.sessions[user_id]

    def has_session(self, user_id) -> bool:
        session = self.sessions.get(user_id)
        return session is not None and session.current_document is not None

    async def process_upload(self, message) -> bool:
        if not message.attachments:
            return False

        attachment = message.attachments[0]

        if not attachment.filename.lower().endswith(STUDY_EXTENSIONS):
            return False

        await message.channel.send("Reading your document, hang on...")

        save_path = config.TEMP_DIR / attachment.filename
        await attachment.save(str(save_path))

        try:
            text = load_document(str(save_path))
        except Exception as e:
            await message.channel.send(f"Couldn't read that file: {e}")
            return True

        session = self.get_session(str(message.author.id))
        session.add_document(attachment.filename, text)

        await message.channel.send(
            f"Done reading **{attachment.filename}**. "
            f"About **{len(text.split())} words**. What do you want to do with it?"
        )

        return True

    def get_context(self, user_id) -> str:
        session = self.get_session(user_id)
        text = session.get_current_text()

        if not text:
            return ""

        return f"""
Current Study Document

Filename: {session.get_current_document()}

Document:
{text[:12000]}
"""

    def clear(self, user_id):
        self.sessions.pop(user_id, None)
