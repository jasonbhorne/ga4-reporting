# GA4 Reporting

A ready-to-run Python template that replaces manual GA4 dashboard clicks with a single command. Pulls traffic, content, source, geography, and device data via the GA4 Data API and generates a month-over-month comparison report in seconds.

## Reports Generated

1. **Traffic Overview** - Active users, sessions, page views, bounce rate, session duration (current vs. prior month with % change)
2. **Traffic Sources** - Sessions by channel group (Organic Search, Direct, Social, etc.)
3. **Top Content** - Most viewed pages with engagement metrics
4. **Geography** - Top regions by session count
5. **Devices** - Desktop vs. mobile vs. tablet breakdown

## Setup

### 1. Create a Google Cloud Project

```bash
# Install the gcloud CLI, then:
gcloud projects create my-ga4-project
gcloud config set project my-ga4-project
```

### 2. Enable the GA4 Data API

```bash
gcloud services enable analyticsdata.googleapis.com
```

### 3. Create a Service Account

```bash
gcloud iam service-accounts create ga4-reader \
  --display-name="GA4 Data Reader"

gcloud iam service-accounts keys create credentials/ga4-service-account.json \
  --iam-account=ga4-reader@my-ga4-project.iam.gserviceaccount.com
```

### 4. Grant Access in GA4

1. Go to GA4 Admin > Property Access Management
2. Add the service account email (from the JSON file)
3. Grant "Viewer" role

### 5. Configure

```bash
export GA4_PROPERTY_ID="123456789"
export GOOGLE_APPLICATION_CREDENTIALS="./credentials/ga4-service-account.json"
```

Find your Property ID in GA4 Admin > Property Settings.

## Usage

```bash
pip install -r requirements.txt
python ga4_monthly_review.py
```

## Sample Output

```
================================================================================
  GA4 MONTHLY SITE REVIEW
  Review period:  2026-03-01 to 2026-03-05
  Comparison:     2026-02-01 to 2026-02-28
================================================================================

Metric                         Current Month    Prior Month       Change
--------------------------------------------------------------------------------
Active Users                              42             38        +10.5%
Sessions                                  65             51        +27.5%
Page Views                               148            112        +32.1%
Bounce Rate                            54.2%          61.3%         -7.1%
```

## Requirements

- Python 3.8+
- google-analytics-data

## License

MIT
