document.addEventListener("DOMContentLoaded", function () {
  const calendarDIV = document.getElementById("calendar");
  const calendar = new FullCalendar.Calendar(calendarDIV, {
    initialView: "dayGridMonth",
    headerToolbar: {
      left: "prev,next today",
      center: "title",
      right: "dayGridMonth,timeGridWeek,timeGridDay",
    },
    selectable: true,

    events: async function(info, successCallback, failureCallback) {
        try {
            const events = await API.fetchEvents();
            successCallback(events);
        } catch (error) {
            console.error(error);
            failureCallback(error);
        }
    }

    


  });

  calendar.render();
});
