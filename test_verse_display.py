#!/usr/bin/env python3
"""
Test script: Beautiful verse display with multilingual texts and stats.
Usage: python test_verse_display.py [book] [chapter] [verse]
Example: python test_verse_display.py John 3 16
"""

import sqlite3
import sys
import json
from pathlib import Path


def get_verse_data(book: str, chapter: int, verse: int):
    """Get verse in all translations plus linguistic analysis."""
    db_path = Path("sources/bible.db")
    if not db_path.exists():
        print("❌ Database not found!")
        return None, None
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Get verse in all translations
    cursor.execute("""
        SELECT 
            t.language_name,
            t.translation_code, 
            t.translation_full_name,
            t.year,
            vt.text
        FROM verses v
        JOIN books b ON v.book_id = b.id
        JOIN verse_texts vt ON v.id = vt.verse_id
        JOIN translations t ON vt.translation_id = t.id
        WHERE b.name = ? AND v.chapter = ? AND v.verse = ?
        ORDER BY t.language_name, t.year
    """, (book, chapter, verse))
    
    translations = cursor.fetchall()
    
    # Get linguistic analysis (KJV only)
    cursor.execute("""
        SELECT 
            l.word_count,
            l.content_word_count, 
            l.proper_nouns,
            l.common_nouns,
            l.verbs,
            l.adjectives,
            l.has_divine_words,
            l.has_christ_words,
            l.divine_words_found,
            l.christ_words_found,
            l.proper_nouns_list
        FROM verses v
        JOIN books b ON v.book_id = b.id
        LEFT JOIN linguistic_analysis l ON v.id = l.verse_id
        WHERE b.name = ? AND v.chapter = ? AND v.verse = ?
    """, (book, chapter, verse))
    
    stats = cursor.fetchone()
    conn.close()
    
    return translations, stats


def display_verse(book: str, chapter: int, verse: int):
    """Display verse beautifully with Markdown and emoji."""
    translations, stats = get_verse_data(book, chapter, verse)
    
    if not translations:
        print(f"❌ **Verse not found:** {book} {chapter}:{verse}")
        return
    
    reference = f"{book} {chapter}:{verse}"
    
    print(f"# 📖 {reference}")
    print()
    
    # Language flags mapping
    lang_flags = {
        'English': '🇺🇸', 'Russian': '🇷🇺', 'German': '🇩🇪', 'French': '🇫🇷',
        'Spanish': '🇪🇸', 'Italian': '🇮🇹', 'Latin': '🇻🇦', 'Bulgarian': '🇧🇬',
        'Serbian': '🇷🇸', 'Czech': '🇨🇿', 'Dutch': '🇳🇱', 'Swedish': '🇸🇪',
        'Romanian': '🇷🇴', 'Modern Greek': '🇬🇷', 'Belarusian': '🇧🇾',
        'Finnish': '🇫🇮', 'Macedonian': '🇲🇰', 'Ukrainian': '🇺🇦'
    }
    
    # Group translations by language
    current_lang = None
    for lang, code, full_name, year, text in translations:
        if lang != current_lang:
            flag = lang_flags.get(lang, '🌍')
            print(f"## {flag} {lang}")
            current_lang = lang
        
        year_str = f" ({year})" if year else ""
        print(f"**{code}** - *{full_name}{year_str}*")
        print(f"> {text}")
        print()
    
    # Display linguistic statistics
    if stats and stats[0]:  # word_count exists
        word_count, content_words, proper_nouns, nouns, verbs, adj, has_divine, has_christ, divine_words, christ_words, proper_list = stats
        
        print("---")
        print("## 📊 Linguistic Analysis (KJV)")
        print()
        
        # Basic stats
        print(f"- **📝 Total words:** {word_count}")
        print(f"- **💡 Content words:** {content_words} ({content_words/word_count*100:.1f}%)")
        print()
        
        # Parts of speech
        print("### 🏷️ Parts of Speech")
        if proper_nouns: print(f"- **👑 Proper nouns:** {proper_nouns}")
        if nouns: print(f"- **📦 Common nouns:** {nouns}")
        if verbs: print(f"- **⚡ Verbs:** {verbs}")
        if adj: print(f"- **🎨 Adjectives:** {adj}")
        print()
        
        # Religious content
        divine_words_list = json.loads(divine_words) if divine_words else []
        christ_words_list = json.loads(christ_words) if christ_words else []
        proper_nouns_list = json.loads(proper_list) if proper_list else []
        
        religious_indicators = []
        if has_divine: religious_indicators.append("✝️ Divine")
        if has_christ: religious_indicators.append("✨ Christ")
        
        if religious_indicators:
            print(f"### {' '.join(religious_indicators)} Religious Content")
            if divine_words_list:
                print(f"- **Divine words:** {', '.join(divine_words_list)}")
            if christ_words_list:
                print(f"- **Christ words:** {', '.join(christ_words_list)}")
            print()
        
        # Notable names
        if proper_nouns_list and len(proper_nouns_list) > 0:
            notable_names = [name for name in proper_nouns_list if name not in divine_words_list + christ_words_list]
            if notable_names:
                print(f"### 📛 Notable Names")
                print(f"- {', '.join(notable_names[:5])}{'...' if len(notable_names) > 5 else ''}")
                print()


def main():
    """Main function with command line support."""
    if len(sys.argv) == 4:
        book = sys.argv[1]
        chapter = int(sys.argv[2])
        verse = int(sys.argv[3])
    else:
        # Default to John 3:16 if no arguments
        book, chapter, verse = "John", 3, 16
    
    display_verse(book, chapter, verse)


if __name__ == "__main__":
    main()