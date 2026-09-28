// TODO: 1. filter events to remove events that are just reminders like "Spring 2027 Schedule of Classes available on the web -- UNC Academic Calendar"
//       2. allow users to filter events based on experience (virtual, in-person), event type (info session, lecture & presentation, etc), and maybe more...

const API_BASE_URL = "http://127.0.0.1:8000";

async function loadEvents() {
    try {

    const loading_screen = document.getElementById("loading");
    const response = await fetch(`${API_BASE_URL}/api/events`);
    if(!response) {
        throw new Error(`HTTP error: ${response.status}`);
    }

    const data = await response.json();
    
    const container = document.getElementById("events-container");

    // Waits 2 secs to display events + Hides "Loading Events" text once events are loaded in
    setTimeout(() => {
  
    loading_screen.style.display = "none";

    data.events.forEach(item => {
        const event = item.event;
        const eventDiv = document.createElement("div");
    
        eventDiv.innerHTML = `
            <h2>${event.title}</h2>
            <p>Date: ${event.first_date}</p>
            <p>Location: ${event.location_name || "No Location Added"}</p>
            <a href="${event.localist_url}" target="_blank">View Event</a>
            <p>Description: ${event.description || "No Description Provided"}</p>
            <p> ----- </p>
        `;
        container.appendChild(eventDiv);
    });
  }, 2000);


} catch (error) {
    console.error("Failed to load events:", error);
}
} 

loadEvents();