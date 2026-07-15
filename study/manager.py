import os

from .loader import load_document
from .session import StudySession


class StudyManager:
    def __init__(self):
        self.sessions = {}

    def get_session(self, user_id):

        if user_id not in self.sessions:
            self.sessions[user_id] = StudySession()

        return self.sessions[user_id]
    
    def has_session(self, user_id): 
        return user_id in self.sessions


    async def process_upload(self, message):
        attachment = message.attachments[0]

        if not attachment.filename.endswith(
            (".pdf", ".docx", ".pptx", ".txt", ".md")
        ):
            return False

        await message.channel.send(
            "📚 Reading your document..."
        )

        os.makedirs("temp", exist_ok=True)

        save_path = f"temp/{attachment.filename}"

        await attachment.save(save_path)

        text = load_document(save_path)

        session = self.get_session(str(message.author.id))

        session.add_document(
            attachment.filename,
            text
        )

        await message.channel.send(
            f"""Done! I finished reading **{attachment.filename}**.

    It contains about **{len(text.split())} words**.

    What would you like to do with it?"""
        )

        return True


    def get_context(self, user_id):
        session = self.get_session(user_id)

        print("Current document:", session.current_document)

        print("Documents:", session.documents.keys())

        text = session.get_current_text()

        print("Text length:", len(text) if text else 0)

        text = session.get_current_text()

        if not text:
            return ""

        return f"""
Current Study Document

Filename:
{session.get_current_document()}

Document:

{text[:12000]}
"""