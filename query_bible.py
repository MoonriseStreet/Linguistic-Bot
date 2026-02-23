#!/usr/bin/env python3
"""
Bible Database Query Tool
Convenient interface for querying the multilingual Bible database.
"""

import sqlite3
import sys
from pathlib import Path
from typing import List, Dict, Any


class BibleQueryTool:
    """Tool for querying the Bible SQLite database."""
    
    def __init__(self, sources_dir: str = "sources"):
        self.db_path = Path(sources_dir) / "bible.db"
        if not self.db_path.exists():
            raise FileNotFoundError(f"Database not found: {self.db_path}")
    
    def get_verse(self, book: str, chapter: int, verse: int, translations: List[str] = None) -> Dict[str, Any]:
        """Get a specific verse in requested translations."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        if translations is None:
            # Get verse in all available translations
            query = """
            SELECT vt.translation_id, t.translation_full_name, vt.text
            FROM verses v
            JOIN books b ON v.book_id = b.id
            JOIN verse_texts vt ON v.id = vt.verse_id
            JOIN translations t ON vt.translation_id = t.id
            WHERE b.name = ? AND v.chapter = ? AND v.verse = ?
            ORDER BY vt.translation_id
            """
            cursor.execute(query, (book, chapter, verse))
        else:
            # Get verse in specific translations
            placeholders = ','.join('?' * len(translations))
            query = f"""
            SELECT vt.translation_id, t.translation_full_name, vt.text
            FROM verses v
            JOIN books b ON v.book_id = b.id
            JOIN verse_texts vt ON v.id = vt.verse_id
            JOIN translations t ON vt.translation_id = t.id
            WHERE b.name = ? AND v.chapter = ? AND v.verse = ? 
            AND vt.translation_id IN ({placeholders})
            ORDER BY vt.translation_id
            """
            cursor.execute(query, [book, chapter, verse] + translations)
        
        results = cursor.fetchall()
        conn.close()
        
        return {
            'reference': f"{book} {chapter}:{verse}",
            'translations': [
                {
                    'id': row[0],
                    'name': row[1], 
                    'text': row[2]
                } for row in results
            ]
        }
    
    def search_verses(self, search_term: str, translation: str = 'en_kjv', limit: int = 10) -> List[Dict[str, Any]]:
        """Search for verses containing specific text."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        query = """
        SELECT b.name, v.chapter, v.verse, vt.text,
               l.has_divine_words, l.has_christ_words
        FROM verses v
        JOIN books b ON v.book_id = b.id
        JOIN verse_texts vt ON v.id = vt.verse_id
        LEFT JOIN linguistic_analysis l ON v.id = l.verse_id
        WHERE vt.translation_id = ? AND LOWER(vt.text) LIKE LOWER(?)
        ORDER BY b.book_order, v.chapter, v.verse
        LIMIT ?
        """
        
        cursor.execute(query, (translation, f'%{search_term}%', limit))
        results = cursor.fetchall()
        conn.close()
        
        return [
            {
                'reference': f"{row[0]} {row[1]}:{row[2]}",
                'text': row[3],
                'has_divine': bool(row[4]),
                'has_christ': bool(row[5])
            } for row in results
        ]
    
    def get_linguistic_stats(self, book: str = None) -> Dict[str, Any]:
        """Get linguistic analysis statistics."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        if book:
            where_clause = "WHERE b.name = ?"
            params = (book,)
        else:
            where_clause = ""
            params = ()
        
        query = f"""
        SELECT 
            COUNT(*) as total_verses,
            ROUND(AVG(l.word_count), 1) as avg_words,
            ROUND(AVG(l.content_word_count), 1) as avg_content_words,
            MAX(l.word_count) as max_words,
            MIN(l.word_count) as min_words,
            SUM(l.proper_nouns) as total_proper_nouns,
            SUM(l.common_nouns) as total_nouns,
            SUM(l.verbs) as total_verbs,
            SUM(l.adjectives) as total_adjectives,
            COUNT(CASE WHEN l.has_divine_words = 1 THEN 1 END) as verses_with_divine,
            COUNT(CASE WHEN l.has_christ_words = 1 THEN 1 END) as verses_with_christ
        FROM verses v
        JOIN books b ON v.book_id = b.id
        JOIN linguistic_analysis l ON v.id = l.verse_id
        {where_clause}
        """
        
        cursor.execute(query, params)
        row = cursor.fetchone()
        conn.close()
        
        if not row or not row[0]:
            return {}
            
        return {
            'scope': book if book else 'Entire Bible',
            'total_verses': row[0],
            'avg_words_per_verse': row[1],
            'avg_content_words_per_verse': row[2],
            'longest_verse_words': row[3],
            'shortest_verse_words': row[4],
            'total_proper_nouns': row[5],
            'total_nouns': row[6],
            'total_verbs': row[7],
            'total_adjectives': row[8],
            'verses_mentioning_divine': row[9],
            'verses_mentioning_christ': row[10],
            'divine_percentage': round(row[9] / row[0] * 100, 1) if row[0] > 0 else 0,
            'christ_percentage': round(row[10] / row[0] * 100, 1) if row[0] > 0 else 0
        }
    
    def list_translations(self) -> List[Dict[str, Any]]:
        """List all available translations."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        query = """
        SELECT 
            t.id, 
            t.language_name,
            t.translation_full_name,
            t.year,
            COUNT(vt.verse_id) as verse_count
        FROM translations t
        LEFT JOIN verse_texts vt ON t.id = vt.translation_id
        GROUP BY t.id
        ORDER BY verse_count DESC, t.language_name
        """
        
        cursor.execute(query)
        results = cursor.fetchall()
        conn.close()
        
        return [
            {
                'id': row[0],
                'language': row[1],
                'name': row[2],
                'year': row[3],
                'verses': row[4]
            } for row in results
        ]


def main():
    """Interactive command-line interface."""
    if len(sys.argv) < 2:
        print("Bible Database Query Tool")
        print("Usage:")
        print("  python query_bible.py verse <book> <chapter> <verse> [translations...]")
        print("  python query_bible.py search <term> [translation] [limit]")
        print("  python query_bible.py stats [book]")
        print("  python query_bible.py translations")
        print("")
        print("Examples:")
        print("  python query_bible.py verse John 3 16")
        print("  python query_bible.py verse Genesis 1 1 en_kjv ru_rst")
        print("  python query_bible.py search \"love\" en_kjv 5")
        print("  python query_bible.py stats John")
        print("  python query_bible.py translations")
        return
    
    try:
        tool = BibleQueryTool()
        command = sys.argv[1].lower()
        
        if command == "verse":
            if len(sys.argv) < 5:
                print("Usage: python query_bible.py verse <book> <chapter> <verse> [translations...]")
                return
            
            book = sys.argv[2]
            chapter = int(sys.argv[3])
            verse = int(sys.argv[4])
            translations = sys.argv[5:] if len(sys.argv) > 5 else None
            
            result = tool.get_verse(book, chapter, verse, translations)
            print(f"\n📖 {result['reference']}")
            print("=" * (len(result['reference']) + 4))
            
            for translation in result['translations']:
                print(f"\n🌍 {translation['name']} ({translation['id']})")
                print(f"   {translation['text']}")
        
        elif command == "search":
            if len(sys.argv) < 3:
                print("Usage: python query_bible.py search <term> [translation] [limit]")
                return
                
            search_term = sys.argv[2]
            translation = sys.argv[3] if len(sys.argv) > 3 else 'en_kjv'
            limit = int(sys.argv[4]) if len(sys.argv) > 4 else 10
            
            results = tool.search_verses(search_term, translation, limit)
            
            print(f"\n🔍 Search results for '{search_term}' in {translation} (showing {len(results)} of max {limit})")
            print("=" * 60)
            
            for i, result in enumerate(results, 1):
                divine_marker = "✝️" if result['has_divine'] else ""
                christ_marker = "✨" if result['has_christ'] else ""
                print(f"\n{i}. 📖 {result['reference']} {divine_marker}{christ_marker}")
                print(f"   {result['text']}")
        
        elif command == "stats":
            book = sys.argv[2] if len(sys.argv) > 2 else None
            stats = tool.get_linguistic_stats(book)
            
            if not stats:
                print(f"No linguistic data found for: {book}")
                return
            
            print(f"\n📊 Linguistic Statistics: {stats['scope']}")
            print("=" * 50)
            print(f"Total verses: {stats['total_verses']:,}")
            print(f"Average words per verse: {stats['avg_words_per_verse']}")
            print(f"Average content words per verse: {stats['avg_content_words_per_verse']}")
            print(f"Longest verse: {stats['longest_verse_words']} words")
            print(f"Shortest verse: {stats['shortest_verse_words']} words")
            print(f"")
            print(f"📝 Parts of Speech:")
            print(f"  Proper nouns: {stats['total_proper_nouns']:,}")
            print(f"  Common nouns: {stats['total_nouns']:,}")
            print(f"  Verbs: {stats['total_verbs']:,}")
            print(f"  Adjectives: {stats['total_adjectives']:,}")
            print(f"")
            print(f"✝️ Religious Content:")
            print(f"  Verses mentioning divine: {stats['verses_mentioning_divine']:,} ({stats['divine_percentage']}%)")
            print(f"  Verses mentioning Christ: {stats['verses_mentioning_christ']:,} ({stats['christ_percentage']}%)")
        
        elif command == "translations":
            translations = tool.list_translations()
            
            print(f"\n🌍 Available Translations ({len(translations)})")
            print("=" * 60)
            
            for t in translations:
                year_str = f" ({t['year']})" if t['year'] else ""
                print(f"📚 {t['id']:12} | {t['language']:12} | {t['name']}{year_str}")
                print(f"    {t['verses']:,} verses")
                print()
        
        else:
            print(f"Unknown command: {command}")
            return 1
    
    except Exception as e:
        print(f"Error: {e}")
        return 1
    
    return 0


if __name__ == "__main__":
    exit(main())