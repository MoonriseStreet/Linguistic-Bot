#!/usr/bin/env python3
"""
Linguistic analysis script for Bible verses.
Analyzes only English KJV translation using spaCy NLP.
Run this after parsing.py to add linguistic metrics.
"""

import json
import re
from pathlib import Path
from typing import Dict, Any, Set
import time

try:
    import spacy
    from spacy.lang.en import English
except ImportError:
    print("Installing required packages...")
    import subprocess
    subprocess.run(["pip", "install", "spacy"], check=True)
    subprocess.run(["python", "-m", "spacy", "download", "en_core_web_sm"], check=True)
    import spacy
    from spacy.lang.en import English


class BibleLinguisticAnalyzer:
    """Analyzes linguistic features of Bible verses using spaCy."""
    
    def __init__(self, sources_dir: str = "sources"):
        self.sources_dir = Path(sources_dir)
        
        print("Loading spaCy English model...")
        try:
            self.nlp = spacy.load("en_core_web_sm")
        except OSError:
            print("English model not found. Installing...")
            import subprocess
            subprocess.run(["python", "-m", "spacy", "download", "en_core_web_sm"], check=True)
            self.nlp = spacy.load("en_core_web_sm")
        
        # Words related to God/divinity
        self.divine_words = {
            'god', 'lord', 'jehovah', 'yahweh', 'almighty', 'creator', 
            'father', 'spirit', 'holy'
        }
        
        # Words related to Jesus/Christ
        self.christ_words = {
            'jesus', 'christ', 'saviour', 'savior', 'messiah', 'son', 
            'lamb', 'shepherd', 'master', 'rabbi'
        }
        
        # Function words (articles, prepositions, conjunctions, etc.)
        self.function_words = {
            'a', 'an', 'the', 'and', 'or', 'but', 'if', 'then', 'than', 'of', 'in', 'to', 
            'for', 'with', 'on', 'at', 'by', 'from', 'about', 'into', 'through', 'during',
            'before', 'after', 'above', 'below', 'up', 'down', 'out', 'off', 'over', 'under',
            'again', 'further', 'then', 'once', 'here', 'there', 'when', 'where', 'why', 'how',
            'all', 'any', 'both', 'each', 'few', 'more', 'most', 'other', 'some', 'such',
            'no', 'nor', 'not', 'only', 'own', 'same', 'so', 'than', 'too', 'very',
            'can', 'will', 'just', 'should', 'now', 'i', 'me', 'my', 'myself', 'we', 'our',
            'ours', 'ourselves', 'you', 'your', 'yours', 'yourself', 'yourselves', 'he', 'him',
            'his', 'himself', 'she', 'her', 'hers', 'herself', 'it', 'its', 'itself', 'they',
            'them', 'their', 'theirs', 'themselves', 'what', 'which', 'who', 'whom', 'this',
            'that', 'these', 'those', 'am', 'is', 'are', 'was', 'were', 'be', 'been', 'being',
            'have', 'has', 'had', 'having', 'do', 'does', 'did', 'doing', 'would', 'could',
            'should', 'ought', 'might', 'must', 'shall', 'may'
        }

    def analyze_verse(self, text: str) -> Dict[str, Any]:
        """
        Analyze a single verse text and return linguistic metrics.
        """
        if not text or not text.strip():
            return self._empty_analysis()
        
        # Basic text statistics
        text_clean = text.strip()
        char_count = len(text_clean)
        char_count_no_spaces = len(text_clean.replace(' ', ''))
        
        # Process with spaCy
        doc = self.nlp(text_clean)
        
        # Word counts
        words = [token.text.lower() for token in doc if token.is_alpha]
        word_count = len(words)
        
        # Content words (non-function words)
        content_words = [word for word in words if word not in self.function_words]
        content_word_count = len(content_words)
        
        # POS tag counts
        pos_counts = {
            'proper_nouns': 0,      # PROPN
            'common_nouns': 0,      # NOUN
            'verbs': 0,             # VERB
            'adjectives': 0,        # ADJ
        }
        
        proper_nouns = []
        
        for token in doc:
            if token.is_alpha:
                if token.pos_ == 'PROPN':
                    pos_counts['proper_nouns'] += 1
                    proper_nouns.append(token.text)
                elif token.pos_ == 'NOUN':
                    pos_counts['common_nouns'] += 1
                elif token.pos_ == 'VERB':
                    pos_counts['verbs'] += 1
                elif token.pos_ == 'ADJ':
                    pos_counts['adjectives'] += 1
        
        # Divine/religious word detection
        words_set = set(words)
        has_divine = bool(words_set & self.divine_words)
        has_christ = bool(words_set & self.christ_words)
        
        # Specific word detection
        divine_words_found = list(words_set & self.divine_words)
        christ_words_found = list(words_set & self.christ_words)
        
        return {
            # Basic counts
            'char_count': char_count,
            'char_count_no_spaces': char_count_no_spaces,
            'word_count': word_count,
            'content_word_count': content_word_count,
            
            # POS counts
            'proper_nouns': pos_counts['proper_nouns'],
            'common_nouns': pos_counts['common_nouns'],
            'verbs': pos_counts['verbs'],
            'adjectives': pos_counts['adjectives'],
            
            # Religious content
            'has_divine_words': has_divine,
            'has_christ_words': has_christ,
            'divine_words_found': divine_words_found,
            'christ_words_found': christ_words_found,
            
            # Additional info
            'proper_nouns_list': proper_nouns,
        }

    def _empty_analysis(self) -> Dict[str, Any]:
        """Return empty analysis for missing or empty text."""
        return {
            'char_count': 0,
            'char_count_no_spaces': 0,
            'word_count': 0,
            'content_word_count': 0,
            'proper_nouns': 0,
            'common_nouns': 0,
            'verbs': 0,
            'adjectives': 0,
            'has_divine_words': False,
            'has_christ_words': False,
            'divine_words_found': [],
            'christ_words_found': [],
            'proper_nouns_list': [],
        }

    def analyze_bible_file(self, input_file: str = "texts.jsonl", 
                          output_file: str = "texts_analyzed.jsonl"):
        """
        Analyze all verses in the Bible file and add linguistic data.
        """
        input_path = self.sources_dir / input_file
        output_path = self.sources_dir / output_file
        
        if not input_path.exists():
            raise FileNotFoundError(f"Input file not found: {input_path}")
        
        print(f"Starting linguistic analysis of {input_path}")
        print("This will take several minutes...")
        
        verses_processed = 0
        verses_with_kjv = 0
        start_time = time.time()
        
        with open(input_path, 'r', encoding='utf-8') as infile, \
             open(output_path, 'w', encoding='utf-8') as outfile:
            
            for line_num, line in enumerate(infile, 1):
                try:
                    verse_data = json.loads(line.strip())
                    
                    # Check if verse has KJV text
                    kjv_text = verse_data.get('text_en_kjv')
                    if kjv_text:
                        # Analyze the KJV text
                        analysis = self.analyze_verse(kjv_text)
                        
                        # Add analysis to verse data with kjv_ prefix
                        for key, value in analysis.items():
                            verse_data[f'kjv_{key}'] = value
                        
                        verses_with_kjv += 1
                    else:
                        # Add empty analysis for verses without KJV
                        empty_analysis = self._empty_analysis()
                        for key, value in empty_analysis.items():
                            verse_data[f'kjv_{key}'] = value
                    
                    # Write updated verse
                    outfile.write(json.dumps(verse_data, ensure_ascii=False) + '\n')
                    verses_processed += 1
                    
                    # Progress reporting
                    if verses_processed % 1000 == 0:
                        elapsed = time.time() - start_time
                        rate = verses_processed / elapsed
                        print(f"Processed {verses_processed} verses ({verses_with_kjv} with KJV) "
                              f"- {rate:.1f} verses/sec")
                
                except json.JSONDecodeError as e:
                    print(f"Error parsing line {line_num}: {e}")
                    continue
                except Exception as e:
                    print(f"Error processing line {line_num}: {e}")
                    continue
        
        elapsed = time.time() - start_time
        print(f"\nAnalysis complete!")
        print(f"Processed {verses_processed} total verses")
        print(f"Analyzed {verses_with_kjv} verses with KJV text")
        print(f"Time elapsed: {elapsed:.1f} seconds ({verses_processed/elapsed:.1f} verses/sec)")
        print(f"Output written to: {output_path}")
        
        return verses_processed, verses_with_kjv

    def generate_analysis_summary(self, input_file: str = "texts_analyzed.jsonl"):
        """
        Generate summary statistics of the linguistic analysis.
        """
        input_path = self.sources_dir / input_file
        
        if not input_path.exists():
            print(f"Analyzed file not found: {input_path}")
            return
        
        print("Generating linguistic analysis summary...")
        
        total_verses = 0
        kjv_verses = 0
        
        # Aggregate statistics
        stats = {
            'total_words': 0,
            'total_content_words': 0,
            'verses_with_divine': 0,
            'verses_with_christ': 0,
            'total_proper_nouns': 0,
            'total_common_nouns': 0,
            'total_verbs': 0,
            'total_adjectives': 0,
            'divine_words_freq': {},
            'christ_words_freq': {},
        }
        
        with open(input_path, 'r', encoding='utf-8') as f:
            for line in f:
                try:
                    verse = json.loads(line.strip())
                    total_verses += 1
                    
                    if verse.get('text_en_kjv'):
                        kjv_verses += 1
                        
                        # Aggregate stats
                        stats['total_words'] += verse.get('kjv_word_count', 0)
                        stats['total_content_words'] += verse.get('kjv_content_word_count', 0)
                        stats['total_proper_nouns'] += verse.get('kjv_proper_nouns', 0)
                        stats['total_common_nouns'] += verse.get('kjv_common_nouns', 0)
                        stats['total_verbs'] += verse.get('kjv_verbs', 0)
                        stats['total_adjectives'] += verse.get('kjv_adjectives', 0)
                        
                        if verse.get('kjv_has_divine_words'):
                            stats['verses_with_divine'] += 1
                            
                        if verse.get('kjv_has_christ_words'):
                            stats['verses_with_christ'] += 1
                        
                        # Word frequency
                        for word in verse.get('kjv_divine_words_found', []):
                            stats['divine_words_freq'][word] = stats['divine_words_freq'].get(word, 0) + 1
                            
                        for word in verse.get('kjv_christ_words_found', []):
                            stats['christ_words_freq'][word] = stats['christ_words_freq'].get(word, 0) + 1
                
                except json.JSONDecodeError:
                    continue
        
        # Print summary
        print(f"\n📊 LINGUISTIC ANALYSIS SUMMARY")
        print(f"=" * 50)
        print(f"Total verses in database: {total_verses:,}")
        print(f"Verses with KJV text: {kjv_verses:,}")
        print(f"Coverage: {kjv_verses/total_verses*100:.1f}%")
        print()
        print(f"📝 WORD STATISTICS:")
        print(f"Total words in KJV: {stats['total_words']:,}")
        print(f"Content words: {stats['total_content_words']:,} ({stats['total_content_words']/stats['total_words']*100:.1f}%)")
        print(f"Average words per verse: {stats['total_words']/kjv_verses:.1f}")
        print()
        print(f"🏷️  PARTS OF SPEECH:")
        print(f"Proper nouns: {stats['total_proper_nouns']:,}")
        print(f"Common nouns: {stats['total_common_nouns']:,}")
        print(f"Verbs: {stats['total_verbs']:,}")
        print(f"Adjectives: {stats['total_adjectives']:,}")
        print()
        print(f"✝️  RELIGIOUS CONTENT:")
        print(f"Verses mentioning divine words: {stats['verses_with_divine']:,} ({stats['verses_with_divine']/kjv_verses*100:.1f}%)")
        print(f"Verses mentioning Christ: {stats['verses_with_christ']:,} ({stats['verses_with_christ']/kjv_verses*100:.1f}%)")
        print()
        print(f"🔥 TOP DIVINE WORDS:")
        for word, count in sorted(stats['divine_words_freq'].items(), key=lambda x: x[1], reverse=True)[:10]:
            print(f"  {word}: {count:,}")
        print()
        print(f"✨ TOP CHRIST WORDS:")
        for word, count in sorted(stats['christ_words_freq'].items(), key=lambda x: x[1], reverse=True)[:10]:
            print(f"  {word}: {count:,}")


def main():
    """Main function."""
    analyzer = BibleLinguisticAnalyzer()
    
    try:
        # Run analysis
        verses_processed, verses_with_kjv = analyzer.analyze_bible_file()
        
        # Generate summary
        analyzer.generate_analysis_summary()
        
    except Exception as e:
        print(f"Error during analysis: {e}")
        return 1
    
    return 0


if __name__ == "__main__":
    exit(main())