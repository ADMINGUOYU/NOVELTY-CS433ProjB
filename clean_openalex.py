KEEP_TYPES = ('article', 'review')
import html
import re
from pathlib import Path
import pandas as pd
import numpy as np
BOILERPLATE = [re.compile(pattern, re.I) for pattern in (
    r'This work is licensed under a Creative Commons.*$',    # OS licence text, to the end
    r'(?:Copyright\s*)?©.*$',                                 # Wiley / INFORMS copyright, to the end
    r'This paper (?:was|has been) accepted (?:by|for) .*$',   # MS editor + department, to the end (names
                                                              # like "Mary E. Barth" contain dots)
    r'[^.]*supplemental material[^.]*?https?://\S+\s*\.?',    # MS data / appendix links
    r'[^.]*\bavailable (?:at|from|online at) https?://\S+\s*\.?',  # "The online appendix is available at https://..."
    r'(?:Research|Managerial) Summary:\s*',                   # SMJ section labels (text kept)
    r'Copyright of [^.]*?all rights reserved\.?',             # AOM database copyright line
    r'\b(?:We|I|The authors?)\s+(?:(?:would like to|wish to|want to|gratefully|sincerely|also)\s+)*(?:thank|acknowledge|express (?:our|my|their) (?:appreciation|gratitude|thanks))\b.*$',
)]
TAIL_SECTIONS = re.compile(r'\b(?:History|Funding|Acknowledgements?|Conflict of Interest Statement|Open Access Statement'
                           r'|Data Ethics & Reproducibility Note|Supplemental Material): .*$')
EDITOR_NOTES = (r"^(?:editor'?s'? comments|from the (?:managing )?editors?\b"
                          r"|\d{4} (?:outside )?reviewers|notice of correction"
                          r"|management insights|publications received|about (?:the )?authors?\b"
                          r"|amr writers'? theory development workshop|academy of management annual meeting)")
SECONDARY_DOI = ('https://doi.org/10.2307/', 'https://doi.org/10.2139/')
def clean_text(text: str) -> str:
    text = re.sub(r'<[^>]+>', ' ', html.unescape(text or ''))
    text = re.sub(r'\s+', ' ', text)
    for pattern in BOILERPLATE + [TAIL_SECTIONS]:
        text = pattern.sub(' ', text)
    return re.sub(r'\s+', ' ', text).strip()
def clean_file(source, output):
    df = pd.read_csv(source, dtype=str).fillna('')
    print(df[df['abstract'].str.contains('Best Places to Work')]['abstract'].iloc[0])
    stop
    df['title'] = df['title'].map(clean_text)
    df['abstract'] = df['abstract'].map(clean_text)
    is_retracted = (df['is_retracted'].str.lower().eq('true') if 'is_retracted' in df.columns else pd.Series(False, index=df.index))
    conditions = [df['language'].ne('en'),~df['type'].isin(KEEP_TYPES),is_retracted,df['title'].str.contains(EDITOR_NOTES, case=False, regex=True),df['abstract'].eq('')]
    reasons = ['not_english','not_article_or_review','retracted','editor_note','no_abstract']
    df['_reason'] = np.select(conditions, reasons, default='')
    passed = df[df['_reason'].eq('')].copy()
    passed['_title_key'] = passed['title'].str.lower().str.replace(r'[^a-z0-9]+', ' ', regex=True).str.strip()
    passed['_abs_key'] = passed['abstract'].str.lower().str.replace(r'[^a-z0-9]+', '', regex=True)
    passed['_secondary_doi'] = passed['doi'].str.startswith(SECONDARY_DOI)
    dedup_cols = ['_title_key', 'year', '_abs_key']
    passed = passed.sort_values('_secondary_doi', kind='mergesort')
    dup_idx = passed[passed.duplicated(subset=dedup_cols, keep='first')].index
    df.loc[dup_idx, '_reason'] = 'duplicate'
    cleaned = df[df['_reason'].eq('')].drop(columns=['_reason'])
    cleaned.to_csv(output, index=False)
    removed_df = df[df['_reason'].ne('')]
    log_cols = [c for c in ['openalex_id', 'journal', 'publication_date', 'type'] if c in df.columns]
    removed_df[log_cols + ['_reason']].rename(columns={'_reason': 'reason'}).to_csv(output.with_suffix('.removed.csv'), index=False)
def clean_folder(source_dir, output_dir):
    csv_files = sorted(f for f in source_dir.glob('*.csv') if not f.name.endswith('_cleaned.csv') and not f.name.endswith('.removed.csv'))
    for csv_file in csv_files:
        clean_file(csv_file, output_dir / f'{csv_file.stem}_cleaned.csv')
clean_folder(Path('data/'), Path('data/'))
