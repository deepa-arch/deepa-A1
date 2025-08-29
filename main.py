import json
import math
import pandas
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from google.cloud import bigquery
from google.oauth2 import service_account

# --- Configuration (remains the same) ---
KEY_PATH = "D:/practice/service-account.json"
PROJECT_ID = "automated-rune-470206-c6"
DATASET_ID = "patents-public-data.patents.publications"

# --- Authentication & BigQuery Client (remains the same) ---
try:
    credentials = service_account.Credentials.from_service_account_file(KEY_PATH)
    client = bigquery.Client(credentials=credentials, project=PROJECT_ID)
    print("Successfully connected to BigQuery.")
except Exception as e:
    print(f"FATAL: Could not authenticate with BigQuery. Error: {e}")
    exit()

# --- FastAPI Application ---
app = FastAPI(
    title="Patent Data API",
    description="An API to search and retrieve patent data from Google BigQuery.",
    version="1.0.0",
)

# --- CORS Middleware (remains the same) ---
origins = ["*"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Enhanced Search Endpoint ---
@app.get("/search", tags=["Patents"])
async def search_patents(
    query: str = Query(..., min_length=3, description="Search term for patent titles."),
    limit: int = Query(25, gt=0, le=100, description="Results per page."),
    page: int = Query(1, gt=0, description="Page number."),
    sort: str = Query("date_desc", description="Sort order: 'date_desc', 'date_asc', 'title_asc'"),
):
    """
    Searches for patents with sorting, pagination, and returns metadata.
    """
    print(f"Searching for query='{query}', limit={limit}, page={page}, sort='{sort}'...")

    # A safe way to map user input to SQL ORDER BY clauses
    sort_options = {
        "date_desc": "publication_date DESC",
        "date_asc": "publication_date ASC",
        "title_asc": "title ASC",
    }
    # Default to 'date_desc' if an invalid sort option is provided
    order_by_clause = sort_options.get(sort, "publication_date DESC")
    
    # Calculate the OFFSET for pagination
    offset = (page - 1) * limit

    # --- Query to get the total count of results (for pagination) ---
    count_sql = f"""
        SELECT COUNT(*) as total_results
        FROM `{DATASET_ID}`
        WHERE EXISTS(SELECT 1 FROM UNNEST(title_localized) WHERE LOWER(text) LIKE @search_term AND language = 'en')
    """
    
    # --- Query to get the actual page of data ---
    data_sql = f"""
        SELECT
            publication_number,
            (SELECT text FROM UNNEST(title_localized) WHERE language = 'en' LIMIT 1) as title,
            (SELECT text FROM UNNEST(abstract_localized) WHERE language = 'en' LIMIT 1) as abstract,
            (SELECT ARRAY_AGG(h.name) FROM UNNEST(assignee_harmonized) h) as assignees,
            publication_date
        FROM
            `{DATASET_ID}`
        WHERE
            EXISTS(SELECT 1 FROM UNNEST(title_localized) WHERE LOWER(text) LIKE @search_term AND language = 'en')
        ORDER BY
            {order_by_clause}
        LIMIT @limit
        OFFSET @offset
    """

    job_config = bigquery.QueryJobConfig(
        query_parameters=[
            bigquery.ScalarQueryParameter("search_term", "STRING", f"%{query.lower()}%"),
            bigquery.ScalarQueryParameter("limit", "INT64", limit),
            bigquery.ScalarQueryParameter("offset", "INT64", offset),
        ]
    )

    try:
        # Execute both queries
        print("Running count query...")
        count_job = client.query(count_sql, job_config=job_config)
        total_results = list(count_job.result())[0]['total_results']
        
        print("Running data query...")
        data_job = client.query(data_sql, job_config=job_config)
        df = data_job.result().to_dataframe()

        # Prepare the final response object
        json_string = df.to_json(orient="records", date_format="iso", default_handler=str)
        patents = json.loads(json_string)

        return {
            "total_results": total_results,
            "page": page,
            "limit": limit,
            "total_pages": math.ceil(total_results / limit),
            "patents": patents
        }

    except Exception as e:
        print(f"An error occurred during search: {e}")
        raise HTTPException(status_code=500, detail=f"An internal error occurred: {e}")


# --- Health and Detail Endpoints (remain exactly the same) ---
@app.get("/health", tags=["General"])
async def health_check():
    return {"status": "ok"}

@app.get("/patent/{publication_number}", tags=["Patents"])
async def get_patent_details(publication_number: str):
    # ... (this function does not need to be changed)
    # The previous version from the last step is correct.
    print(f"Fetching details for patent: {publication_number}...")
    sql_query = f"""
        SELECT
            publication_number, family_id, priority_date, filing_date, publication_date, grant_date,
            (SELECT text FROM UNNEST(title_localized) WHERE language = 'en' LIMIT 1) as title,
            (SELECT text FROM UNNEST(abstract_localized) WHERE language = 'en' LIMIT 1) as abstract,
            (SELECT text FROM UNNEST(description_localized) WHERE language = 'en' LIMIT 1) as description,
            (SELECT text FROM UNNEST(claims_localized) WHERE language = 'en' LIMIT 1) as claims,
            (SELECT ARRAY_AGG(h.name) FROM UNNEST(inventor_harmonized) h) as inventors,
            (SELECT ARRAY_AGG(h.name) FROM UNNEST(assignee_harmonized) h) as assignees,
            (SELECT ARRAY_AGG(i.code) FROM UNNEST(ipc) i) as ipc_codes
        FROM `{DATASET_ID}`
        WHERE publication_number = @pub_num
        LIMIT 1
    """
    job_config = bigquery.QueryJobConfig(query_parameters=[bigquery.ScalarQueryParameter("pub_num", "STRING", publication_number)])
    try:
        query_job = client.query(sql_query, job_config=job_config)
        results = query_job.result()
        df = results.to_dataframe()
        if df.empty:
            raise HTTPException(status_code=404, detail="Patent not found.")
        json_string = df.to_json(orient="records", date_format="iso", default_handler=str)
        return json.loads(json_string)[0]
    except Exception as e:
        print(f"An error occurred while fetching patent details: {e}")
        raise HTTPException(status_code=500, detail=f"An internal error occurred: {e}")