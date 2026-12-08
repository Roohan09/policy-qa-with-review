import sqlite3
from contextlib import closing
from pathlib import Path


class ReviewQueue:
    def __init__(self, path: Path):
        self.path = path
        with closing(self._connect()) as connection, connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS tickets (
                    id INTEGER PRIMARY KEY,
                    question TEXT NOT NULL,
                    reason TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending'
                        CHECK (status IN ('pending', 'resolved')),
                    reply TEXT,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    resolved_at TEXT
                )
            """)

    def _connect(self):
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        return connection

    def create(self, question: str, reason: str) -> int:
        with closing(self._connect()) as connection, connection:
            cursor = connection.execute(
                "INSERT INTO tickets (question, reason) VALUES (?, ?)", (question, reason)
            )
            return cursor.lastrowid

    def pending(self):
        with closing(self._connect()) as connection:
            return connection.execute(
                "SELECT * FROM tickets WHERE status = 'pending' ORDER BY id"
            ).fetchall()

    def get(self, ticket_id: int):
        with closing(self._connect()) as connection:
            return connection.execute(
                "SELECT * FROM tickets WHERE id = ?", (ticket_id,)
            ).fetchone()

    def resolve(self, ticket_id: int, reply: str) -> bool:
        with closing(self._connect()) as connection, connection:
            cursor = connection.execute("""
                UPDATE tickets
                SET status = 'resolved', reply = ?, resolved_at = CURRENT_TIMESTAMP
                WHERE id = ? AND status = 'pending'
            """, (reply, ticket_id))
            return cursor.rowcount == 1
