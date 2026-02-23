#!/usr/bin/env python3
"""
Bible parsing script for converting various Bible formats to JSONL.
Supports multiple translations and formats.
"""

import csv
import json
import os
import re
import sqlite3
from typing import Dict, List, Optional
from pathlib import Path


class BibleParser:
    """Extensible Bible parser supporting multiple formats and translations."""
    
    def __init__(self, sources_dir: str = "sources", sources_raw_dir: str = "sources_raw"):
        self.sources_dir = Path(sources_dir)
        self.sources_raw_dir = Path(sources_raw_dir)
        
        # Create output directory if it doesn't exist
        self.sources_dir.mkdir(exist_ok=True)
    
    # Hungarian to English book name mapping
    HUNGARIAN_BOOK_MAPPING = {
        # Old Testament
        "Ter": "Genesis",
        "Kiv": "Exodus", 
        "Lev": "Leviticus",
        "Szam": "Numbers",
        "MTorv": "Deuteronomy",
        "Jozs": "Joshua",
        "Bir": "Judges",
        "Rut": "Ruth",
        "1Sam": "1 Samuel",
        "2Sam": "2 Samuel",
        "1Kir": "1 Kings",
        "2Kir": "2 Kings",
        "1Kron": "1 Chronicles",
        "2Kron": "2 Chronicles",
        "Ezdr": "Ezra",
        "Neh": "Nehemiah",
        "Eszt": "Esther",
        "Job": "Job",
        "Zsolt": "Psalms",
        "Peld": "Proverbs",
        "Pred": "Ecclesiastes",
        "En": "Song of Songs",
        "Iz": "Isaiah",
        "Jer": "Jeremiah",
        "Siralm": "Lamentations",
        "Ez": "Ezekiel",
        "Dan": "Daniel",
        "Oz": "Hosea",
        "Jo": "Joel",
        "Am": "Amos",
        "Abd": "Obadiah",
        "Jon": "Jonah",
        "Mik": "Micah",
        "Nah": "Nahum",
        "Hab": "Habakkuk",
        "Szof": "Zephaniah",
        "Agg": "Haggai",
        "Zak": "Zechariah",
        "Mal": "Malachi",
        
        # Deuterocanonical books
        "Tob": "Tobit",
        "Judit": "Judith",
        "1Makk": "1 Maccabees",
        "2Makk": "2 Maccabees",
        "Bolcs": "Wisdom",
        "Sir": "Sirach",
        "Bar": "Baruch",
        "3Ezdr": "1 Esdras",
        "4Ezdr": "2 Esdras",
        "Man": "Prayer of Manasseh",
        
        # New Testament
        "Mt": "Matthew",
        "Mk": "Mark",
        "Lk": "Luke",
        "Jn": "John",
        "ApCsel": "Acts",
        "Rom": "Romans",
        "1Kor": "1 Corinthians",
        "2Kor": "2 Corinthians",
        "Gal": "Galatians",
        "Ef": "Ephesians",
        "Fil": "Philippians",
        "Kol": "Colossians",
        "1Tesz": "1 Thessalonians",
        "2Tesz": "2 Thessalonians",
        "1Tim": "1 Timothy",
        "2Tim": "2 Timothy",
        "Tit": "Titus",
        "Filem": "Philemon",
        "Zsid": "Hebrews",
        "Jak": "James",
        "1Pt": "1 Peter",
        "2Pt": "2 Peter",
        "1Jn": "1 John",
        "2Jn": "2 John",
        "3Jn": "3 John",
        "Jud": "Jude",
        "Jel": "Revelation"
    }
    
    # Standard Bible book ID to English name mapping (Protestant canon)
    BOOK_ID_MAPPING = {
        # Old Testament
        1: "Genesis", 2: "Exodus", 3: "Leviticus", 4: "Numbers", 5: "Deuteronomy",
        6: "Joshua", 7: "Judges", 8: "Ruth", 9: "1 Samuel", 10: "2 Samuel",
        11: "1 Kings", 12: "2 Kings", 13: "1 Chronicles", 14: "2 Chronicles",
        15: "Ezra", 16: "Nehemiah", 17: "Esther", 18: "Job", 19: "Psalms",
        20: "Proverbs", 21: "Ecclesiastes", 22: "Song of Songs", 23: "Isaiah",
        24: "Jeremiah", 25: "Lamentations", 26: "Ezekiel", 27: "Daniel",
        28: "Hosea", 29: "Joel", 30: "Amos", 31: "Obadiah", 32: "Jonah",
        33: "Micah", 34: "Nahum", 35: "Habakkuk", 36: "Zephaniah",
        37: "Haggai", 38: "Zechariah", 39: "Malachi",
        # New Testament  
        40: "Matthew", 41: "Mark", 42: "Luke", 43: "John", 44: "Acts",
        45: "Romans", 46: "1 Corinthians", 47: "2 Corinthians", 48: "Galatians",
        49: "Ephesians", 50: "Philippians", 51: "Colossians", 52: "1 Thessalonians",
        53: "2 Thessalonians", 54: "1 Timothy", 55: "2 Timothy", 56: "Titus",
        57: "Philemon", 58: "Hebrews", 59: "James", 60: "1 Peter", 61: "2 Peter",
        62: "1 John", 63: "2 John", 64: "3 John", 65: "Jude", 66: "Revelation"
    }
    
    # HTML filename to English book name mapping for Ukrainian Bible
    HTML_FILENAME_MAPPING = {
        # Old Testament
        "Genesis.htm": "Genesis", "Exodus.htm": "Exodus", "Leviticus.htm": "Leviticus",
        "Numbers.htm": "Numbers", "Deuteronomy.htm": "Deuteronomy", "Joshua.htm": "Joshua",
        "Judges.htm": "Judges", "Ruth.htm": "Ruth", "1Samuel.htm": "1 Samuel", "2Samuel.htm": "2 Samuel",
        "1Kings.htm": "1 Kings", "2Kings.htm": "2 Kings", "1Chronicles.htm": "1 Chronicles", 
        "2Chronicles.htm": "2 Chronicles", "Ezra.htm": "Ezra", "Nehemiah.htm": "Nehemiah",
        "Esther.htm": "Esther", "Job.htm": "Job", "Psalms.htm": "Psalms", "Proverbs.htm": "Proverbs",
        "Ecclesiastes.htm": "Ecclesiastes", "Song.htm": "Song of Songs", "Isaiah.htm": "Isaiah",
        "Jeremiah.htm": "Jeremiah", "Lamentations.htm": "Lamentations", "Ezekiel.htm": "Ezekiel",
        "Daniel.htm": "Daniel", "Hosea.htm": "Hosea", "Joel.htm": "Joel", "Amos.htm": "Amos",
        "Obadiah.htm": "Obadiah", "Jonah.htm": "Jonah", "Micah.htm": "Micah", "Nahum.htm": "Nahum",
        "Habakkuk.htm": "Habakkuk", "zephaniah.htm": "Zephaniah", "Haggai.htm": "Haggai",
        "Zechariah.htm": "Zechariah", "Malachi.htm": "Malachi",
        # New Testament
        "Matthew.htm": "Matthew", "Mark.htm": "Mark", "Luke.htm": "Luke", "John.htm": "John",
        "Acts.htm": "Acts", "Romans.htm": "Romans", "1Cor.htm": "1 Corinthians", "2Cor.htm": "2 Corinthians",
        "Galat.htm": "Galatians", "Ephes.htm": "Ephesians", "Philip.htm": "Philippians", 
        "Colos.htm": "Colossians", "1Thess.htm": "1 Thessalonians", "2Thess.htm": "2 Thessalonians",
        "1Tim.htm": "1 Timothy", "2Tim.htm": "2 Timothy", "Titus.htm": "Titus", "Philim.htm": "Philemon",
        "Hebrews.htm": "Hebrews", "James.htm": "James", "1Peter.htm": "1 Peter", "2Peter.htm": "2 Peter",
        "1John.htm": "1 John", "2John.htm": "2 John", "3John.htm": "3 John", "Jude.htm": "Jude", 
        "Rev.htm": "Revelation"
    }
    
    # SQLite book number to English name mapping (used for Bulgarian and Serbian)
    SQLITE_BOOK_MAPPING = {
        # Old Testament
        10: "Genesis", 20: "Exodus", 30: "Leviticus", 40: "Numbers", 50: "Deuteronomy",
        60: "Joshua", 70: "Judges", 80: "Ruth", 90: "1 Samuel", 100: "2 Samuel",
        110: "1 Kings", 120: "2 Kings", 130: "1 Chronicles", 140: "2 Chronicles",
        150: "Ezra", 160: "Nehemiah", 190: "Esther", 220: "Job", 230: "Psalms",
        240: "Proverbs", 250: "Ecclesiastes", 260: "Song of Songs", 290: "Isaiah",
        300: "Jeremiah", 310: "Lamentations", 330: "Ezekiel", 340: "Daniel",
        350: "Hosea", 360: "Joel", 370: "Amos", 380: "Obadiah", 390: "Jonah",
        400: "Micah", 410: "Nahum", 420: "Habakkuk", 430: "Zephaniah",
        440: "Haggai", 450: "Zechariah", 460: "Malachi",
        # Deuterocanonical books
        170: "Tobit", 180: "Judith", 165: "2 Esdras", 270: "Wisdom", 280: "Sirach", 
        315: "Baruch", 320: "Baruch", 305: "Song of the Three Children", 
        325: "Susanna", 345: "Bel and the Dragon",
        462: "1 Maccabees", 464: "2 Maccabees", 466: "3 Maccabees", 468: "1 Esdras",
        790: "Prayer of Manasseh",
        # New Testament  
        470: "Matthew", 480: "Mark", 490: "Luke", 500: "John",
        510: "Acts", 520: "Romans", 530: "1 Corinthians", 540: "2 Corinthians",
        550: "Galatians", 560: "Ephesians", 570: "Philippians", 580: "Colossians",
        590: "1 Thessalonians", 600: "2 Thessalonians", 610: "1 Timothy", 
        620: "2 Timothy", 630: "Titus", 640: "Philemon", 650: "Hebrews",
        660: "James", 670: "1 Peter", 680: "2 Peter", 690: "1 John",
        700: "2 John", 710: "3 John", 720: "Jude", 730: "Revelation"
    }
    
    def parse_kjv_hungarian_tsv(self, input_file: str, output_file: str = "texts.jsonl"):
        """
        Parse KJV Hungarian TSV format.
        Format: book_abbrev \t chapter \t verse \t text
        """
        input_path = self.sources_raw_dir / input_file
        output_path = self.sources_dir / output_file
        
        verses_processed = 0
        unknown_books = set()
        
        print(f"Processing {input_path}...")
        
        with open(input_path, 'r', encoding='utf-8') as infile, \
             open(output_path, 'w', encoding='utf-8') as outfile:
            
            reader = csv.reader(infile, delimiter='\t')
            
            for row in reader:
                if len(row) != 4:
                    print(f"Skipping malformed row: {row}")
                    continue
                
                book_abbrev, chapter_str, verse_str, text = row
                
                # Map Hungarian abbreviation to English book name
                book_name = self.HUNGARIAN_BOOK_MAPPING.get(book_abbrev)
                if not book_name:
                    unknown_books.add(book_abbrev)
                    book_name = book_abbrev  # Use abbreviation as fallback
                
                try:
                    chapter = int(chapter_str)
                    verse = int(verse_str)
                except ValueError:
                    print(f"Invalid chapter/verse numbers: {chapter_str}/{verse_str}")
                    continue
                
                # Clean the text from any markup
                cleaned_text = self.clean_verse_text(text)
                if not cleaned_text:
                    print(f"Skipping empty verse after cleaning: {book_name} {chapter}:{verse}")
                    continue
                
                verse_data = {
                    "book": book_name,
                    "chapter": chapter,
                    "verse": verse,
                    "text_en_kjv": cleaned_text
                }
                
                outfile.write(json.dumps(verse_data, ensure_ascii=False) + '\n')
                verses_processed += 1
                
                if verses_processed % 5000 == 0:
                    print(f"Processed {verses_processed} verses...")
        
        print(f"Successfully processed {verses_processed} verses")
        print(f"Output written to: {output_path}")
        
        if unknown_books:
            print(f"Warning: Unknown book abbreviations found: {sorted(unknown_books)}")
        
        return verses_processed
    
    def parse_standard_csv(self, input_file: str, translation_code: str, 
                          language: str, output_file: str = "texts.jsonl",
                          book_col: int = 0, chapter_col: int = 1, 
                          verse_col: int = 2, text_col: int = 3,
                          delimiter: str = ',', has_header: bool = False):
        """
        Parse standard CSV format with configurable columns.
        This method can be extended for other translation formats.
        """
        input_path = self.sources_raw_dir / input_file
        output_path = self.sources_dir / output_file
        
        verses_processed = 0
        text_column_name = f"text_{language}_{translation_code.lower()}"
        
        print(f"Processing {input_path}...")
        
        with open(input_path, 'r', encoding='utf-8') as infile, \
             open(output_path, 'w', encoding='utf-8') as outfile:
            
            reader = csv.reader(infile, delimiter=delimiter)
            
            # Skip header if present
            if has_header:
                next(reader)
            
            for row in reader:
                if len(row) <= max(book_col, chapter_col, verse_col, text_col):
                    print(f"Skipping malformed row: {row}")
                    continue
                
                book_name = row[book_col].strip()
                chapter_str = row[chapter_col].strip()
                verse_str = row[verse_col].strip()
                text = row[text_col].strip()
                
                try:
                    chapter = int(chapter_str)
                    verse = int(verse_str)
                except ValueError:
                    print(f"Invalid chapter/verse numbers: {chapter_str}/{verse_str}")
                    continue
                
                # Clean the text from any markup
                cleaned_text = self.clean_verse_text(text)
                if not cleaned_text:
                    print(f"Skipping empty verse after cleaning: {book_name} {chapter}:{verse}")
                    continue
                
                verse_data = {
                    "book": book_name,
                    "chapter": chapter,
                    "verse": verse,
                    text_column_name: cleaned_text
                }
                
                outfile.write(json.dumps(verse_data, ensure_ascii=False) + '\n')
                verses_processed += 1
                
                if verses_processed % 5000 == 0:
                    print(f"Processed {verses_processed} verses...")
        
        print(f"Successfully processed {verses_processed} verses")
        print(f"Output written to: {output_path}")
        
        return verses_processed
    
    def parse_json_format(self, input_file: str, translation_code: str, 
                         language: str, output_file: str = "texts.jsonl",
                         errors_file: str = "parsing_errors.log"):
        """
        Parse JSON format and merge with existing texts.jsonl.
        JSON structure: {"Translation": "...", "Books": [{"BookId": int, "Chapters": [...]}]}
        """
        input_path = self.sources_raw_dir / input_file
        output_path = self.sources_dir / output_file
        errors_path = self.sources_dir / errors_file
        
        text_column_name = f"text_{language}_{translation_code.lower()}"
        verses_processed = 0
        verses_added = 0
        verses_merged = 0
        errors = []
        
        print(f"Processing {input_path}...")
        
        # Load existing texts.jsonl data into a dictionary for fast lookup
        existing_data = {}
        temp_data = []
        
        if output_path.exists():
            print("Loading existing data...")
            with open(output_path, 'r', encoding='utf-8') as f:
                for line_num, line in enumerate(f, 1):
                    try:
                        verse = json.loads(line.strip())
                        key = (verse["book"], verse["chapter"], verse["verse"])
                        existing_data[key] = verse
                        temp_data.append(verse)
                    except (json.JSONDecodeError, KeyError) as e:
                        error_msg = f"Error reading existing data at line {line_num}: {e}"
                        errors.append(error_msg)
                        print(error_msg)
        
        # Load and parse JSON
        with open(input_path, 'r', encoding='utf-8') as f:
            bible_data = json.load(f)
        
        # Process each book
        for book_data in bible_data.get("Books", []):
            book_id = book_data.get("BookId")
            book_name = self.BOOK_ID_MAPPING.get(book_id)
            
            if not book_name:
                error_msg = f"Unknown book ID: {book_id}"
                errors.append(error_msg)
                print(error_msg)
                continue
            
            # Process chapters
            for chapter_data in book_data.get("Chapters", []):
                chapter = chapter_data.get("ChapterId")
                
                if not chapter:
                    error_msg = f"Missing chapter ID in book {book_name}"
                    errors.append(error_msg)
                    continue
                
                # Process verses
                for verse_data in chapter_data.get("Verses", []):
                    verse_num = verse_data.get("VerseId")
                    text = verse_data.get("Text", "").strip()
                    
                    if not verse_num or not text:
                        error_msg = f"Missing verse ID or text in {book_name} {chapter}:{verse_num}"
                        errors.append(error_msg)
                        continue
                    
                    # Clean the text from any markup
                    cleaned_text = self.clean_verse_text(text)
                    if not cleaned_text:
                        error_msg = f"Empty text after cleaning in {book_name} {chapter}:{verse_num}"
                        errors.append(error_msg)
                        continue
                    
                    key = (book_name, chapter, verse_num)
                    verses_processed += 1
                    
                    if key in existing_data:
                        # Merge with existing verse
                        existing_data[key][text_column_name] = cleaned_text
                        verses_merged += 1
                    else:
                        # Create new verse entry
                        verse_entry = {
                            "book": book_name,
                            "chapter": chapter,
                            "verse": verse_num,
                            text_column_name: cleaned_text
                        }
                        existing_data[key] = verse_entry
                        verses_added += 1
                    
                    if verses_processed % 5000 == 0:
                        print(f"Processed {verses_processed} verses...")
        
        # Write updated data back to file
        print("Writing updated data...")
        with open(output_path, 'w', encoding='utf-8') as f:
            # Sort by book order, then chapter, then verse
            sorted_keys = sorted(existing_data.keys(), key=lambda x: (
                list(self.BOOK_ID_MAPPING.values()).index(x[0]) if x[0] in self.BOOK_ID_MAPPING.values() else 999,
                x[1], x[2]
            ))
            
            for key in sorted_keys:
                f.write(json.dumps(existing_data[key], ensure_ascii=False) + '\n')
        
        # Write errors to log file
        if errors:
            with open(errors_path, 'w', encoding='utf-8') as f:
                f.write(f"Parsing errors for {input_file}\n")
                f.write(f"Timestamp: {json.dumps({'timestamp': __import__('datetime').datetime.now().isoformat()})}\n\n")
                for error in errors:
                    f.write(error + '\n')
            print(f"Wrote {len(errors)} errors to {errors_path}")
        
        print(f"Successfully processed {verses_processed} verses")
        print(f"Merged {verses_merged} verses with existing data")
        print(f"Added {verses_added} new verses")
        print(f"Output written to: {output_path}")
        
        return verses_processed, verses_merged, verses_added
    
    def parse_ukrainian_html(self, input_dir: str = "sources_raw/ukr", 
                            translation_code: str = "UKR", language: str = "uk",
                            output_file: str = "texts.jsonl", errors_file: str = "parsing_errors.log"):
        """
        Parse Ukrainian HTML files and merge with existing texts.jsonl.
        HTML structure: <H1>BookName Chapter</H1> followed by <SUP>verse</SUP>text<BR>
        """
        input_path = Path(input_dir)
        output_path = self.sources_dir / output_file
        errors_path = self.sources_dir / errors_file
        
        text_column_name = f"text_{language}_{translation_code.lower()}"
        verses_processed = 0
        verses_added = 0
        verses_merged = 0
        errors = []
        
        print(f"Processing Ukrainian HTML files from {input_path}...")
        
        # Load existing texts.jsonl data into a dictionary for fast lookup
        existing_data = {}
        
        if output_path.exists():
            print("Loading existing data...")
            with open(output_path, 'r', encoding='utf-8') as f:
                for line_num, line in enumerate(f, 1):
                    try:
                        verse = json.loads(line.strip())
                        key = (verse["book"], verse["chapter"], verse["verse"])
                        existing_data[key] = verse
                    except (json.JSONDecodeError, KeyError) as e:
                        error_msg = f"Error reading existing data at line {line_num}: {e}"
                        errors.append(error_msg)
                        print(error_msg)
        
        # Process each HTML file
        html_files = list(input_path.glob("*.htm"))
        print(f"Found {len(html_files)} HTML files")
        
        for html_file in html_files:
            filename = html_file.name
            book_name = self.HTML_FILENAME_MAPPING.get(filename)
            
            if not book_name:
                error_msg = f"Unknown HTML file: {filename}"
                errors.append(error_msg)
                print(error_msg)
                continue
            
            try:
                # Read file with Windows-1251 encoding
                with open(html_file, 'r', encoding='windows-1251') as f:
                    content = f.read()
                
                # Extract chapters using H1 tags
                chapter_matches = re.findall(r'<H1>[^<]*?(\d+)</H1>', content, re.IGNORECASE)
                
                if not chapter_matches:
                    error_msg = f"No chapters found in {filename}"
                    errors.append(error_msg)
                    continue
                
                # Split content by H1 tags to get individual chapters
                chapter_sections = re.split(r'<H1>[^<]*?\d+</H1>', content, flags=re.IGNORECASE)[1:]
                
                for i, (chapter_str, chapter_content) in enumerate(zip(chapter_matches, chapter_sections)):
                    chapter_num = int(chapter_str)
                    
                    # Find all verses in this chapter
                    verse_pattern = r'<SUP>(\d+)</SUP>\s*(.*?)<BR>'
                    verse_matches = re.findall(verse_pattern, chapter_content, re.IGNORECASE | re.DOTALL)
                    
                    for verse_str, verse_text in verse_matches:
                        verse_num = int(verse_str)
                        # Clean up verse text using the universal cleaner
                        clean_text = self.clean_verse_text(verse_text)
                        
                        if not clean_text:
                            continue
                        
                        key = (book_name, chapter_num, verse_num)
                        verses_processed += 1
                        
                        if key in existing_data:
                            # Merge with existing verse
                            existing_data[key][text_column_name] = clean_text
                            verses_merged += 1
                        else:
                            # Create new verse entry
                            verse_entry = {
                                "book": book_name,
                                "chapter": chapter_num,
                                "verse": verse_num,
                                text_column_name: clean_text
                            }
                            existing_data[key] = verse_entry
                            verses_added += 1
                        
                        if verses_processed % 2000 == 0:
                            print(f"Processed {verses_processed} verses...")
            
            except Exception as e:
                error_msg = f"Error processing {filename}: {e}"
                errors.append(error_msg)
                print(error_msg)
        
        # Write updated data back to file
        print("Writing updated data...")
        with open(output_path, 'w', encoding='utf-8') as f:
            # Sort by book order, then chapter, then verse
            sorted_keys = sorted(existing_data.keys(), key=lambda x: (
                list(self.BOOK_ID_MAPPING.values()).index(x[0]) if x[0] in self.BOOK_ID_MAPPING.values() else 999,
                x[1], x[2]
            ))
            
            for key in sorted_keys:
                f.write(json.dumps(existing_data[key], ensure_ascii=False) + '\n')
        
        # Write errors to log file if any
        if errors:
            with open(errors_path, 'a', encoding='utf-8') as f:
                f.write(f"\nParsing errors for Ukrainian HTML files\n")
                f.write(f"Timestamp: {json.dumps({'timestamp': __import__('datetime').datetime.now().isoformat()})}\n\n")
                for error in errors:
                    f.write(error + '\n')
            print(f"Wrote {len(errors)} errors to {errors_path}")
        
        print(f"Successfully processed {verses_processed} verses")
        print(f"Merged {verses_merged} verses with existing data")
        print(f"Added {verses_added} new verses")
        print(f"Output written to: {output_path}")
        
        return verses_processed, verses_merged, verses_added
    
    def parse_sqlite_format(self, input_file: str, translation_code: str, 
                           language: str, output_file: str = "texts.jsonl",
                           errors_file: str = "parsing_errors.log"):
        """
        Parse SQLite format and merge with existing texts.jsonl.
        Expected tables: info, books, verses
        """
        input_path = self.sources_raw_dir / input_file
        output_path = self.sources_dir / output_file
        errors_path = self.sources_dir / errors_file
        
        text_column_name = f"text_{language}_{translation_code.lower()}"
        verses_processed = 0
        verses_added = 0
        verses_merged = 0
        errors = []
        
        print(f"Processing SQLite file {input_path}...")
        
        # Load existing texts.jsonl data into a dictionary for fast lookup
        existing_data = {}
        
        if output_path.exists():
            print("Loading existing data...")
            with open(output_path, 'r', encoding='utf-8') as f:
                for line_num, line in enumerate(f, 1):
                    try:
                        verse = json.loads(line.strip())
                        key = (verse["book"], verse["chapter"], verse["verse"])
                        existing_data[key] = verse
                    except (json.JSONDecodeError, KeyError) as e:
                        error_msg = f"Error reading existing data at line {line_num}: {e}"
                        errors.append(error_msg)
                        print(error_msg)
        
        try:
            # Connect to SQLite database
            conn = sqlite3.connect(input_path)
            cursor = conn.cursor()
            
            # Get translation info
            cursor.execute("SELECT name, value FROM info")
            info_data = dict(cursor.fetchall())
            print(f"Translation info: {info_data.get('description', 'Unknown')}")
            
            # Process verses
            cursor.execute("""
                SELECT v.book_number, v.chapter, v.verse, v.text 
                FROM verses v
                ORDER BY v.book_number, v.chapter, v.verse
            """)
            
            for book_number, chapter, verse, text in cursor:
                book_name = self.SQLITE_BOOK_MAPPING.get(book_number)
                
                if not book_name:
                    error_msg = f"Unknown book number: {book_number}"
                    errors.append(error_msg)
                    continue
                
                if not text or not text.strip():
                    error_msg = f"Empty text in {book_name} {chapter}:{verse}"
                    errors.append(error_msg)
                    continue
                
                # Clean the text from HTML tags and markup
                cleaned_text = self.clean_verse_text(text)
                if not cleaned_text:
                    error_msg = f"Empty text after cleaning in {book_name} {chapter}:{verse}"
                    errors.append(error_msg)
                    continue
                
                key = (book_name, chapter, verse)
                verses_processed += 1
                
                if key in existing_data:
                    # Merge with existing verse
                    existing_data[key][text_column_name] = cleaned_text
                    verses_merged += 1
                else:
                    # Create new verse entry
                    verse_entry = {
                        "book": book_name,
                        "chapter": chapter,
                        "verse": verse,
                        text_column_name: cleaned_text
                    }
                    existing_data[key] = verse_entry
                    verses_added += 1
                
                if verses_processed % 5000 == 0:
                    print(f"Processed {verses_processed} verses...")
            
            conn.close()
            
        except Exception as e:
            error_msg = f"Error processing SQLite file: {e}"
            errors.append(error_msg)
            print(error_msg)
            return 0, 0, 0
        
        # Write updated data back to file
        print("Writing updated data...")
        with open(output_path, 'w', encoding='utf-8') as f:
            # Sort by book order, then chapter, then verse
            sorted_keys = sorted(existing_data.keys(), key=lambda x: (
                list(self.BOOK_ID_MAPPING.values()).index(x[0]) if x[0] in self.BOOK_ID_MAPPING.values() else 999,
                x[1], x[2]
            ))
            
            for key in sorted_keys:
                f.write(json.dumps(existing_data[key], ensure_ascii=False) + '\n')
        
        # Write errors to log file if any
        if errors:
            with open(errors_path, 'a', encoding='utf-8') as f:
                f.write(f"\nParsing errors for {input_file}\n")
                f.write(f"Timestamp: {json.dumps({'timestamp': __import__('datetime').datetime.now().isoformat()})}\n\n")
                for error in errors:
                    f.write(error + '\n')
            print(f"Wrote {len(errors)} errors to {errors_path}")
        
        print(f"Successfully processed {verses_processed} verses")
        print(f"Merged {verses_merged} verses with existing data")
        print(f"Added {verses_added} new verses")
        print(f"Output written to: {output_path}")
        
        return verses_processed, verses_merged, verses_added
    
    def update_metadata(self, text_column: str, language: str, language_name: str, 
                       translation: str, translation_full_name: str, 
                       description: str, year: Optional[int] = None, 
                       source_file: Optional[str] = None, verses_count: Optional[int] = None,
                       coverage_info: Optional[Dict] = None, notes: Optional[str] = None):
        """
        Update metadata file with information about text columns.
        """
        metadata_path = self.sources_dir / "metadata.json"
        
        # Load existing metadata or create new
        if metadata_path.exists():
            with open(metadata_path, 'r', encoding='utf-8') as f:
                metadata = json.load(f)
        else:
            metadata = {"columns": {}}
        
        # Add new column metadata
        metadata["columns"][text_column] = {
            "language": language,
            "language_name": language_name,
            "translation": translation,
            "translation_full_name": translation_full_name,
            "description": description
        }
        
        if year:
            metadata["columns"][text_column]["year"] = year
            
        if source_file:
            metadata["columns"][text_column]["source"] = source_file
            
        if verses_count:
            metadata["columns"][text_column]["verses_count"] = verses_count
            
        if coverage_info:
            metadata["columns"][text_column]["coverage"] = coverage_info
            
        if notes:
            metadata["columns"][text_column]["notes"] = notes
        
        # Write updated metadata
        with open(metadata_path, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, ensure_ascii=False, indent=2)
        
        print(f"Updated metadata for column: {text_column}")
    
    @staticmethod
    def clean_verse_text(text: str) -> str:
        """
        Clean verse text from HTML tags, footnotes, and markup.
        Removes: <tag>, <tag attr>, <f>footnotes</f>, <pb/>, Strong's numbers, etc.
        """
        if not text:
            return text
            
        # Remove HTML/XML tags (including self-closing tags)
        import re
        
        # Remove various markup patterns
        patterns = [
            r'<pb\s*/?>',                    # Page breaks: <pb/>, <pb />
            r'<f>[^<]*</f>',                 # Footnotes: <f>[1]</f>, <f>ⓐ</f>
            r'<S>\d+</S>',                   # Strong's numbers: <S>7225</S>
            r'<sup>\d+</sup>',               # Superscript numbers
            r'<[^>]+>',                      # Any remaining HTML/XML tags
        ]
        
        cleaned_text = text
        for pattern in patterns:
            cleaned_text = re.sub(pattern, '', cleaned_text)
        
        # Clean up extra whitespace
        cleaned_text = re.sub(r'\s+', ' ', cleaned_text).strip()
        
        return cleaned_text
    
    def analyze_coverage(self, text_column: str, output_file: str = "texts.jsonl"):
        """
        Analyze book coverage for a specific translation column.
        Returns coverage statistics and missing books.
        """
        output_path = self.sources_dir / output_file
        
        if not output_path.exists():
            return None
        
        # Standard 66-book Protestant canon
        standard_books = list(self.BOOK_ID_MAPPING.values())
        found_books = set()
        verse_count = 0
        
        with open(output_path, 'r', encoding='utf-8') as f:
            for line in f:
                try:
                    verse = json.loads(line.strip())
                    if text_column in verse:
                        found_books.add(verse["book"])
                        verse_count += 1
                except json.JSONDecodeError:
                    continue
        
        missing_books = set(standard_books) - found_books
        extra_books = found_books - set(standard_books)
        
        coverage_percent = (len(found_books & set(standard_books)) / len(standard_books)) * 100
        
        coverage_info = {
            "total_verses": verse_count,
            "books_found": len(found_books),
            "books_missing": len(missing_books),
            "coverage_percent": round(coverage_percent, 1),
            "canonical_books": len(found_books & set(standard_books)),
            "extra_books": len(extra_books)
        }
        
        notes = []
        if missing_books:
            missing_list = sorted(list(missing_books))
            if len(missing_list) <= 5:
                notes.append(f"Missing books: {', '.join(missing_list)}")
            else:
                notes.append(f"Missing {len(missing_list)} books: {', '.join(missing_list[:3])}, ...")
        
        if extra_books:
            extra_list = sorted(list(extra_books))
            if len(extra_list) <= 3:
                notes.append(f"Extra books: {', '.join(extra_list)}")
            else:
                notes.append(f"Contains {len(extra_list)} deuterocanonical/extra books")
        
        if coverage_percent == 100:
            notes.append("Complete Protestant canon")
        elif coverage_percent >= 95:
            notes.append("Nearly complete canon")
        elif coverage_percent < 70:
            notes.append("Incomplete canon")
            
        notes_text = "; ".join(notes) if notes else None
        
        return coverage_info, notes_text


def main():
    """Main function to demonstrate usage."""
    parser = BibleParser()
    
    # SQLite Bible files configuration
    sqlite_bibles = [
        {
            "filename": "BSB.SQLite3",
            "translation_code": "BSB", 
            "language": "bg",
            "language_name": "Bulgarian",
            "translation_full_name": "Bulgarian Synodal Bible",
            "description": "Bulgarian Synodal Bible translation (1924)",
            "year": 1924
        },
        {
            "filename": "Sfilos.SQLite3", 
            "translation_code": "SFILOS",
            "language": "el", 
            "language_name": "Modern Greek",
            "translation_full_name": "Modern Greek Bible (Sfilos)",
            "description": "Modern Greek Bible translation by Sfilos (1994)",
            "year": 1994
        },
        {
            "filename": "belarus.BBS.SQLite3",
            "translation_code": "BBS",
            "language": "be",
            "language_name": "Belarusian", 
            "translation_full_name": "Belarusian Bible (Siomukha)",
            "description": "Belarusian Bible translation by Vasil Siomukha (2002)",
            "year": 2002
        },
        {
            "filename": "chech.BKR.SQLite3",
            "translation_code": "BKR", 
            "language": "cs",
            "language_name": "Czech",
            "translation_full_name": "Bible Kralická",
            "description": "Czech Bible Kralická translation (1613)",
            "year": 1613
        },
        {
            "filename": "finland.FI'1938.SQLite3",
            "translation_code": "FI1938",
            "language": "fi",
            "language_name": "Finnish",
            "translation_full_name": "Finnish Bible (Kirkkoraamattu)", 
            "description": "Finnish Bible Kirkkoraamattu (1933-1938)",
            "year": 1938
        },
        {
            "filename": "france.LSG.SQLite3",
            "translation_code": "LSG",
            "language": "fr", 
            "language_name": "French",
            "translation_full_name": "La Bible Segond",
            "description": "French Bible translation by Louis Segond (1910)",
            "year": 1910
        },
        {
            "filename": "german.LUTD.SQLite3",
            "translation_code": "LUTD",
            "language": "de",
            "language_name": "German",
            "translation_full_name": "Lutherbibel",
            "description": "German Lutheran Bible translation (1912)",
            "year": 1912
        },
        {
            "filename": "italian.CEI.SQLite3",
            "translation_code": "CEI", 
            "language": "it",
            "language_name": "Italian",
            "translation_full_name": "Italian Bible (CEI)",
            "description": "Italian Bible by Conferenza Episcopale Italiana (1978)",
            "year": 1978
        },
        {
            "filename": "makedonian.MK'2006.SQLite3",
            "translation_code": "MK2006",
            "language": "mk",
            "language_name": "Macedonian",
            "translation_full_name": "Macedonian Standard Bible", 
            "description": "Macedonian Bible Sveto Pismo: Standardna Biblija (2006)",
            "year": 2006
        },
        {
            "filename": "new-international.NIV'78.SQLite3",
            "translation_code": "NIV78",
            "language": "en",
            "language_name": "English",
            "translation_full_name": "New International Version",
            "description": "English New International Version translation (1978)",
            "year": 1978
        },
        {
            "filename": "nietherlands.DSV+.SQLite3", 
            "translation_code": "DSV",
            "language": "nl",
            "language_name": "Dutch",
            "translation_full_name": "Statenvertaling Bijbel",
            "description": "Dutch Statenvertaling Bible translation (1619)",
            "year": 1619
        },
        {
            "filename": "romanian.VBA.SQLite3",
            "translation_code": "VBA",
            "language": "ro",
            "language_name": "Romanian", 
            "translation_full_name": "Romanian Bible (Anania)",
            "description": "Romanian Bible Versiunea Bartolomeu Anania (2001)",
            "year": 2001
        },
        {
            "filename": "spain.RV1909.SQLite3",
            "translation_code": "RV1909",
            "language": "es",
            "language_name": "Spanish",
            "translation_full_name": "Biblia Reina Valera 1909",
            "description": "Spanish Bible Reina Valera translation (1909)",
            "year": 1909
        },
        {
            "filename": "srbski.SDK-C.SQLite3",
            "translation_code": "SDK",
            "language": "sr", 
            "language_name": "Serbian",
            "translation_full_name": "Serbian Bible (Karadzic)",
            "description": "Serbian Bible translation by Vuk Stefanovic Karadzic (1865)",
            "year": 1865
        },
        {
            "filename": "sweden.KXII.SQLite3",
            "translation_code": "KXII",
            "language": "sv",
            "language_name": "Swedish",
            "translation_full_name": "Karl XII:s Bibel",
            "description": "Swedish Bible Karl XII:s bibel (1873)",
            "year": 1873
        },
        {
            "filename": "vulgata.CVUL.SQLite3",
            "translation_code": "CVUL", 
            "language": "la",
            "language_name": "Latin",
            "translation_full_name": "Vulgata Clementina",
            "description": "Latin Vulgate Clementina translation (1591)",
            "year": 1591
        }
    ]
    
    # Parse KJV Hungarian TSV file
    if (Path("sources_raw") / "KJV_m.tsv").exists():
        verses_processed = parser.parse_kjv_hungarian_tsv("KJV_m.tsv")
        coverage_info, notes = parser.analyze_coverage("text_en_kjv")
        parser.update_metadata(
            text_column="text_en_kjv",
            language="en",
            language_name="English",
            translation="KJV", 
            translation_full_name="King James Version",
            description="English translation of the Bible, King James Version (1611)",
            year=1611,
            source_file="sources_raw/KJV_m.tsv",
            verses_count=verses_processed,
            coverage_info=coverage_info,
            notes=notes
        )
    else:
        print("KJV_m.tsv not found in sources_raw directory")
    
    # Parse Russian Synodal Translation JSON
    if (Path("sources_raw") / "rst.json").exists():
        processed, merged, added = parser.parse_json_format("rst.json", "RST", "ru")
        coverage_info, notes = parser.analyze_coverage("text_ru_rst")
        parser.update_metadata(
            text_column="text_ru_rst",
            language="ru", 
            language_name="Russian",
            translation="RST",
            translation_full_name="Russian Synodal Translation",
            description="Russian Synodal Bible translation (1876)",
            year=1876,
            source_file="sources_raw/rst.json",
            verses_count=processed,
            coverage_info=coverage_info,
            notes=notes
        )
        print(f"RST processing summary: {processed} total, {merged} merged, {added} added")
    else:
        print("rst.json not found in sources_raw directory")
    
    # Parse Ukrainian HTML files
    if (Path("sources_raw/ukr")).exists() and any(Path("sources_raw/ukr").glob("*.htm")):
        processed, merged, added = parser.parse_ukrainian_html()
        coverage_info, notes = parser.analyze_coverage("text_uk_ukr")
        parser.update_metadata(
            text_column="text_uk_ukr",
            language="uk",
            language_name="Ukrainian", 
            translation="UKR",
            translation_full_name="Ukrainian Bible (Ogienko Translation)",
            description="Ukrainian Bible translation by Ivan Ogienko (1962)",
            year=1962,
            source_file="sources_raw/ukr/*.htm",
            verses_count=processed,
            coverage_info=coverage_info,
            notes=notes
        )
        print(f"Ukrainian processing summary: {processed} total, {merged} merged, {added} added")
    else:
        print("Ukrainian HTML files not found in sources_raw/ukr directory")
    
    # Process all SQLite Bible files
    for bible_config in sqlite_bibles:
        filename = bible_config["filename"] 
        if (Path("sources_raw") / filename).exists():
            try:
                processed, merged, added = parser.parse_sqlite_format(
                    filename, 
                    bible_config["translation_code"], 
                    bible_config["language"]
                )
                
                text_column = f"text_{bible_config['language']}_{bible_config['translation_code'].lower()}"
                coverage_info, notes = parser.analyze_coverage(text_column)
                
                parser.update_metadata(
                    text_column=text_column,
                    language=bible_config["language"],
                    language_name=bible_config["language_name"],
                    translation=bible_config["translation_code"],
                    translation_full_name=bible_config["translation_full_name"], 
                    description=bible_config["description"],
                    year=bible_config["year"],
                    source_file=f"sources_raw/{filename}",
                    verses_count=processed,
                    coverage_info=coverage_info,
                    notes=notes
                )
                
                print(f"{bible_config['language_name']} ({bible_config['translation_code']}) processing: {processed} total, {merged} merged, {added} added")
                
            except Exception as e:
                print(f"ERROR processing {filename}: {e}")
        else:
            print(f"Warning: {filename} not found")
    
    # Example of how to add other translations:
    # parser.parse_standard_csv("some_bible.csv", "ESV", "en", 
    #                          book_col=0, chapter_col=1, verse_col=2, text_col=3,
    #                          delimiter=",", has_header=True)
    # parser.update_metadata("text_en_esv", "en", "English", "ESV", 
    #                       "English Standard Version", 
    #                       "English Standard Version (2001)", year=2001)


if __name__ == "__main__":
    main()