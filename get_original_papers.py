import pandas as pd
from semantic_api_functions import get_bulk_papers, get_paper_embeddings
from config import QUERY
from pathlib import Path


orig_papers = get_bulk_papers(queries=QUERY, date_range="2024-01-01:2026-06-01", sort_by="citations", max_iters=10)
embeds = orig_papers_with_embeddings = get_paper_embeddings(orig_papers)

target_dir = Path("data")
target_dir.mkdir(parents=True, exist_ok=True)
embeds.to_parquet("data/original_papers_with_embeddings.parquet", index=False)