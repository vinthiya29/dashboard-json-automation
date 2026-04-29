import mysql.connector
import pandas as pd
import json


conn = mysql.connector.connect(
    host="hostname",
    user="root",
    password="password",
    database="db_name"
)

# pan details v2 overall daily query used

query = """
with analysis as (
SELECT start_id,record_date
FROM validation.index_recorder
where table_name='kyc_pan_details_api'
and record_date >=(CURDATE() - INTERVAL 1 DAY)
order by auto_id asc
limit 1
)

SELECT *,
Befisc_Supreme / Total * 100 AS BEFISC_PERCENTAGE

FROM
(
select
ADDTIME(DATE(created_on), MAKETIME(HOUR(created_on),0,0)) as date_hour,
count(*) as Total,

SUM(CASE WHEN source='V1' THEN 1 ELSE 0 END) AS IT_Source,
SUM(CASE WHEN source='V2' THEN 1 ELSE 0 END) AS Befisc_Supreme,
SUM(CASE WHEN source='V4' THEN 1 ELSE 0 END) AS BEFFISC_DOB,
SUM(CASE WHEN source='V9' THEN 1 ELSE 0 END) AS SOFTI_DOB,
SUM(CASE WHEN source='V7' and http_status_code=200 THEN 1 ELSE 0 END) AS Cached,
SUM(CASE WHEN source is null and http_status_code!=200 THEN 1 ELSE 0 END) AS Source_null

from validation.kyc_pan_details_api
WHERE id >= (select start_id from analysis)
and service_id='87'

group by DATE(created_on),HOUR(created_on)
)a
"""

df = pd.read_sql(query, conn)

# output table
final_data = []

for _, row in df.iterrows(): # _ -> to ignore row index number

    source_counts = {
        "IT_Source": int(row["IT_Source"]),
        "UTIITSL": int(row["Befisc_Supreme"]),
        "BEFFISC_DOB": int(row["BEFFISC_DOB"]),
        "SOFTI_DOB": int(row["SOFTI_DOB"]),
        "Cached": int(row["Cached"]),
        "Source null": int(row["Source_null"])
    }

    befisc = {
        "BEFISC_PERCENTAGE": round(float(row["BEFISC_PERCENTAGE"]), 2)
    }

    final_data.append({
        "date_time": row["date_hour"].strftime("%d-%m-%Y %H:%M"),
        "level": "hourly",
        "source_counts": json.dumps(source_counts),
        "BEFISC %": json.dumps(befisc)
    })

# convert to data frame
final_df = pd.DataFrame(final_data)

# to save file
final_df.to_csv("dashboard_output.csv", index=False)

print(final_df)