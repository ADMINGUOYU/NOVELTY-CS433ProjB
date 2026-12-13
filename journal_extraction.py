import json
import os
import time
import pandas as pd
import pyalex
from pyalex import Works
def reconstruct_abstract(abstract_inv: dict | None) -> str | None:
    if not abstract_inv:
        return None
    word_positions = [
        (pos, word)
        for word, positions in abstract_inv.items()
        for pos in positions
    ]
    word_positions.sort()
    return " ".join(word for _, word in word_positions)
def main() -> None:
    pyalex.config.api_key = "HJeiEGQHA525GyzpqAdfCZ"
    pyalex.config.email = "zxiebb@connect.ust.hk"
    id_map = {
        "amj": "S117778295",  # Academy of Management Journal
        "amr": "S46763546",   # Academy of Management Review
        "ms": "S33323087",    # Management Science
        "asq": "S143668711",  # Administrative Science Quarterly
        "os": "S206124708",   # Organization Science
        "smj": "S102949365",  # Strategic Management Journal
    }
    start_year = 1995
    end_year = 2025
    for source_name, source_id in id_map.items():
        all_works = []
        page_count = 0
        year_ranges = [(start_year, end_year)]
        for range_start, range_end in year_ranges:
            pager = Works().filter(
                primary_location={"source": {"id": source_id}},
                publication_year=f"{range_start}-{range_end}",
                type="!paratext",
                language="en",
            ).paginate(per_page=200, n_max=None)
            for page in pager:
                all_works.extend(page)
                page_count += 1
                print(
                    f"Page {page_count}: fetched {len(page)} works "
                    f"(total so far: {len(all_works)})"
                )
                time.sleep(0.1)
        print(f"\nDone! Total works: {len(all_works)}")
        json_path = f"data/{source_name}_works_{start_year}_{end_year}.json"
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(all_works, f)
        print(f"Saved full data to {json_path}")
        rows = []
        for w in all_works:
            topics = w.get("topics") or []
            domain_names = [t.get("domain", {}).get("display_name") for t in topics]
            field_names = [t.get("field", {}).get("display_name") for t in topics]
            sub_field_names = [t.get("subfield", {}).get("display_name") for t in topics]
            topic_names = [t.get("display_name") for t in topics]
            keywords = w.get("keywords") or []
            keyword_names = [k.get("display_name") for k in keywords]
            keyword_scores = [k.get("score") for k in keywords]
            authorships = w.get("authorships") or []
            author_names = [a.get("author", {}).get("display_name") for a in authorships]
            cnp = w.get("citation_normalized_percentile") or {}
            rows.append({
                "openalex_id": w.get("id"),
                "doi": w.get("doi"),
                "title": w.get("title"),
                "year": w.get("publication_year"),
                "publication_date": w.get("publication_date"),
                "type": w.get("type"),
                "language": w.get("language"),
                "cited_by_count": w.get("cited_by_count"),
                "fwci": w.get("fwci"),
                "citation_percentile": cnp.get("value"),
                "is_top_1_pct": cnp.get("is_in_top_1_percent"),
                "is_top_10_pct": cnp.get("is_in_top_10_percent"),
                "referenced_works_count": w.get("referenced_works_count"),
                "abstract": reconstruct_abstract(w.get("abstract_inverted_index")),
                "authors": "; ".join(filter(None, author_names)),
                "domains": "; ".join(filter(None, domain_names)),
                "fields": "; ".join(filter(None, field_names)),
                "sub_fields": "; ".join(filter(None, sub_field_names)),
                "topics": "; ".join(filter(None, topic_names)),
                "keywords": "; ".join(filter(None, keyword_names)),
                "keywords_score": "; ".join(
                    str(s) for s in keyword_scores if s is not None
                ),
                "referenced_works": "; ".join(
                    filter(None, w.get("referenced_works") or [])
                ),
                "related_work": "; ".join(
                    filter(None, w.get("related_work") or [])
                ),
            })
        csv_path = f"data/{source_name}_works_{start_year}_{end_year}.csv"
        df = pd.DataFrame(rows)
        df.to_csv(csv_path, index=False)
        print(f"Saved to {csv_path}")
        print(f"Shape: {df.shape[0]} rows × {df.shape[1]} columns")
        print(f"\nColumns:\n{list(df.columns)}")
if __name__ == "__main__":
    main()