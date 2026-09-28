// Base URL for the FastAPI backend. Change this one line when the API
// moves (e.g. from local uvicorn to a deployed URL) — every page that
// loads this file picks up the change automatically.
const API_BASE_URL = "http://127.0.0.1:8000";

function getAuthHeaders() {
    const token = localStorage.getItem('authToken');

    return {
        'Content-Type' : 'application/json',
        ...(token ? { 'Authorization': `Bearer ${token}` } : {})
    };
}


const API = {
    async fetchEvents() {
        const response = await fetch(`${API_BASE_URL}/calendar`, {
            method: 'GET',
            headers: getAuthHeaders()
        }) 

        //make bette error handling
        if(!response.ok){
            throw new Error(`Failed: ${response.statusText}`);
        }

        //Need to fix model so it matches fields of fullcal later
        //temp fix just map to correct key names
        const rawEvent = await response.json();

        return rawEvent.map(item => ({
            id: item.id,
            title: item.name,
            start: item.time,
            extendedProps: {
                place: item.place,
                info: item.info,
                type: item.type
            }
        })
        );

        // return await response.json();
    }
};

