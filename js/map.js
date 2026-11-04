// ---Problems---
//two markers at same location should display side by side but instead newer marker overlaps old
//takes a second to get user location so it should display a loading sign or something
//styling looks like hot ass

var markersLayer = L.layerGroup();
var map = L.map("map", {
  // maxZoom: 18,
  // minZoom: 10,
}).setView([35.3064, -80.7341], 15);

L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
  attribution:
    '&copy; <a href="http://www.openstreetmap.org/copyright">OpenStreetMap</a>',
}).addTo(map);

let route = null;

// Gives directions to event based on user's current location
function startRoute(destLat, destLong) {
  if (route) {
    map.removeControl(route);
    route = null;
  }

  const loader = document.getElementById("map-loader");
  if (loader) loader.style.display = "block";

  map.locate();
  map.closePopup();

  map.once("locationfound", function (e) {
    // console.log(e.latlng)
    if (loader) loader.style.display = "none";

    route = L.Routing.control({
      waypoints: [L.latLng(e.latlng), L.latLng(destLat, destLong)],
      lineOptions: {
        styles: [{ color: "#00703c", weight: 5, opacity: 0.8 }],
      },
      draggableWaypoints: false,
      addWaypoints: false,
      collapsible: true,
    }).addTo(map);
  });

  map.once("locationerror", function (e) {
    if (loader) loader.style.display = "none";
    alert(e.message);
  });
}

//Gets users cal events and (title, location)
async function getEvents() {
  try {
    markersLayer.clearLayers();
    const sidebarList = document.getElementById("sidebar-events");
    sidebarList.innerHTML = "";
    const unfilteredEvents = await API.fetchEvents();
    const filteredEvents = [];

    for (let i = 0; i < unfilteredEvents.length; i++) {
      const event = unfilteredEvents[i];
      const place = event.extendedProps?.place;
      const lat = event.extendedProps?.lat;
      const long = event.extendedProps?.long;

      console.log(event)

      if (
        place &&
        place !== "Location to be announced" &&
        lat != null &&
        long != null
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

    for (let i = 0; i < filteredEvents.length; i++) {
      // console.log(filteredEvents[i]);
      // Making event markers for map
      const lat = filteredEvents[i][4];
      const long = filteredEvents[i][5];
      let marker = L.marker([filteredEvents[i][4], filteredEvents[i][5]]).addTo(
        map,
      );
      marker.bindPopup(
        `<h1>Name: ${filteredEvents[i][0]}</h1>` +
          `<p>Date: ${filteredEvents[i][1]}-${filteredEvents[i][2]}</p>` +
          `<p>Location: ${filteredEvents[i][3]} </p>` +
          `<button type="button" onclick="startRoute(${lat}, ${long})">Get Directions!</button>`,
      );
      markersLayer.addLayer(marker);
      // console.log(filteredEvents[i])

      // Making sidebar cards
      const card = document.createElement("div");
      card.className = "event-card";
      card.style.cssText =
        "background: #f8f9fa; border: 1px solid #00703c; border-left: 4px solid #00703c; padding: 12px; margin-bottom: 12px; border-radius: 6px; cursor: pointer; transition: background 0.2s;";
      card.innerHTML =
        `<h4 style="margin: 0 0 4px 0; font-size: 1rem; color: #333;">${filteredEvents[i][0]}</h1>` +
        // `<p>Date: ${filteredEvents[i][1].replace("T", " ")}</p>` +
        `<p style="margin: 0 0 4px 0; font-size: 0.85rem; color: #666;">Location: ${filteredEvents[i][3]} </p>` +
        `<button style="margin: 0 0 4px 0; font-size: 0.85rem; color: #666;" type="button" onclick="startRoute(${lat}, ${long})">Get Directions!</button>`;
      
      //Css hover effects
      card.addEventListener("mouseenter", () => {
        card.style.background = "#b6b8bb";
      });
      card.addEventListener("mouseleave", () => {
        card.style.background = "#f8f9fa";
      });

      //Zoom to map event
      card.addEventListener("click", () => {
        map.flyTo([lat, long], 17, {
          animate: true,
          duration: 1.0,
        });
        marker.openPopup();
      });
      sidebarList.appendChild(card);
    }
  } catch (e) {
    console.error("Failed to load map events:", e);
  }
}

getEvents();
