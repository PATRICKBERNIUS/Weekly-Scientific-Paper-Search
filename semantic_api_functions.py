from dotenv import load_dotenv
from requests import Session
from requests.adapters import HTTPAdapter
from urllib3.util import Retry
import json
import os
from datetime import date
from dateutil.relativedelta import relativedelta
import time
import pandas as pd
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from langdetect import DetectorFactory, detect
import shutil
from pathlib import Path
import pyalex
from pyalex import Works





DetectorFactory.seed = 0  

# function for detecting english later
def is_english(text):
  try:
    return detect(text) == "en"
  except Exception:
    return False

load_dotenv()




api_key = os.getenv("SEMANTIC_API_KEY")
response_sheet = os.getenv("RESPONSES_CSV")

# pyalex api key
pyalex.config.api_key = os.getenv("PYALEX_API")



# Set up the headers with the API key
header = {
    "x-api-key": api_key
}



http = Session()
http.mount('https://', HTTPAdapter(max_retries=Retry(
    total=10,
    backoff_factor=1,
    status_forcelist=[429, 500, 502, 503, 504],
    allowed_methods={"HEAD", "GET", "OPTIONS", "POST"}
)))


today = date.today()
last_month = today - relativedelta(months=1)



def get_bulk_papers(queries, date_range=f"{last_month.strftime("%Y-%m-%d")}:{today.strftime("%Y-%m-%d")}", sort_by="date", max_iters=20):


    if sort_by == "date":
        sort = "publicationDate:desc"
    elif sort_by == "citations":
        sort = "citationCount:desc"


    fields = "title,year,publicationDate,abstract,url,openAccessPdf,externalIds,citationCount,publicationTypes" #fieldsOfStudy

    papers = []

    for query in queries:


        # Set the fields as a query parameter
        params = {
            "query": query,
            "fields": fields,
            #"fieldsOfStudy": fieldsOfStudy,
            "publicationDateOrYear": date_range,
            "sort": sort


        }

        # Make the POST request with headers and params
        r = http.get(
            "https://api.semanticscholar.org/graph/v1/paper/search/bulk",
            headers=header,
            params=params
        )


        #r.raise_for_status()  # Ensures we stop if there's an error
        data = r.json()


        # Output the fetched data
        print(f"Total estimated matches: {data.get('total')}")


        for i, paper in enumerate(data.get('data', [])):

            if i == max_iters:
                break

            paper_id = paper.get('paperId')
            title = paper.get('title')
            year = paper.get('year')
            pub_date = paper.get('publicationDate')
            citations = paper.get('citationCount')
            url = paper.get('url')
            ex_id = paper.get("externalIds")
            pdf = (paper.get('openAccessPdf') or {}).get('url', "")
            pub_type = paper.get("publicationTypes")
            abstract = paper.get("abstract")
            #embedding = (paper.get('embedding') or {}).get('vector')

            print(f"Paper ID: {paper_id}")
            print(f"Title: {title}")
            # print(f"Year: {year}")
            # print(f"Publication Date: {pub_date}")
            print(f"Citations: {citations}")
            # print(f"URL: {url}")
            # print(f"PDF: {pdf}")
            # print(f"External_id: {ex_id}")
            # print(f"Publication Type: {pub_type}")
            
            #print(f"Embedding length: {len(embedding) if embedding else 0}")
            print("---")

            papers.append({
                "paper_id": paper_id,
                "title": title,
                "year": year,
                "pub_date": pub_date,
                "citations": citations,
                "url": url,
                "pdf": pdf,
                "ex_id": ex_id,
                "publication_type": pub_type,
                "abstract": abstract,
                "query" : query
            })

            # Handle continuation token if there are more results to fetch
            if 'token' in data:
                print(f"Continuation Token: {data['token']}")





        # Check if the request was successful
        if r.status_code == 200:
            print("Yay")
        else:
            print(f"Error: {r.status_code}")
            print(json.dumps(r.json(), indent=2))



        time.sleep(5)


    p = pd.DataFrame(papers)

    # drop papers with no abstract
    p_d = p.dropna(subset="abstract")

    p_d["is_english"] =  p_d["abstract"].apply(is_english)


    p_lang = p_d[p_d["is_english"] == True]




    return p_lang











def get_paper_embeddings(df):

    paper_df_2 = df.drop_duplicates("paper_id").reset_index(drop=True)

    paper_ids = paper_df_2["paper_id"].to_list()
    paper_df_2['embedding'] = pd.Series(dtype='object')


    if len(paper_ids) > 500:
        turns  = -(-len(paper_ids) // 500)
    else:
        turns = 1


    for i in range(turns):

        paper_ids_send = paper_ids[i*500:((i+1)*500)]


        r = http.post(
            'https://api.semanticscholar.org/graph/v1/paper/batch',
            headers=header,
            params={
                "fields":"embedding"
            },
            json={
                "ids": paper_ids_send
            },
            timeout=60
        )


        # Check if the request was successful
        if r.status_code == 200:
            print("great sucess")
            data = r.json()
            for p in data:
                if not p:
                    continue
                id = p.get('paperId') or ""
                mask = paper_df_2['paper_id'] == id
                embedding = (p.get('embedding') or {}).get('vector')
                paper_df_2.loc[mask, 'embedding'] = pd.Series([embedding] * mask.sum(), index=paper_df_2[mask].index)
            

        else:
            print(f"Error: {r.status_code}")
            print(json.dumps(r.json(), indent=2))


        time.sleep(10)


    return paper_df_2






def update_seeds(orig_papers):
    # adding last weeks papers to seed dataframe before getting embeddings for new ones

    if Path("data/top_papers_for_week.parquet").exists():

        previous_responses = pd.read_csv(response_sheet)
        previous_responses["Timestamp"] = pd.to_datetime(previous_responses["Timestamp"])
        previous_responses_sorted = previous_responses.sort_values(by="Timestamp", ascending=False).drop_duplicates(subset="paper_id").reset_index(drop=True)
        last_week_papers = pd.read_parquet("data/top_papers_for_week.parquet").drop(columns=["Unnamed: 0", "cosine_score", "doi"], errors="ignore")

        liked_papers = previous_responses_sorted[previous_responses_sorted["response"] == "Like"]["paper_id"].tolist()
        disliked_papers = previous_responses_sorted[previous_responses_sorted["response"] == "Dislike"]["paper_id"].tolist()

        prev_liked_papers = last_week_papers[last_week_papers["paper_id"].isin(liked_papers)]
        prev_disliked_papers = last_week_papers[last_week_papers["paper_id"].isin(disliked_papers)]

        new_orig_papers = pd.concat([orig_papers, prev_liked_papers], ignore_index=True)
        new_orig_papers = new_orig_papers.drop_duplicates(subset="paper_id").reset_index(drop=True)
        new_orig_papers.to_parquet("data/original_papers_with_embeddings.parquet", index=False)

        prev_disliked_papers.drop_duplicates(subset="paper_id").reset_index(drop=True).to_csv("data/disliked_papers.csv", mode="a", header=not Path("data/disliked_papers.csv").exists(), index=False)

        return new_orig_papers

    else:
        return orig_papers


def get_top_papers(orig_papers, new_papers_with_embeddings):

    

    new_papers_with_embeddings = new_papers_with_embeddings.dropna(subset="embedding").reset_index(drop=True)
    orig_papers = orig_papers.dropna(subset="embedding").reset_index(drop=True)
    if Path("data/disliked_papers.csv").exists():
        disliked_papers = pd.read_csv("data/disliked_papers.csv")
    else:
        disliked_papers = pd.DataFrame(columns=["paper_id"])

    orig_papers_emb_matrix = np.vstack(orig_papers['embedding'].tolist()).astype(np.float32)

    new_papers_with_embeddings["cosine_score"] = pd.Series(dtype=float)

    for i, row in enumerate(new_papers_with_embeddings.itertuples()):
        

        # Compare a target embedding against all rows
        target = np.array(row.embedding).reshape(1, -1)
        new_papers_with_embeddings.loc[i, 'cosine_score'] = float(cosine_similarity(target, orig_papers_emb_matrix)[0].max())


    excluded_ids = set(orig_papers["paper_id"]) | set(disliked_papers["paper_id"])
    new_papers_with_embeddings = new_papers_with_embeddings[
        ~new_papers_with_embeddings["paper_id"].isin(excluded_ids)
        ].copy()

    sorted_papers = new_papers_with_embeddings.sort_values(by="cosine_score", ascending=False)

    top_10 = sorted_papers.groupby("query", sort=False).head(2).head(10)

    # top_10["pdf"] = top_10["pdf"].replace("", pd.NA)
    # doi_urls = "https://doi.org/" + top_10["ex_id"].str.get("DOI")
    # top_10["pdf"] = top_10["pdf"].fillna(doi_urls).fillna(top_10["url"])

    top_10["doi"] = top_10["ex_id"].apply(lambda x: x.get("DOI"))


    # empty old papers
    target_dir = Path("data/uploads")
    target_dir.mkdir(parents=True, exist_ok=True)


    for item in target_dir.iterdir():
        if item.is_dir() and not item.is_symlink():
            shutil.rmtree(item)
        else:
            item.unlink()


    for i, row in enumerate(top_10.itertuples()):

        doi = row.doi
        title = "".join(c for c in row.title if c.isalnum() or c == " ")[:80]

        
        try:
            w = Works()[doi]
            t = w.get("content_urls", {}).get("pdf")
            print(t)
            w.pdf.download(f"data/uploads/paper_{title}.pdf")
        except Exception as e:
            print("No PDF for this study, fall back to abstract.")
            abstract = str(row.abstract)
            with open(f"data/uploads/abstract_{title}.txt", "w", encoding="utf-8") as file:
                file.write(abstract)
            continue
        
        time.sleep(1)


    top_10.to_parquet("data/top_papers_for_week.parquet")

    


    return top_10










