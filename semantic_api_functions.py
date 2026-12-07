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

DetectorFactory.seed = 0  

# function for detecting english later
def is_english(text):
  try:
    return detect(text) == "en"
  except Exception:
    return False



fieldsOfStudy = os.getenv("fieldsOfStudy")
api_key = os.getenv("SEMANTIC_API_KEY")
queries = os.getenv("QUERY")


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
            print(f"Year: {year}")
            print(f"Publication Date: {pub_date}")
            print(f"Citations: {citations}")
            print(f"URL: {url}")
            print(f"PDF: {pdf}")
            print(f"External_id: {ex_id}")
            print(f"Publication Type: {pub_type}")
            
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
                "abstract": abstract
            })

            # Handle continuation token if there are more results to fetch
            if 'token' in data:
                print(f"Continuation Token: {data['token']}")





        # Check if the request was successful
        if r.status_code == 200:
            print(json.dumps(r.json(), indent=2))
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

        paper_ids_send = paper_ids[i*500:((i+1)*500)-1]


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
                id = p.get('paperId')
                mask = paper_df_2['paper_id'] == id
                embedding = (p.get('embedding') or {}).get('vector')
                paper_df_2.loc[mask, 'embedding'] = pd.Series([embedding] * mask.sum(), index=paper_df_2[mask].index)
            

        else:
            print(f"Error: {r.status_code}")
            print(json.dumps(r.json(), indent=2))


        time.sleep(10)


    return paper_df_2







def get_top_papers(orig_papers, new_papers_with_embeddings):


    orig_papers_emb_matrix = np.vstack(orig_papers[:1]['embedding'].values)

    new_papers_with_embeddings["cosine_score"] = pd.Series(dtype=float)

    for i, row in enumerate(new_papers_with_embeddings.itertuples()):
        

        # Compare a target embedding against all rows
        target = np.array(row.embedding).reshape(1, -1)
        new_papers_with_embeddings.loc[i, 'cosine_score'] = cosine_similarity(target, orig_papers_emb_matrix)[0]




    sorted_papers = new_papers_with_embeddings.sort_values(by="cosine_score", ascending=False)

    top_10 = sorted_papers[:10]

    top_10["pdf"] = top_10["pdf"].replace("", pd.NA)
    doi_urls = "https://doi.org/" + top_10["ex_id"].str.get("DOI")
    top_10["pdf"].fillna(doi_urls)

    top_10.to_csv("data/top_papers_for_week.csv")

    new_df = pd.concat([orig_papers, top_10.drop(columns="cosine_score")])
    new_df.to_parquet("original_papers_with_embeddings.parquet")


    return top_10








# def save_papers(top_papers, output_dir ="data"):

#     file_name = "top_papers.txt"


#     os.makedirs(output_dir, exist_ok=True)

#     p = os.path.join(output_dir, file_name)


#     with open(p, "w", encoding="utf-8") as f:
#         f.write(top_papers)

#     return p



# def load_papers(path="data/top_papers.txt"):
#     with open(path, "r", encoding="utf-8") as f:
#         return f.read()