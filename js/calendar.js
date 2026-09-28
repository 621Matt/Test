// TODO -fix var names for better readability

document.addEventListener("DOMContentLoaded", function () {
  const calendarDIV = document.getElementById("calendar");
  const modal = document.getElementById("myModal");
  const eventInfo = document.getElementById("eventModal");
  const eventForm = document.getElementById("eventForm");
  const cancelBtn = document.getElementById("cancelForm");

  const calendar = new FullCalendar.Calendar(calendarDIV, {
    initialView: "dayGridMonth",
    headerToolbar: {
      left: "prev,next today",
      center: "title",
      right: "dayGridMonth,timeGridWeek,timeGridDay addEventButton",
    },

    // fix so that unselect it prompts event creation / autofills date
    // selectable: true,
    // select: function() {
    //     modal.showModal();
    // },

    events: async function (info, successCallback, failureCallback) {
      try {
        const events = await API.fetchEvents();
        successCallback(events);
      } catch (error) {
        console.error("Fetch Failed:", error);
        failureCallback(error);
      }
    },

    eventClick: function(info){
      eventInfo.innerHTML = `<h3>${info.event.title}</h3>
      <p>${info.event.extendedProps['info']}</p>
      `
      eventInfo.showModal();
    },

    customButtons: {
      addEventButton: {
        text: "Create Event",
        click: function () {
          // console.log('oh yea');
          modal.showModal();
        },
      },
    },
  });

  calendar.render();

  // Event Creation Form
  cancelBtn.addEventListener("click", () => {
    eventForm.reset();
    modal.close();
  });

  eventForm.addEventListener("submit", async function (e) {
    e.preventDefault();

    const formData = new FormData(eventForm);
    const rawData = Object.fromEntries(formData.entries());

    const eventData = {
      name: rawData.name?.trim(),
      time: rawData.time, 
      place: rawData.place?.trim() || null,
      info: rawData.info?.trim() || "No description provided",
      type: rawData.type || "event",
    };

    try {
      await API.createEvent(eventData);
      calendar.refetchEvents();
      eventForm.reset();
      modal.close();
    } catch (error) {
      console.error("Creation failed", error);
    }
  });
});
