import requests

url = "https://api.fda.gov/drug/label.json"

params = {
    "limit": 1
}

try:
    response = requests.get(url, params=params, timeout=30)

    print("HTTP Status:", response.status_code)

    response.raise_for_status()

    data = response.json()

    print("API connection successful!")
    print("Total records:", data["meta"]["results"]["total"])
    print("Available fields:", list(data["results"][0].keys()))

except requests.exceptions.RequestException as error:
    print("Connection error:", error)

except (KeyError, ValueError) as error:
    print("Data parsing error:", error)