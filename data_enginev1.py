import os
from dotenv import load_dotenv
from google.analytics.data_v1beta import BetaAnalyticsDataClient
from google.analytics.data_v1beta.types import RunReportRequest
from google.oauth2 import service_account
import pandas as pd

# Load environment variables
load_dotenv()

PROPERTY_ID = os.getenv("GA4_PROPERTY_ID")
print("Using Property ID:", PROPERTY_ID)

# Path to your service account JSON
KEY_PATH = "service_account.json"

def get_ga4_data():
    try:
        credentials = service_account.Credentials.from_service_account_file(
            KEY_PATH
        )

        client = BetaAnalyticsDataClient(credentials=credentials)

        request = RunReportRequest(
            property=f"properties/{PROPERTY_ID}",
            dimensions=[{"name": "pagePath"}],
            metrics=[{"name": "sessions"}],
            date_ranges=[{"start_date": "7daysAgo", "end_date": "today"}],

        )

        response = client.run_report(request)

        rows = []
        for row in response.rows:
            rows.append({
                "pagePath": row.dimension_values[0].value,
                "sessions": row.metric_values[0].value
            })

        df = pd.DataFrame(rows)
        return df

    except Exception as e:
        print("Error fetching GA4 data:", e)
        return None


if __name__ == "__main__":
    df = get_ga4_data()
    print(df.head())
