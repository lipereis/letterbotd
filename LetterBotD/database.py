import sqlite3

class Database:
    def __init__(self):
        self.conn = sqlite3.connect("letterbotd.db")
        self.create_tables()

    def create_tables(self):
        """Create tables for notifications and logs"""
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS notifications (
                discord_id TEXT,
                guild_id TEXT,
                letterboxd_user TEXT
            )
        """)
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS logs (
                discord_id TEXT,
                guild_id TEXT,
                letterboxd_user TEXT,
                film_count INTEGER
            )
        """)
        self.conn.commit()

    def add_notification(self, discord_id, guild_id, letterboxd_user):
        """Add a notification subscription"""
        self.conn.execute("INSERT INTO notifications (discord_id, guild_id, letterboxd_user) VALUES (?, ?, ?)",
                         (str(discord_id), str(guild_id), letterboxd_user))
        self.conn.commit()

    def remove_notification(self, discord_id, guild_id, letterboxd_user):
        """Remove a notification subscription"""
        self.conn.execute("DELETE FROM notifications WHERE discord_id = ? AND guild_id = ? AND letterboxd_user = ?",
                         (str(discord_id), str(guild_id), letterboxd_user))
        self.conn.commit()

    def get_notifications(self, guild_id):
        """Get all notifications for a guild"""
        cursor = self.conn.execute("SELECT discord_id, letterboxd_user FROM notifications WHERE guild_id = ?",
                                  (str(guild_id),))
        return cursor.fetchall()

    def add_log(self, discord_id, guild_id, letterboxd_user, film_count):
        """Add or update a user's film log count"""
        self.conn.execute("INSERT OR REPLACE INTO logs (discord_id, guild_id, letterboxd_user, film_count) VALUES (?, ?, ?, ?)",
                         (str(discord_id), str(guild_id), letterboxd_user, film_count))
        self.conn.commit()

    def get_server_rankings(self, guild_id):
        """Get film log rankings for a guild"""
        cursor = self.conn.execute("SELECT letterboxd_user, film_count FROM logs WHERE guild_id = ? ORDER BY film_count DESC",
                                  (str(guild_id),))
        return cursor.fetchall()

    def close(self):
        """Close the database connection"""
        self.conn.close()