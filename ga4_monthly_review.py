#!/usr/bin/env python3
"""
GA4 Monthly Site Review
Pulls analytics data for monthly reporting via the GA4 Data API.
Compares current month-to-date against the full prior month.
"""

import os
import sys
from datetime import datetime, timedelta

# Configure credentials
creds_path = os.environ.get(
    "GOOGLE_APPLICATION_CREDENTIALS",
    "./credentials/ga4-service-account.json",
)
os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = creds_path

try:
    from google.analytics.data_v1beta import BetaAnalyticsDataClient
    from google.analytics.data_v1beta.types import (
        RunReportRequest,
        DateRange,
        Metric,
        Dimension,
        OrderBy,
    )
except ImportError:
    print("ERROR: google-analytics-data not installed.")
    print("Run: pip install -r requirements.txt")
    sys.exit(1)

PROPERTY_ID = os.environ.get("GA4_PROPERTY_ID", "YOUR_PROPERTY_ID")

# Dynamic date ranges: current month-to-date vs. full prior month
today = datetime.now()
first_of_month = today.replace(day=1)
last_month_end = first_of_month - timedelta(days=1)
last_month_start = last_month_end.replace(day=1)

REVIEW_START = first_of_month.strftime("%Y-%m-%d")
REVIEW_END = today.strftime("%Y-%m-%d")
PRIOR_START = last_month_start.strftime("%Y-%m-%d")
PRIOR_END = last_month_end.strftime("%Y-%m-%d")

# Labels for column headers
REVIEW_LABEL = f"{first_of_month.strftime('%b')} 1-{today.day}, {today.year}"
PRIOR_LABEL = last_month_start.strftime("%b %Y")


def create_client():
    """Create and return an authenticated GA4 client."""
    try:
        client = BetaAnalyticsDataClient()
        return client
    except Exception as e:
        print(f"AUTH ERROR: {e}")
        sys.exit(1)


def run_report(client, date_ranges, metrics, dimensions=None, order_bys=None, limit=None):
    """Run a GA4 report and return the response."""
    request = RunReportRequest(
        property=f"properties/{PROPERTY_ID}",
        date_ranges=date_ranges,
        metrics=metrics,
        dimensions=dimensions or [],
        order_bys=order_bys or [],
        limit=limit or 10000,
    )
    return client.run_report(request)


def format_metric(name, value):
    """Format metric values for display."""
    if name in ("bounceRate",):
        try:
            return f"{float(value) * 100:.1f}%"
        except (ValueError, TypeError):
            return value
    if name in ("averageSessionDuration",):
        try:
            secs = float(value)
            mins = int(secs // 60)
            remaining = int(secs % 60)
            return f"{mins}m {remaining}s ({secs:.1f}s)"
        except (ValueError, TypeError):
            return value
    try:
        num = float(value)
        if num == int(num):
            return f"{int(num):,}"
        return f"{num:,.2f}"
    except (ValueError, TypeError):
        return value


def print_separator(char="=", width=80):
    print(char * width)


def print_header(title):
    print()
    print_separator("=")
    print(f"  {title}")
    print_separator("=")


# -----------------------------------------------------------------------
# MAIN
# -----------------------------------------------------------------------

def main():
    print_separator("=")
    print("  GA4 MONTHLY SITE REVIEW")
    print(f"  Review period:  {REVIEW_START} to {REVIEW_END}")
    print(f"  Comparison:     {PRIOR_START} to {PRIOR_END}")
    print(f"  Property ID:    {PROPERTY_ID}")
    print_separator("=")

    client = create_client()
    print("\nAuthenticated successfully.\n")

    # --- QUERY 1: Traffic Overview (both months) -----------------------
    print_header("QUERY 1 -- TRAFFIC OVERVIEW (Both Months)")

    traffic_metrics = [
        Metric(name="activeUsers"),
        Metric(name="sessions"),
        Metric(name="screenPageViews"),
        Metric(name="bounceRate"),
        Metric(name="averageSessionDuration"),
        Metric(name="newUsers"),
    ]
    metric_names = ["activeUsers", "sessions", "screenPageViews",
                    "bounceRate", "averageSessionDuration", "newUsers"]

    # Run for review month
    resp_review = run_report(
        client,
        date_ranges=[DateRange(start_date=REVIEW_START, end_date=REVIEW_END)],
        metrics=traffic_metrics,
    )

    # Run for prior month
    resp_prior = run_report(
        client,
        date_ranges=[DateRange(start_date=PRIOR_START, end_date=PRIOR_END)],
        metrics=traffic_metrics,
    )

    print(f"\n{'Metric':<28} {REVIEW_LABEL:>18} {PRIOR_LABEL:>18} {'Change':>12}")
    print("-" * 80)

    review_vals = {}
    prior_vals = {}

    if resp_review.rows:
        for i, name in enumerate(metric_names):
            review_vals[name] = resp_review.rows[0].metric_values[i].value
    if resp_prior.rows:
        for i, name in enumerate(metric_names):
            prior_vals[name] = resp_prior.rows[0].metric_values[i].value

    for name in metric_names:
        rv = review_vals.get(name, "0")
        pv = prior_vals.get(name, "0")
        rv_fmt = format_metric(name, rv)
        pv_fmt = format_metric(name, pv)

        # Calculate change
        try:
            rv_num = float(rv)
            pv_num = float(pv)
            if pv_num != 0:
                pct = ((rv_num - pv_num) / pv_num) * 100
                change_str = f"{pct:+.1f}%"
            else:
                change_str = "N/A"
        except (ValueError, TypeError):
            change_str = "N/A"

        label = {
            "activeUsers": "Active Users",
            "sessions": "Sessions",
            "screenPageViews": "Page Views",
            "bounceRate": "Bounce Rate",
            "averageSessionDuration": "Avg Session Duration",
            "newUsers": "New Users",
        }.get(name, name)

        print(f"{label:<28} {rv_fmt:>18} {pv_fmt:>18} {change_str:>12}")

    if not resp_review.rows and not resp_prior.rows:
        print("\n  [No data returned. GA4 data collection may be new or inactive.]")

    # --- QUERY 2: Traffic Sources (review month) ----------------------
    print_header(f"QUERY 2 -- TRAFFIC SOURCES ({REVIEW_LABEL})")

    resp_sources = run_report(
        client,
        date_ranges=[DateRange(start_date=REVIEW_START, end_date=REVIEW_END)],
        metrics=[
            Metric(name="sessions"),
            Metric(name="activeUsers"),
            Metric(name="bounceRate"),
        ],
        dimensions=[Dimension(name="sessionDefaultChannelGroup")],
        order_bys=[OrderBy(
            metric=OrderBy.MetricOrderBy(metric_name="sessions"),
            desc=True,
        )],
    )

    print(f"\n{'Channel':<30} {'Sessions':>10} {'Users':>10} {'Bounce Rate':>12}")
    print("-" * 65)

    if resp_sources.rows:
        for row in resp_sources.rows:
            channel = row.dimension_values[0].value
            sessions = format_metric("sessions", row.metric_values[0].value)
            users = format_metric("activeUsers", row.metric_values[1].value)
            bounce = format_metric("bounceRate", row.metric_values[2].value)
            print(f"{channel:<30} {sessions:>10} {users:>10} {bounce:>12}")
    else:
        print("  [No data returned.]")

    # --- QUERY 3: Top Content (review month) --------------------------
    print_header(f"QUERY 3 -- TOP CONTENT ({REVIEW_LABEL})")

    resp_content = run_report(
        client,
        date_ranges=[DateRange(start_date=REVIEW_START, end_date=REVIEW_END)],
        metrics=[
            Metric(name="screenPageViews"),
            Metric(name="activeUsers"),
            Metric(name="averageSessionDuration"),
            Metric(name="bounceRate"),
        ],
        dimensions=[
            Dimension(name="pagePath"),
            Dimension(name="pageTitle"),
        ],
        order_bys=[OrderBy(
            metric=OrderBy.MetricOrderBy(metric_name="screenPageViews"),
            desc=True,
        )],
        limit=20,
    )

    print(f"\n{'#':<4} {'Page Path':<40} {'Title':<35} {'Views':>8} {'Users':>8} {'Avg Dur':>10} {'Bounce':>8}")
    print("-" * 117)

    if resp_content.rows:
        for i, row in enumerate(resp_content.rows, 1):
            path = row.dimension_values[0].value
            title = row.dimension_values[1].value
            views = format_metric("screenPageViews", row.metric_values[0].value)
            users = format_metric("activeUsers", row.metric_values[1].value)
            dur = format_metric("averageSessionDuration", row.metric_values[2].value)
            bounce = format_metric("bounceRate", row.metric_values[3].value)

            # Truncate for display
            path_disp = (path[:37] + "...") if len(path) > 40 else path
            title_disp = (title[:32] + "...") if len(title) > 35 else title

            print(f"{i:<4} {path_disp:<40} {title_disp:<35} {views:>8} {users:>8} {dur:>10} {bounce:>8}")
    else:
        print("  [No data returned.]")

    # --- QUERY 4: Geography -------------------------------------------
    print_header(f"QUERY 4 -- GEOGRAPHY ({REVIEW_LABEL})")

    resp_geo = run_report(
        client,
        date_ranges=[DateRange(start_date=REVIEW_START, end_date=REVIEW_END)],
        metrics=[
            Metric(name="activeUsers"),
            Metric(name="sessions"),
        ],
        dimensions=[
            Dimension(name="country"),
            Dimension(name="region"),
        ],
        order_bys=[OrderBy(
            metric=OrderBy.MetricOrderBy(metric_name="sessions"),
            desc=True,
        )],
        limit=15,
    )

    print(f"\n{'#':<4} {'Country':<25} {'Region':<30} {'Users':>10} {'Sessions':>10}")
    print("-" * 82)

    if resp_geo.rows:
        for i, row in enumerate(resp_geo.rows, 1):
            country = row.dimension_values[0].value
            region = row.dimension_values[1].value
            users = format_metric("activeUsers", row.metric_values[0].value)
            sessions = format_metric("sessions", row.metric_values[1].value)
            print(f"{i:<4} {country:<25} {region:<30} {users:>10} {sessions:>10}")
    else:
        print("  [No data returned.]")

    # --- QUERY 5: Devices ---------------------------------------------
    print_header(f"QUERY 5 -- DEVICES ({REVIEW_LABEL})")

    resp_devices = run_report(
        client,
        date_ranges=[DateRange(start_date=REVIEW_START, end_date=REVIEW_END)],
        metrics=[
            Metric(name="sessions"),
            Metric(name="activeUsers"),
            Metric(name="bounceRate"),
        ],
        dimensions=[Dimension(name="deviceCategory")],
        order_bys=[OrderBy(
            metric=OrderBy.MetricOrderBy(metric_name="sessions"),
            desc=True,
        )],
    )

    print(f"\n{'Device':<20} {'Sessions':>10} {'Users':>10} {'Bounce Rate':>12}")
    print("-" * 55)

    if resp_devices.rows:
        total_sessions = sum(int(row.metric_values[0].value) for row in resp_devices.rows)
        for row in resp_devices.rows:
            device = row.dimension_values[0].value
            sess_val = int(row.metric_values[0].value)
            sessions = format_metric("sessions", row.metric_values[0].value)
            users = format_metric("activeUsers", row.metric_values[1].value)
            bounce = format_metric("bounceRate", row.metric_values[2].value)
            pct = f"({sess_val / total_sessions * 100:.1f}%)" if total_sessions else ""
            print(f"{device:<20} {sessions:>10} {pct:>7} {users:>10} {bounce:>12}")
    else:
        print("  [No data returned.]")

    print()
    print_separator("=")
    print("  END OF REPORT")
    print_separator("=")
    print()


if __name__ == "__main__":
    main()
