#!/usr/bin/env python3
"""
Migrate Bible data from JSONL to SQLite database.
Creates optimized database structure with proper indexing.
"""

import json
import sqlite3
from pathlib import Path
from typing import List, Dict, Any
import time


class BibleSQLiteMigrator:
    """Migrates Bible data from JSONL to SQLite."""
    
    def __init__(self, sources_dir: str = "sources"):
        self.sources_dir = Path(sources_dir)
        self.db_path = self.sources_dir / "bible.db"
    
    def create_database_schema(self):
        """Create optimized SQLite database schema."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Drop existing tables (verse_texts first: references verses and translations)
        cursor.execute("DROP TABLE IF EXISTS verse_texts")
        cursor.execute("DROP TABLE IF EXISTS verses")
        cursor.execute("DROP TABLE IF EXISTS translations")
        cursor.execute("DROP TABLE IF EXISTS books")
        cursor.execute("DROP TABLE IF EXISTS linguistic_analysis")
        
        # Create books table
        cursor.execute("""
        CREATE TABLE books (
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL,
            testament TEXT NOT NULL,  -- OT/NT
            book_order INTEGER NOT NULL
        )
        """)
        
        # Create translations table
        cursor.execute("""
        CREATE TABLE translations (
            id TEXT PRIMARY KEY,  -- e.g., 'en_kjv', 'ru_rst'
            language_code TEXT NOT NULL,
            language_name TEXT NOT NULL,
            translation_code TEXT NOT NULL,
            translation_full_name TEXT NOT NULL,
            description TEXT,
            year INTEGER,
            source_file TEXT
        )
        """)
        
        # Create main verses table
        cursor.execute("""
        CREATE TABLE verses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            book_id INTEGER NOT NULL,
            chapter INTEGER NOT NULL,
            verse INTEGER NOT NULL,
            FOREIGN KEY (book_id) REFERENCES books (id),
            UNIQUE(book_id, chapter, verse)
        )
        """)
        
        # Create verse_texts table for all translations
        cursor.execute("""
        CREATE TABLE verse_texts (
            verse_id INTEGER NOT NULL,
            translation_id TEXT NOT NULL,
            text TEXT NOT NULL,
            FOREIGN KEY (verse_id) REFERENCES verses (id),
            FOREIGN KEY (translation_id) REFERENCES translations (id),
            PRIMARY KEY (verse_id, translation_id)
        )
        """)
        
        # Create linguistic analysis table (only for KJV)
        cursor.execute("""
        CREATE TABLE linguistic_analysis (
            verse_id INTEGER PRIMARY KEY,
            char_count INTEGER,
            char_count_no_spaces INTEGER,
            word_count INTEGER,
            content_word_count INTEGER,
            proper_nouns INTEGER,
            common_nouns INTEGER,
            verbs INTEGER,
            adjectives INTEGER,
            has_divine_words BOOLEAN,
            has_christ_words BOOLEAN,
            divine_words_found TEXT,  -- JSON array
            christ_words_found TEXT,  -- JSON array
            proper_nouns_list TEXT,   -- JSON array
            FOREIGN KEY (verse_id) REFERENCES verses (id)
        )
        """)
        
        # Create indexes for performance
        cursor.execute("CREATE INDEX idx_verses_book_chapter_verse ON verses (book_id, chapter, verse)")
        cursor.execute("CREATE INDEX idx_verse_texts_translation ON verse_texts (translation_id)")
        cursor.execute("CREATE INDEX idx_verse_texts_verse ON verse_texts (verse_id)")
        cursor.execute("CREATE INDEX idx_linguistic_divine ON linguistic_analysis (has_divine_words)")
        cursor.execute("CREATE INDEX idx_linguistic_christ ON linguistic_analysis (has_christ_words)")
        
        conn.commit()
        conn.close()
        
        print("✅ Database schema created successfully")
    
    def populate_books_table(self):
        """Populate the books table with biblical books in order."""
        
        # Standard biblical book order
        books_data = [
            # Old Testament
            ("Genesis", "OT", 1), ("Exodus", "OT", 2), ("Leviticus", "OT", 3), 
            ("Numbers", "OT", 4), ("Deuteronomy", "OT", 5), ("Joshua", "OT", 6), 
            ("Judges", "OT", 7), ("Ruth", "OT", 8), ("1 Samuel", "OT", 9), 
            ("2 Samuel", "OT", 10), ("1 Kings", "OT", 11), ("2 Kings", "OT", 12), 
            ("1 Chronicles", "OT", 13), ("2 Chronicles", "OT", 14), ("Ezra", "OT", 15), 
            ("Nehemiah", "OT", 16), ("Esther", "OT", 17), ("Job", "OT", 18), 
            ("Psalms", "OT", 19), ("Proverbs", "OT", 20), ("Ecclesiastes", "OT", 21), 
            ("Song of Songs", "OT", 22), ("Isaiah", "OT", 23), ("Jeremiah", "OT", 24), 
            ("Lamentations", "OT", 25), ("Ezekiel", "OT", 26), ("Daniel", "OT", 27), 
            ("Hosea", "OT", 28), ("Joel", "OT", 29), ("Amos", "OT", 30), 
            ("Obadiah", "OT", 31), ("Jonah", "OT", 32), ("Micah", "OT", 33), 
            ("Nahum", "OT", 34), ("Habakkuk", "OT", 35), ("Zephaniah", "OT", 36), 
            ("Haggai", "OT", 37), ("Zechariah", "OT", 38), ("Malachi", "OT", 39),
            
            # New Testament
            ("Matthew", "NT", 40), ("Mark", "NT", 41), ("Luke", "NT", 42), 
            ("John", "NT", 43), ("Acts", "NT", 44), ("Romans", "NT", 45), 
            ("1 Corinthians", "NT", 46), ("2 Corinthians", "NT", 47), ("Galatians", "NT", 48), 
            ("Ephesians", "NT", 49), ("Philippians", "NT", 50), ("Colossians", "NT", 51), 
            ("1 Thessalonians", "NT", 52), ("2 Thessalonians", "NT", 53), ("1 Timothy", "NT", 54), 
            ("2 Timothy", "NT", 55), ("Titus", "NT", 56), ("Philemon", "NT", 57), 
            ("Hebrews", "NT", 58), ("James", "NT", 59), ("1 Peter", "NT", 60), 
            ("2 Peter", "NT", 61), ("1 John", "NT", 62), ("2 John", "NT", 63), 
            ("3 John", "NT", 64), ("Jude", "NT", 65), ("Revelation", "NT", 66),
            
            # Deuterocanonical books
            ("Tobit", "DC", 67), ("Judith", "DC", 68), ("1 Maccabees", "DC", 69), 
            ("2 Maccabees", "DC", 70), ("3 Maccabees", "DC", 71), ("Wisdom", "DC", 72), 
            ("Sirach", "DC", 73), ("Baruch", "DC", 74), ("1 Esdras", "DC", 75), 
            ("2 Esdras", "DC", 76), ("Prayer of Manasseh", "DC", 77),
            ("Song of the Three Children", "DC", 78), ("Susanna", "DC", 79), 
            ("Bel and the Dragon", "DC", 80)
        ]
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.executemany(
            "INSERT OR IGNORE INTO books (name, testament, book_order) VALUES (?, ?, ?)",
            books_data
        )
        
        conn.commit()
        conn.close()
        
        print(f"✅ Populated books table with {len(books_data)} books")
    
    def migrate_metadata(self, metadata_file: str = "metadata.json"):
        """Migrate translation metadata to the database."""
        metadata_path = self.sources_dir / metadata_file
        
        if not metadata_path.exists():
            print(f"⚠️ Metadata file not found: {metadata_path}")
            return
        
        with open(metadata_path, 'r', encoding='utf-8') as f:
            metadata = json.load(f)
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        translations_data = []
        for column_name, info in metadata.get("columns", {}).items():
            if column_name.startswith("text_"):
                # Extract translation ID from column name (e.g., "text_en_kjv" -> "en_kjv")
                translation_id = column_name.replace("text_", "")
                
                translations_data.append((
                    translation_id,
                    info.get("language"),
                    info.get("language_name"),
                    info.get("translation"),
                    info.get("translation_full_name"),
                    info.get("description"),
                    info.get("year"),
                    info.get("source")
                ))
        
        cursor.executemany("""
            INSERT OR REPLACE INTO translations 
            (id, language_code, language_name, translation_code, 
             translation_full_name, description, year, source_file)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, translations_data)
        
        conn.commit()
        conn.close()
        
        print(f"✅ Migrated {len(translations_data)} translations metadata")
    
    def migrate_verses(self, input_file: str = "texts.jsonl"):
        """Migrate verse data from JSONL to SQLite. Uses texts.jsonl (includes text_uk_ukr etc.); for kjv_* linguistics run analyze_linguistics first and pass texts_analyzed.jsonl."""
        input_path = self.sources_dir / input_file
        
        if not input_path.exists():
            raise FileNotFoundError(f"Input file not found: {input_path}")
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Get book name to ID mapping
        cursor.execute("SELECT name, id FROM books")
        book_name_to_id = dict(cursor.fetchall())
        
        verses_data = []
        verse_texts_data = []
        linguistic_data = []
        
        verse_id_counter = 1
        verse_lookup = {}  # (book_id, chapter, verse) -> verse_id
        
        print("Reading and processing verses...")
        
        processed_count = 0
        start_time = time.time()
        
        with open(input_path, 'r', encoding='utf-8') as f:
            for line_num, line in enumerate(f, 1):
                try:
                    verse_data = json.loads(line.strip())
                    
                    book_name = verse_data.get("book")
                    chapter = verse_data.get("chapter")
                    verse = verse_data.get("verse")
                    
                    if not all([book_name, chapter is not None, verse is not None]):
                        continue
                    
                    book_id = book_name_to_id.get(book_name)
                    if not book_id:
                        print(f"⚠️ Unknown book: {book_name}")
                        continue
                    
                    verse_key = (book_id, chapter, verse)
                    
                    if verse_key not in verse_lookup:
                        # Add verse to verses table
                        verses_data.append((verse_id_counter, book_id, chapter, verse))
                        verse_lookup[verse_key] = verse_id_counter
                        current_verse_id = verse_id_counter
                        verse_id_counter += 1
                    else:
                        current_verse_id = verse_lookup[verse_key]
                    
                    # Process all text columns
                    for key, value in verse_data.items():
                        if key.startswith("text_") and value:
                            translation_id = key.replace("text_", "")
                            verse_texts_data.append((current_verse_id, translation_id, value))
                    
                    # Process KJV linguistic analysis
                    if any(key.startswith("kjv_") for key in verse_data.keys()):
                        linguistic_analysis = (
                            current_verse_id,
                            verse_data.get("kjv_char_count"),
                            verse_data.get("kjv_char_count_no_spaces"),
                            verse_data.get("kjv_word_count"),
                            verse_data.get("kjv_content_word_count"),
                            verse_data.get("kjv_proper_nouns"),
                            verse_data.get("kjv_common_nouns"),
                            verse_data.get("kjv_verbs"),
                            verse_data.get("kjv_adjectives"),
                            verse_data.get("kjv_has_divine_words"),
                            verse_data.get("kjv_has_christ_words"),
                            json.dumps(verse_data.get("kjv_divine_words_found", [])),
                            json.dumps(verse_data.get("kjv_christ_words_found", [])),
                            json.dumps(verse_data.get("kjv_proper_nouns_list", []))
                        )
                        linguistic_data.append(linguistic_analysis)
                    
                    processed_count += 1
                    if processed_count % 5000 == 0:
                        elapsed = time.time() - start_time
                        print(f"Processed {processed_count} verses ({processed_count/elapsed:.1f} verses/sec)")
                
                except json.JSONDecodeError as e:
                    print(f"⚠️ Error parsing line {line_num}: {e}")
                    continue
        
        print("Inserting data into database...")
        
        # Insert verses
        cursor.executemany("INSERT INTO verses (id, book_id, chapter, verse) VALUES (?, ?, ?, ?)", verses_data)
        
        # Insert verse texts
        cursor.executemany("INSERT INTO verse_texts (verse_id, translation_id, text) VALUES (?, ?, ?)", verse_texts_data)
        
        # Insert linguistic analysis
        cursor.executemany("""
            INSERT INTO linguistic_analysis 
            (verse_id, char_count, char_count_no_spaces, word_count, content_word_count, 
             proper_nouns, common_nouns, verbs, adjectives, has_divine_words, has_christ_words,
             divine_words_found, christ_words_found, proper_nouns_list)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, linguistic_data)
        
        conn.commit()
        conn.close()
        
        print(f"✅ Migrated {len(verses_data)} unique verses")
        print(f"✅ Migrated {len(verse_texts_data)} verse texts")
        print(f"✅ Migrated {len(linguistic_data)} linguistic analyses")
    
    def create_views(self):
        """Create useful views for common queries."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # View for verses with all translations
        cursor.execute("""
        CREATE VIEW IF NOT EXISTS verses_with_translations AS
        SELECT 
            v.id as verse_id,
            b.name as book,
            b.testament,
            b.book_order,
            v.chapter,
            v.verse,
            GROUP_CONCAT(vt.translation_id || ':' || vt.text, '|||') as all_texts
        FROM verses v
        JOIN books b ON v.book_id = b.id
        LEFT JOIN verse_texts vt ON v.id = vt.verse_id
        GROUP BY v.id, b.name, v.chapter, v.verse
        """)
        
        # View for KJV with linguistic analysis
        cursor.execute("""
        CREATE VIEW IF NOT EXISTS kjv_with_analysis AS
        SELECT 
            v.id as verse_id,
            b.name as book,
            b.testament,
            v.chapter,
            v.verse,
            vt.text as kjv_text,
            l.word_count,
            l.content_word_count,
            l.proper_nouns,
            l.common_nouns,
            l.verbs,
            l.adjectives,
            l.has_divine_words,
            l.has_christ_words,
            l.divine_words_found,
            l.christ_words_found
        FROM verses v
        JOIN books b ON v.book_id = b.id
        JOIN verse_texts vt ON v.id = vt.verse_id AND vt.translation_id = 'en_kjv'
        LEFT JOIN linguistic_analysis l ON v.id = l.verse_id
        ORDER BY b.book_order, v.chapter, v.verse
        """)
        
        conn.commit()
        conn.close()
        
        print("✅ Created database views")
    
    def generate_statistics(self):
        """Generate database statistics."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Basic counts
        cursor.execute("SELECT COUNT(*) FROM verses")
        total_verses = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM verse_texts")
        total_verse_texts = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM translations")
        total_translations = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM linguistic_analysis")
        total_linguistic = cursor.fetchone()[0]
        
        # Translation coverage
        cursor.execute("""
        SELECT t.translation_full_name, COUNT(vt.verse_id) as verse_count
        FROM translations t
        LEFT JOIN verse_texts vt ON t.id = vt.translation_id
        GROUP BY t.id, t.translation_full_name
        ORDER BY verse_count DESC
        """)
        translation_stats = cursor.fetchall()
        
        # Database size
        cursor.execute("PRAGMA page_count")
        page_count = cursor.fetchone()[0]
        cursor.execute("PRAGMA page_size") 
        page_size = cursor.fetchone()[0]
        db_size = page_count * page_size
        
        conn.close()
        
        print(f"\n📊 SQLite DATABASE STATISTICS")
        print(f"=" * 50)
        print(f"Database size: {db_size / 1024 / 1024:.1f} MB")
        print(f"Total verses: {total_verses:,}")
        print(f"Total verse texts: {total_verse_texts:,}")
        print(f"Total translations: {total_translations}")
        print(f"Verses with linguistic analysis: {total_linguistic:,}")
        print(f"\n📚 TRANSLATION COVERAGE:")
        for name, count in translation_stats:
            print(f"  {name}: {count:,} verses")


def main():
    """Main migration function."""
    migrator = BibleSQLiteMigrator()
    
    print("🔄 Starting migration from JSONL to SQLite...")
    
    try:
        # Create database schema
        migrator.create_database_schema()
        
        # Populate reference data
        migrator.populate_books_table()
        migrator.migrate_metadata()
        
        # Migrate main data
        migrator.migrate_verses()
        
        # Create views
        migrator.create_views()
        
        # Generate statistics
        migrator.generate_statistics()
        
        print(f"\n✅ Migration completed successfully!")
        print(f"SQLite database created: {migrator.db_path}")
        print(f"You can now query the database using standard SQL.")
        
    except Exception as e:
        print(f"❌ Migration failed: {e}")
        return 1
    
    return 0


if __name__ == "__main__":
    exit(main())