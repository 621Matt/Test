var markersLayer = L.layerGroup();
var map = L.map("map", {
  // maxZoom: 18,
  // minZoom: 13,
  // maxBounds: [
  //   [35.3168, -80.742],
  //   [35.298, -80.7225],
  // ],
}).setView([35.3064, -80.7341], 15);

L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
  attribution:
    '&copy; <a href="http://www.openstreetmap.org/copyright">OpenStreetMap</a>',
}).addTo(map);


//Gets users cal events and (title, location)
async function getEvents() {
  try {
    const unfilteredEvents = await API.fetchEvents();
    const filteredEvents = [];

    for (let i = 0; i < unfilteredEvents.length; i++) {
      const event = unfilteredEvents[i]
      const place = event.extendedProps?.place;
      const lat = event.extendedProps?.lat;
      const long = event.extendedProps?.long;

      if (place && place !== "Location to be announced" && lat != null && long != null) {
        filteredEvents.push([
          unfilteredEvents[i].title,
          unfilteredEvents[i].start,
          unfilteredEvents[i].end,
          unfilteredEvents[i].extendedProps.place,
          unfilteredEvents[i].extendedProps.lat,
          unfilteredEvents[i].extendedProps.long,
        ]);
      }
    }

    for (let i = 0; i < filteredEvents.length; i++) {
      // console.log(filteredEvents[i]);
      var marker = L.marker([filteredEvents[i][4], filteredEvents[i][5]]).addTo(
        map,
      );
      marker.bindPopup(
        `<h1>Name: ${filteredEvents[i][0]}</h1>` +
          `<p>Date: ${filteredEvents[i][1]}-${filteredEvents[i][2]}</p>` +
          `<p>Location: ${filteredEvents[i][3]} </p>`,
      );
      // console.log(filteredEvents[i])
    }
  } catch (e) {
    console.error("Failed to load map events:", e);
  }
}

getEvents();

// needs value validation
//filter out events without location
//sometimes doesnt assign the correct coords -> in eventlocation.py
//two markers at same location should display side by side
