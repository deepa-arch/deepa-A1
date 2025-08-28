import json
from google.cloud import bigquery
from google.oauth2 import service_account

# --- Configuration ---
# Replace with the path to your service account JSON key file
KEY_PATH = "D:/practice/service-account.json"
# Replace with your Google Cloud project ID
PROJECT_ID = "automated-rune-470206-c6"
# The public patents dataset
DATASET_ID = "patents-public-data.patents.publications"


def fetch_patent_data(search_term, limit=10):
    """
    Fetches patent data from BigQuery based on a user-provided search term.

    Args:
        search_term (str): The term to search for in patent titles.
        limit (int): The maximum number of results to return.

    Returns:
        str: A JSON string of the query results, or None if an error occurs.
    """
    try:
        # --- Authentication ---
        credentials = service_account.Credentials.from_service_account_file(KEY_PATH)
        client = bigquery.Client(credentials=credentials, project=PROJECT_ID)

        # --- Construct a Parameterized Query ---
        query = f"""
            SELECT
        publication_number,
        title_localized.text AS title,
        abstract_localized.text AS abstract,
        inventor,
        assignee,
        publication_date,
        cpc.code AS cpc_code
    FROM
        `{DATASET_ID}`,
        UNNEST(title_localized) AS title_localized,
        UNNEST(abstract_localized) AS abstract_localized,
        UNNEST(cpc) AS cpc
    WHERE
        LOWER(title_localized.text) LIKE @search_term
    LIMIT @limit
        """

        # --- Set Query Parameters ---
        job_config = bigquery.QueryJobConfig(
            query_parameters=[
                bigquery.ScalarQueryParameter("search_term", "STRING", f"%{search_term.lower()}%"),
                bigquery.ScalarQueryParameter("limit", "INT64", limit),
            ]
        )

        # --- Execute the Query ---
        print("Fetching data from BigQuery...")
        query_job = client.query(query, job_config=job_config)

        # --- Process and Format Results ---
        results = query_job.result()  # Waits for the job to complete
        df = results.to_dataframe()
        json_results = df.to_json(orient="records", indent=4)

        return json_results

    except Exception as e:
        print(f"An error occurred: {e}")
        return None


if __name__ == "__main__":
    user_input = input("Enter a search term for patent titles: ")
    num_results = int(input("Enter the maximum number of results to fetch: "))

    if user_input:
        patent_data_json = fetch_patent_data(user_input, num_results)

        if patent_data_json:
            # --- Store the data in a JSON file ---
            output_filename = f"patent_data_{user_input.replace(' ', '_')}.json"
            with open(output_filename, "w") as json_file:
                json_file.write(patent_data_json)
            print(f"Patent data successfully saved to {output_filename}")