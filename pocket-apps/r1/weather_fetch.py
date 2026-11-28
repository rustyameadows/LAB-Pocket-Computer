#!/usr/bin/python3
"""Fetch a Pocket Companion weather frame for chosen coordinates from Open-Meteo."""
import argparse
import datetime
import json
from urllib.parse import urlencode
from urllib.request import urlopen
from companion import _reading


def condition(code):
    if code == 0: return "Clear"
    if code == 1: return "Mostly clear"
    if code == 2: return "Partly cloudy"
    if code == 3: return "Overcast"
    if code in (45,48): return "Fog"
    if code in (56,57,66,67): return "Freezing rain"
    if code in (51,53,55): return "Drizzle"
    if code in (61,63,65,80,81,82): return "Rain"
    if code in (71,73,75,77,85,86): return "Snow"
    if code in (95,96,99): return "Thunderstorm"
    return "Unknown"


def packet(place, result):
    current = result["current"]
    daily = result["daily"]
    rows=[]
    for day, low, high in zip(daily["time"],daily["temperature_2m_min"],daily["temperature_2m_max"]):
        rows.append([datetime.date.fromisoformat(day).strftime("%a").upper(),low,high])
    data={"place":place,"source":"Open-Meteo","temp_c":current["temperature_2m"],"humidity":current["relative_humidity_2m"],
          "condition":condition(current["weather_code"]), "high_c":rows[0][2],"low_c":rows[0][1],
          "updated":current["time"].replace("T"," "),"forecast":rows[:7]}
    if _reading(data) is None:
        raise ValueError("Forecast contains missing or unsupported values")
    return {"v":1,"type":"weather","data":data}


def fetch(latitude,longitude,place):
    if not (-90<=latitude<=90 and -180<=longitude<=180):
        raise ValueError("Coordinates are out of range")
    query=urlencode(dict(latitude=latitude,longitude=longitude,timezone="auto",forecast_days=5,
                         current="temperature_2m,relative_humidity_2m,weather_code",
                         daily="temperature_2m_min,temperature_2m_max"))
    with urlopen("https://api.open-meteo.com/v1/forecast?"+query,timeout=10) as response:
        result=json.load(response)
    return packet(place,result)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("latitude",type=float)
    parser.add_argument("longitude",type=float)
    parser.add_argument("--place",required=True)
    args=parser.parse_args()
    try:
        print(json.dumps(fetch(args.latitude,args.longitude,args.place),separators=(",",":")))
    except (OSError,KeyError,IndexError,TypeError,ValueError) as error:
        parser.exit(1,"Weather fetch failed: "+str(error)+"\n")
