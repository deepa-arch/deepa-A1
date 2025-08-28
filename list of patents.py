# import json
# import pandas
# from fastapi import FastAPI, HTTPException, Query
# from google.cloud import bigquery
# from google.oauth2 import service_account

# # --- Configuration ---
# KEY_PATH = "D:/practice/service-account.json"
# PROJECT_ID = "automated-rune-470206-c6"
# DATASET_ID = "patents-public-data.patents.publications"

# # --- Authentication & BigQuery Client ---
# try:
#     credentials = service_account.Credentials.from_service_account_file(KEY_PATH)
#     client = bigquery.Client(credentials=credentials, project=PROJECT_ID)
#     print("Successfully connected to BigQuery.")
# except Exception as e:
#     print(f"FATAL: Could not authenticate with BigQuery. Error: {e}")
#     exit()

# # --- FastAPI Application ---
# app = FastAPI(
#     title="Patent Data API",
#     description="An API to search and retrieve patent data from Google BigQuery.",
#     version="1.0.0",
# )


# # --- API Endpoints ---

# @app.get("/health", tags=["General"])
# async def health_check():
#     """
#     A simple health check endpoint to confirm the API is running.
#     """
#     return {"status": "ok"}


# @app.get("/search", tags=["Patents"])
# async def search_patents(
#     query: str = Query(..., min_length=3, description="Search term for patent titles."),
#     limit: int = Query(10, gt=0, le=100, description="Number of results to return."),
# ):
#     """
#     Searches for patents by a query string in their titles.
#     """
#     print(f"Searching for patents with query='{query}' and limit={limit}...")

#     # ** SQL CORRECTED **
#     # Use ARRAY subqueries with UNNEST to correctly extract names from arrays of structs.
#     sql_query = f"""
#         SELECT
#             publication_number,
#             (SELECT text FROM UNNEST(title_localized) WHERE language = 'en' LIMIT 1) as title,
#             (SELECT ARRAY_AGG(h.name) FROM UNNEST(inventor_harmonized) h) as inventors,
#             (SELECT ARRAY_AGG(h.name) FROM UNNEST(assignee_harmonized) h) as assignees,
#             publication_date
#         FROM
#             `{DATASET_ID}`
#         WHERE
#             EXISTS(SELECT 1 FROM UNNEST(title_localized) WHERE LOWER(text) LIKE @search_term AND language = 'en')
#         LIMIT @limit
#     """

#     job_config = bigquery.QueryJobConfig(
#         query_parameters=[
#             bigquery.ScalarQueryParameter("search_term", "STRING", f"%{query.lower()}%"),
#             bigquery.ScalarQueryParameter("limit", "INT64", limit),
#         ]
#     )

#     try:
#         query_job = client.query(sql_query, job_config=job_config)
#         results = query_job.result()
#         df = results.to_dataframe()

#         json_string = df.to_json(orient="records", date_format="iso", default_handler=str)
#         return json.loads(json_string)

#     except Exception as e:
#         print(f"An error occurred during search: {e}")
#         raise HTTPException(status_code=500, detail=f"An internal error occurred: {e}")


# @app.get("/patent/{publication_number}", tags=["Patents"])
# async def get_patent_details(publication_number: str):
#     """
#     Fetches detailed information for a single patent by its publication number.
#     """
#     print(f"Fetching details for patent: {publication_number}...")

#     # ** SQL CORRECTED **
#     # Applied the same ARRAY subquery logic for all array-based fields.
#     sql_query = f"""
#         SELECT
#             publication_number,
#             family_id,
#             priority_date,
#             filing_date,
#             publication_date,
#             grant_date,
#             (SELECT text FROM UNNEST(title_localized) WHERE language = 'en' LIMIT 1) as title,
#             (SELECT text FROM UNNEST(abstract_localized) WHERE language = 'en' LIMIT 1) as abstract,
#             (SELECT text FROM UNNEST(description_localized) WHERE language = 'en' LIMIT 1) as description,
#             (SELECT text FROM UNNEST(claims_localized) WHERE language = 'en' LIMIT 1) as claims,
#             (SELECT ARRAY_AGG(h.name) FROM UNNEST(inventor_harmonized) h) as inventors,
#             (SELECT ARRAY_AGG(h.name) FROM UNNEST(assignee_harmonized) h) as assignees,
#             (SELECT ARRAY_AGG(i.code) FROM UNNEST(ipc) i) as ipc_codes
#         FROM
#             `{DATASET_ID}`
#         WHERE
#             publication_number = @pub_num
#         LIMIT 1
#     """

#     job_config = bigquery.QueryJobConfig(
#         query_parameters=[
#             bigquery.ScalarQueryParameter("pub_num", "STRING", publication_number),
#         ]
#     )

#     try:
#         query_job = client.query(sql_query, job_config=job_config)
#         results = query_job.result()
#         df = results.to_dataframe()

#         if df.empty:
#             raise HTTPException(status_code=404, detail="Patent not found.")

#         json_string = df.to_json(orient="records", date_format="iso", default_handler=str)
#         return json.loads(json_string)[0]

#     except Exception as e:
#         print(f"An error occurred while fetching patent details: {e}")
#         raise HTTPException(status_code=500, detail=f"An internal error occurred: {e}")