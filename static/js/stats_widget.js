document.addEventListener("DOMContentLoaded", function () {
  const widget = document.getElementById("stats-widget");
  if (!widget) {
    return; // widget is not on this page
  }

  const url = widget.dataset.url;
  const emptyText = widget.dataset.emptyText;


  function formatDate(isoDate) {
    const parts = isoDate.split("-");
    return parts[2] + "." + parts[1] + "." + parts[0];
  }

  fetch(url, { headers: { "Accept": "application/json" } })
    .then(function (response) {
      if (!response.ok) {
        throw new Error("HTTP " + response.status);
      }
      return response.json();
    })
    .then(function (data) {
      document.getElementById("stat-active").textContent = data.active_contracts;
      document.getElementById("stat-cost").textContent = data.total_monthly_cost + " €";

      const deadlineEl = document.getElementById("stat-deadline");
      if (data.next_deadline === null) {
        deadlineEl.textContent = emptyText;
      } else {
        deadlineEl.textContent =
          formatDate(data.next_deadline.date) + " – " + data.next_deadline.name;
      }
    })
    .catch(function () {
      document.getElementById("stats-error").hidden = false;
    });
});