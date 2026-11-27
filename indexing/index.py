"""Frame indexing facade."""
from database.db import Database


class FrameIndex:
    def __init__(self, database: Database):
        self.database = database

    def search(self, object_name: str | None = None, since: str | None = None,
               until: str | None = None, location: str | None = None,
               text: str | None = None):
        return self.database.query_frames(object_name, since, until, location, text)
