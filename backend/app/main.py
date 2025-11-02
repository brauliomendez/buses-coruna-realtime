import json
import pandas as pd
import requests
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import Response
from fastapi.middleware.cors import CORSMiddleware

# Lambda function (AWS)
#from mangum import Mangum

API_URL_LINES = "https://csc-api.coruna.eu/api-manager/server/api/v1/lineas_bus/getAssets"
API_URL_STOPS = "https://csc-api.coruna.eu/api-manager/server/api/v1/paradas_bus/getAssets"
API_HEADERS = {"x-op-apikey": "753108775e2541978787e91ebad2aade"}


def get_lines_info():
    response = requests.get(API_URL_LINES, headers=API_HEADERS, timeout=5)
    response.raise_for_status()
    lines_raw = response.json()

    routes = []
    for line in lines_raw:
        line_routes = []
        line_info = line.get("CSC_Linea_Bus", {})
        if line_info:
            for route in line_info.get("rutas", []):
                stops = []
                for stop in route["paradas"]:
                    stops.append({
                        "id": stop["id_parada"],
                        "name": stop["nombre"],
                        # enlaces
                        "latitude": stop["location"]["coordinates"][0],
                        "longitude": stop["location"]["coordinates"][1]
                    })

                line_routes.append({
                    "id": route["id_ruta"],
                    "stops": stops
                })

            routes.append({
                "id": line["CSC_Linea_Bus"]["idLinea"],
                "name": line["CSC_Linea_Bus"]["nombre"],
                "color": f'#{line["CSC_Linea_Bus"]["color_linea"]}',
                "routes": line_routes
            })

    stops = []
    for line2 in lines_raw:
        line_info = line2.get("CSC_Linea_Bus", {})
        for route in line_info.get("rutas", []):
            for stop in route.get("paradas", []):
                location = stop.get("location") or {}
                coordinates = location.get("coordinates") or [None, None]
                stops.append(
                    {
                        "stop_id": stop.get("id_parada"),
                        "stop_name": stop.get("nombre"),
                        "latitude": coordinates[0],
                        "longitude": coordinates[1],
                    }
                )

    columns = ["stop_id", "stop_name", "latitude", "longitude"]
    stops_df = pd.DataFrame(stops, columns=columns)
    stops_df = stops_df.drop_duplicates()

    return routes, stops_df

def get_realtime_stops_etas():
    response = requests.get(API_URL_STOPS, headers=API_HEADERS, timeout=10)
    response.raise_for_status()
    data = response.json()

    records = []
    for stop in data:
        next_buses = stop.get("CSC_Parada_Bus", {}).get("buses") or []
        for bus in next_buses:
            records.append(
                {
                    "stop_id": stop["_id"]["assetId"],
                    "bus_id": bus["bus"],
                    "line": bus["linea"],
                    "color": f'#{bus["color_linea"]}',
                    "eta": bus["t_llegada"],
                }
            )

    df = pd.DataFrame(records)
    df["eta"] = pd.to_numeric(df["eta"], errors="coerce")
    return df

'''
routes, stops_df = get_lines_info()

with open("routes.json", "w", encoding="utf-8") as json_file:
    json.dump(routes, json_file, ensure_ascii=False, indent=2)

stops_df.to_csv("stops.csv", index=False)
'''

BASE_DIR = Path(__file__).parent

def get_realtime_buses():
    lines_df = pd.read_csv(BASE_DIR / "stops.csv")

    etas_df = get_realtime_stops_etas()
    nearest_stops_df = etas_df.loc[etas_df.groupby('bus_id')['eta'].idxmin()]

    #etas_df.to_csv("etas.csv", index=False)
    #nearest_stops_df.to_csv("nearest_stop.csv", index=False)

    df_merged = pd.merge(lines_df, nearest_stops_df, left_on='stop_id', right_on='stop_id')
    #df_merged.to_csv("merged.csv", index=False)
    return df_merged


with open(BASE_DIR / "routes.json", "r", encoding="utf-8") as json_file:
    routes = json.load(json_file)

app = FastAPI()

# Comment this for Lambda function (AWS)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root() -> dict:
    return {"message": "Si, funciona."}

@app.get("/routes")
def get_routes():
    return Response(json.dumps(routes), media_type="application/json")

@app.get("/realtime-buses")
def realtime_buses():
    df = get_realtime_buses()
    payload = df.to_dict(orient="records")
    return Response(json.dumps(payload), media_type="application/json")

# Lambda function (AWS)
# handler = Mangum(app)
