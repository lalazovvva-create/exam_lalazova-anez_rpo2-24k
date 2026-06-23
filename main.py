from pymongo import MongoClient
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import pymysql

conn = pymysql.connect(
    host="localhost",
    user="root",
    password="1234",
    database="fintech_api"
)

data = pd.read_sql("""
SELECT
    a.application_id,
    a.requested_amount,
    a.approved_amount,
    a.status,
    a.application_date,
    HOUR(a.application_date) AS hour,
    DATE(a.application_date) AS date,
    u.region
FROM Applications a
JOIN Users u
ON a.user_id = u.user_id
""", conn)

client = MongoClient("mongodb://localhost:27017")
db = client["fintech_api"]
collection = db["audit_payloads"]

for doc in collection.find().limit(5):
    print(
        doc["application_id"],
        doc["scoring_results"]["bki_history"]["score_value"]
    )

region_stats = data.groupby("region")["requested_amount"].agg(["mean", "std"])
data = data.merge(region_stats, on="region", how="left")
data["std"] = data["std"].replace(0, np.nan).fillna(1)

data["z_score"] = (
    data["requested_amount"] - data["mean"]
) / data["std"]
anomalies = data[abs(data["z_score"]) > 2]
print(anomalies[["application_id", "region", "requested_amount", "z_score"]])

hourly = data.groupby("hour").size()
plt.figure(figsize=(8, 5))
plt.bar(hourly.index, hourly.values)
plt.title("Өтінімдер саны сағат бойынша")
plt.xlabel("Сағат")
plt.ylabel("Өтінім саны")
plt.show()


data["rejected"] = (data["status"] == "Rejected").astype(int)
rejections = data.groupby("date")["rejected"].mean() * 100
plt.figure(figsize=(8, 5))
plt.plot(rejections.index, rejections.values, marker="o")
plt.title("Скоринг жүйесінің бас тарту пайызы")
plt.xlabel("Күн")
plt.ylabel("Пайыз (%)")
plt.show()

conn.close()
client.close()