"""
Content Manager for CodePro
Manages content storage in SQLite database with ID, Timestamp, Title, and Content
"""

import os
import sqlite3
import logging
from datetime import datetime

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Use Application Support directory (macOS best practice)
APP_SUPPORT = os.path.expanduser("~/Library/Application Support/CodePro")
DB_FILE = os.path.join(APP_SUPPORT, "CodePro_Content.db")

class ContentManager:
    """Manages content in SQLite database"""
    
    def __init__(self):
        # Create Application Support directory if it doesn't exist
        os.makedirs(APP_SUPPORT, exist_ok=True)
        
        self.db_file = DB_FILE
        logger.info("Initializing ContentManager with database: %s" % self.db_file)
        self._init_database()
    
    def _init_database(self):
        """Initialize SQLite database with schema if it doesn't exist"""
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()
        
        # Create table if not exists
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS content (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL
            )
        ''')
        
        # Create index on title for faster searches
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_title ON content(title)
        ''')
        
        conn.commit()
        conn.close()
        logger.info("Database initialized successfully")
    
    def add_content(self, title, content):
        """Add new content to database"""
        logger.info("Adding content - Title: '%s', Content length: %d chars" % (title, len(content)))
        
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()
        
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute(
            "INSERT INTO content (timestamp, title, content) VALUES (?, ?, ?)",
            (timestamp, title, content)
        )
        
        content_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        logger.info("Successfully saved content with ID: %d" % content_id)
        return content_id
    
    def get_all_content(self):
        """Get all content from database"""
        logger.info("Retrieving all content from database")
        
        conn = sqlite3.connect(self.db_file)
        conn.row_factory = sqlite3.Row  # Enable column access by name
        cursor = conn.cursor()
        
        cursor.execute("SELECT id, timestamp, title, content FROM content ORDER BY id")
        rows = cursor.fetchall()
        
        content_list = []
        for row in rows:
            content_list.append({
                'id': row['id'],
                'timestamp': row['timestamp'],
                'title': row['title'],
                'content': row['content']
            })
        
        conn.close()
        logger.info("Retrieved %d content items" % len(content_list))
        return content_list
    
    def get_content_by_id(self, content_id):
        """Get specific content by ID"""
        logger.info("Searching for content with ID: %d" % content_id)
        
        conn = sqlite3.connect(self.db_file)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute(
            "SELECT id, timestamp, title, content FROM content WHERE id = ?",
            (content_id,)
        )
        row = cursor.fetchone()
        conn.close()
        
        if row:
            logger.info("Found content with ID %d: '%s'" % (content_id, row['title']))
            return {
                'id': row['id'],
                'timestamp': row['timestamp'],
                'title': row['title'],
                'content': row['content']
            }
        
        logger.warning("No content found with ID: %d" % content_id)
        return None
    
    def get_content_by_title(self, title):
        """Get content by title (partial match)"""
        logger.info("Searching for content with title containing: '%s'" % title)
        
        conn = sqlite3.connect(self.db_file)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute(
            "SELECT id, timestamp, title, content FROM content WHERE title LIKE ? ORDER BY id",
            ('%' + title + '%',)
        )
        rows = cursor.fetchall()
        
        matching = []
        for row in rows:
            matching.append({
                'id': row['id'],
                'timestamp': row['timestamp'],
                'title': row['title'],
                'content': row['content']
            })
        
        conn.close()
        logger.info("Found %d matching items" % len(matching))
        return matching
    
    def update_content(self, content_id, title=None, content=None):
        """Update existing content"""
        logger.info("Updating content with ID: %d" % content_id)
        
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()
        
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        if title is not None and content is not None:
            cursor.execute(
                "UPDATE content SET timestamp = ?, title = ?, content = ? WHERE id = ?",
                (timestamp, title, content, content_id)
            )
        elif title is not None:
            cursor.execute(
                "UPDATE content SET timestamp = ?, title = ? WHERE id = ?",
                (timestamp, title, content_id)
            )
        elif content is not None:
            cursor.execute(
                "UPDATE content SET timestamp = ?, content = ? WHERE id = ?",
                (timestamp, content, content_id)
            )
        
        rows_affected = cursor.rowcount
        conn.commit()
        conn.close()
        
        success = rows_affected > 0
        if success:
            logger.info("Successfully updated content ID: %d" % content_id)
        else:
            logger.warning("No content found with ID: %d" % content_id)
        
        return success
    
    def delete_content(self, content_id):
        """Delete content by ID"""
        logger.info("Deleting content with ID: %d" % content_id)
        
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()
        
        cursor.execute("DELETE FROM content WHERE id = ?", (content_id,))
        rows_affected = cursor.rowcount
        
        conn.commit()
        conn.close()
        
        success = rows_affected > 0
        if success:
            logger.info("Successfully deleted content ID: %d" % content_id)
        else:
            logger.warning("No content found with ID: %d" % content_id)
        
        return success
    
    def get_db_path(self):
        """Get the database file path"""
        return self.db_file
    
    def get_database_path(self):
        """Get the path to the SQLite database file"""
        return self.db_file
