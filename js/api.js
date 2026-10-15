// Base URL for the FastAPI backend. Change this one line when the API
// moves (e.g. from local uvicorn to a deployed URL) — every page that
// loads this file picks up the change automatically.

// TODO: add refresh tokens so users do not have to sign in every hour.

const API_BASE_URL = "http://127.0.0.1:8000";

function getAuthHeaders() {
  const token = localStorage.getItem("authToken");

  return {
    "Content-Type": "application/json",
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
  };
}

async function getApiError(response, fallback) {
  try {
    const body = await response.json();
    if (typeof body.detail === "string") return body.detail;
    if (Array.isArray(body.detail) && body.detail[0]?.msg) return body.detail[0].msg;
  } catch (error) {
    // The response did not contain JSON.
  }
  return fallback;
}



const API = {
  async fetchEvents() {
    const response = await fetch(`${API_BASE_URL}/calendar`, {
      method: "GET",
      headers: getAuthHeaders()
    });

    if (!response.ok) {
      throw new Error(await getApiError(response, `Failed to fetch calendar events: ${response.statusText}`));
    }

    const rawEvents = await response.json();

    const formattedEvents = rawEvents.map((item) => ({
      id: item.id,
      title: item.name,
      start: item.start_time,
      end: item.end_time,
      extendedProps: {
        place: item.place,
        info: item.info,
        type: item.type,
        sourceKind: item.source_kind,
        sourceId: item.source_id,
        sourceUrl: item.source_url,
      },
    }));

    return formattedEvents;
  },

  async createEvent(eventData) {
    const response = await fetch(`${API_BASE_URL}/calendar`, {
      method: "POST",
      headers: getAuthHeaders(),
      body: JSON.stringify(eventData),
    });

    if (!response.ok) {
      throw new Error(await getApiError(response, `Failed to create calendar event: ${response.statusText}`));
    }

    return await response.json();
  },

  async updateEvent(eventId, updatedData) {
    const response = await fetch(`${API_BASE_URL}/calendar/${eventId}`, {
      method: "PUT",
      headers: getAuthHeaders(),
      body: JSON.stringify(updatedData)
    });

    if(!response.ok){
      throw new Error(await getApiError(response, `Failed to update calendar event: ${response.statusText}`));
    }

    const item = await response.json();

    const formattedUpdatedEvent = {
      id: item.id,
      title: item.name,
      start: item.start_time,
      end: item.end_time,
      extendedProps: {
        place: item.place,
        info: item.info,
        type: item.type,
        sourceKind: item.source_kind,
        sourceId: item.source_id,
        sourceUrl: item.source_url,
      },
    };

    return formattedUpdatedEvent;
  },

  async deleteEvent(eventId) {
    const response = await fetch(`${API_BASE_URL}/calendar/${eventId}`, {
      method: "DELETE",
      headers: getAuthHeaders()
    });

    if(!response.ok) {
      throw new Error(await getApiError(response, `Failed to delete calendar event: ${response.statusText}`));
    }

    return true;
  },

  async getNotificationPreferences() {
    const response = await fetch(`${API_BASE_URL}/notifications/preferences`, {
      headers: getAuthHeaders()
    });
    if (!response.ok) {
      throw new Error(await getApiError(response, "Notification settings could not be loaded"));
    }
    return response.json();
  },

  async updateNotificationPreferences(settings) {
    const response = await fetch(`${API_BASE_URL}/notifications/preferences`, {
      method: "PUT",
      headers: getAuthHeaders(),
      body: JSON.stringify(settings)
    });
    if (!response.ok) {
      throw new Error(await getApiError(response, "Notification settings could not be saved"));
    }
    return response.json();
  },

  async requestEmailVerification() {
    const response = await fetch(`${API_BASE_URL}/notifications/email/verification`, {
      method: "POST",
      headers: getAuthHeaders()
    });
    if (!response.ok) {
      throw new Error(await getApiError(response, "Verification email could not be sent"));
    }
    return response.json();
  },

  async verifyEmail(token) {
    const response = await fetch(`${API_BASE_URL}/notifications/email/verify`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ token })
    });
    if (!response.ok) {
      throw new Error(await getApiError(response, "Email verification failed"));
    }
    return response.json();
  },

  async sendNotificationTest(channel) {
    const response = await fetch(`${API_BASE_URL}/notifications/test/${channel}`, {
      method: "POST",
      headers: getAuthHeaders()
    });
    if (!response.ok) {
      throw new Error(await getApiError(response, `${channel} test could not be sent`));
    }
    return response.json();
  }

};
