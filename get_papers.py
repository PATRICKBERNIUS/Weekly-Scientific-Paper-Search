import pandas as pd
from semantic_api_functions import get_bulk_papers, get_top_papers, get_paper_embeddings


old_papers = pd.read_parquet("data/original_papers_with_embeddings.parquet")

if __name__ == "__main__":


    new_papers = get_bulk_papers(queries=[""], max_iters=2000)
    new_embeddings = get_paper_embeddings(new_papers)
    get_top_papers(old_papers, new_embeddings)
    