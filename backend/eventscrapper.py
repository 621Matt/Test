# grab events 2 or 3 weeks out 
# reason to prevent uncc website from crashing from to many requests




# import json
# import requests


# def fetch_events_api():
#     # Localist API endpoint for campus events
#     url = "https://campusevents.charlotte.edu/api/2/events"

#     # Send an HTTP GET request to the endpoint
#     response = requests.get(url)

#     if response.status_code == 200:
#         data = response.json()
#         events_list = data.get("events", [])

#         print(f"Retrieved {len(events_list)} events:\n")

#         for item in events_list:
#             event = item.get("event", {})
#             title = event.get("title")
#             location = event.get("location_name", "Location not specified")
#             start_date = event.get("first_date")
#             event_url = event.get("localist_url")

#             print(f" Event: {title}")
#             print(f" Date: {start_date}")
#             print(f" Location: {location}")
#             print(f" Link: {event_url}")
#             print("-" * 40)
#     else:
#         print(f"Failed to fetch data. Status code: {response.status_code}")


# if __name__ == "__main__":
#     fetch_events_api()

import sys
import requests

# Set stdout encoding to utf-8 to avoid Windows console Unicode errors
sys.stdout.reconfigure(encoding="utf-8")

def fetch_all_events():
    base_url = "https://campusevents.charlotte.edu/api/2/events"
    all_events = []
    page = 1
    per_page = 100  # Localist API maximum items per page

    while True:
        # Request a specific page with maximum results per page
        params = {"pp": per_page, "page": page}
        response = requests.get(base_url, params=params)

        if response.status_code != 200:
            print(f"Failed on page {page}. Status code: {response.status_code}")
            break

        data = response.json()
        events = data.get("events", [])

        # Stop when no events are returned
        if not events:
            break

        all_events.extend(events)

        # Check total pages metadata provided by the API
        page_info = data.get("page", {})
        total_pages = page_info.get("total", page)

        print(f"Fetched page {page} of {total_pages} ({len(events)} events)")

        if page >= total_pages:
            break

        page += 1

    print(f"\nSuccessfully retrieved total of {len(all_events)} events:\n")
    

    # Display results
    for item in all_events:
        event = item.get("event", {})
        title = event.get("title")
        start_date = event.get("first_date")
        location = event.get("location_name")
        description = event.get("description_text")

        instances = event.get("event_instances", [])
        start_time =  instances[0]["event_instance"]["start"] if instances else None
        end_time = instances[0]["event_instance"]["end"] if instances else None
    return all_events