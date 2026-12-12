import pandas as pd
from semantic_api_functions import get_bulk_papers, get_top_papers, get_paper_embeddings, update_seeds
from config import QUERY


old_papers = pd.read_parquet("data/original_papers_with_embeddings.parquet")
#pd.read_csv("data/top_papers_for_week.csv")

if __name__ == "__main__":


    new_papers = get_bulk_papers(queries=QUERY, max_iters=200)
    new_embeddings = get_paper_embeddings(new_papers)
    old_papers_updated = update_seeds(old_papers)
    get_top_papers(old_papers_updated, new_embeddings)
    


