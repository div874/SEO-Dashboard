import os
from dotenv import load_dotenv
from google.analytics.data_v1beta import BetaAnalyticsDataClient
from google.analytics.data_v1beta.types import RunReportRequest
from google.oauth2 import service_account
import pandas as pd
from datetime import datetime, timedelta

# -------------------------------
# Load Environment Variables
# -------------------------------
load_dotenv()

PROPERTY_ID = os.getenv("GA4_PROPERTY_ID")
KEY_PATH = "service_account.json"


def get_ga4_data(days):

    try:
        credentials = service_account.Credentials.from_service_account_file(
            KEY_PATH
        )

        client = BetaAnalyticsDataClient(credentials=credentials)

        # -------------------------------
        # Date Calculations
        # -------------------------------
        end_date = datetime.today()
        start_date = end_date - timedelta(days=days)

        previous_start = start_date - timedelta(days=days)
        previous_end = start_date - timedelta(days=1)

        start_str = start_date.strftime("%Y-%m-%d")
        end_str = end_date.strftime("%Y-%m-%d")
        prev_start_str = previous_start.strftime("%Y-%m-%d")
        prev_end_str = previous_end.strftime("%Y-%m-%d")

        # ==================================================
        # 1️⃣ Sessions Over Time (with Users + Engagement)
        # ==================================================
        request_time = RunReportRequest(
            property=f"properties/{PROPERTY_ID}",
            dimensions=[{"name": "date"}],
            metrics=[
                {"name": "sessions"},
                {"name": "totalUsers"},
                {"name": "engagementRate"},
            ],
            date_ranges=[{
                "start_date": start_str,
                "end_date": end_str
            }],
        )

        response_time = client.run_report(request_time)

        time_rows = []
        for row in response_time.rows:
            time_rows.append({
                "date": row.dimension_values[0].value,
                "sessions": int(row.metric_values[0].value),
                "users": int(row.metric_values[1].value),
                "engagement_rate": float(row.metric_values[2].value) * 100
            })

        df_time = pd.DataFrame(time_rows)

        if not df_time.empty:
            df_time["date"] = pd.to_datetime(df_time["date"], format="%Y%m%d")
            df_time = df_time.sort_values("date")

        # ==================================================
        # 2️⃣ Top Pages
        # ==================================================
        request_pages = RunReportRequest(
            property=f"properties/{PROPERTY_ID}",
            dimensions=[{"name": "pagePath"}],
            metrics=[{"name": "sessions"}],
            date_ranges=[{
                "start_date": start_str,
                "end_date": end_str
            }],
        )

        response_pages = client.run_report(request_pages)

        page_rows = []
        for row in response_pages.rows:
            page_rows.append({
                "pagePath": row.dimension_values[0].value,
                "sessions": int(row.metric_values[0].value)
            })

        df_pages = pd.DataFrame(page_rows)

        # ==================================================
        # 3️⃣ Traffic Source Breakdown
        # ==================================================
        request_channels = RunReportRequest(
            property=f"properties/{PROPERTY_ID}",
            dimensions=[{"name": "sessionDefaultChannelGroup"}],
            metrics=[
                {"name": "sessions"},
                {"name": "totalUsers"}
            ],
            date_ranges=[{
                "start_date": start_str,
                "end_date": end_str
            }],
        )

        response_channels = client.run_report(request_channels)

        channel_rows = []
        for row in response_channels.rows:
            channel_rows.append({
                "channel": row.dimension_values[0].value,
                "sessions": int(row.metric_values[0].value),
                "users": int(row.metric_values[1].value)
            })

        df_channels = pd.DataFrame(channel_rows)

        # ==================================================
        # 4️⃣ Device Breakdown
        # ==================================================
        request_devices = RunReportRequest(
            property=f"properties/{PROPERTY_ID}",
            dimensions=[{"name": "deviceCategory"}],
            metrics=[{"name": "sessions"}],
            date_ranges=[{
                "start_date": start_str,
                "end_date": end_str
            }],
        )

        response_devices = client.run_report(request_devices)

        device_rows = []
        for row in response_devices.rows:
            device_rows.append({
                "device": row.dimension_values[0].value,
                "sessions": int(row.metric_values[0].value)
            })

        df_devices = pd.DataFrame(device_rows)

        # ==================================================
        # 5️⃣ Previous Period Sessions
        # ==================================================
        previous_request = RunReportRequest(
            property=f"properties/{PROPERTY_ID}",
            metrics=[{"name": "sessions"}],
            date_ranges=[{
                "start_date": prev_start_str,
                "end_date": prev_end_str
            }],
        )

        previous_response = client.run_report(previous_request)

        previous_sessions = 0
        if previous_response.rows:
            previous_sessions = int(
                previous_response.rows[0].metric_values[0].value
            )

        # ==================================================
        # FINAL RETURN
        # ==================================================
        return (
            df_time,
            df_pages,
            previous_sessions,
            df_channels,
            df_devices
        )

    except Exception as e:
        print("Error fetching GA4 data:", e)
        return (
            pd.DataFrame(),
            pd.DataFrame(),
            0,
            pd.DataFrame(),
            pd.DataFrame()
        )
