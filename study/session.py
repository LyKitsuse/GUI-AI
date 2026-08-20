"""Per-user study session: tracks uploaded documents and which is active."""


class StudySession:
    def __init__(self):
        self.documents = {}
        self.current_document = None

    def add_document(self, filename: str, text: str):
        self.documents[filename] = text
        self.current_document = filename

    def get_current_document(self):
        return self.current_document

    def get_current_text(self):
        if self.current_document is None:
            return None
        return self.documents[self.current_document]
