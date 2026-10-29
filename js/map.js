// Address to Lat, Long
// const coords = [];
// const events = []

//Gets users cal events and (title, location)
async function getEvents() {
  const unfilteredEvents = await API.fetchEvents();
  const filteredEvents = [];

  for (let i = 0; i < unfilteredEvents.length; i++) {
    if (
      (unfilteredEvents[i].extendedProps.place !== "Location to be announced") |
      null
    ) {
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

  // return filteredEvents;

  for (let i = 0; i < filteredEvents.length; i++) {
    // console.log(filteredEvents[i]);
    var marker = L.marker([filteredEvents[i][4], filteredEvents[i][5]]).addTo(
      map,
    );
    marker.bindPopup(
      `<h1>Name: ${filteredEvents[i][0]}</h1>` +
      `<p>Date: ${filteredEvents[i][1]}-${filteredEvents[i][2]}</p>` +
      `<p>Location: ${filteredEvents[i][3]} </p>`
    );
  }
}

var map = L.map("map", {
  // maxZoom: 18,
  // minZoom: 15,
  // maxBounds: [
  //   [35.3168, -80.742],
  //   [35.298, -80.7225],
  // ],
}).setView([35.3064, -80.7341], 15);

// const testAdd = "8845 Craver Road, Charlotte, NC 28223";
// const testAdd2 = "Hechenbleikner Lake";

L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
  attribution:
    '&copy; <a href="http://www.openstreetmap.org/copyright">OpenStreetMap</a>',
}).addTo(map);

getEvents();

// needs value validation
//filter out events without location
//sometimes doesnt assign the correct coords -> in eventlocation.py
//two markers at same location should display side by side
