(function () {
  var form = document.getElementById("income-finder-form");
  var input = document.getElementById("income-finder-input");
  var status = document.getElementById("income-finder-status");
  var results = document.getElementById("income-finder-results");
  var dataNode = document.getElementById("income-finder-data");
  if (!form || !input || !status || !results || !dataNode) return;

  var rows = JSON.parse(dataNode.textContent || "[]");

  function money(value) {
    return "$" + Number(value).toLocaleString("en-US");
  }

  form.addEventListener("submit", function (event) {
    event.preventDefault();
    var income = Number(input.value);
    if (!isFinite(income) || income < 0) {
      status.textContent = "Enter a monthly income of zero or more.";
      results.innerHTML = "";
      return;
    }

    var matched = [];
    var unknown = [];
    rows.forEach(function (row) {
      if (row.income === null || row.income === undefined || row.income === "") {
        unknown.push(row);
      } else if (income >= Number(row.income)) {
        matched.push(row);
      }
    });

    matched.sort(function (a, b) {
      return Number(a.income) - Number(b.income) || a.country.localeCompare(b.country);
    });

    status.textContent =
      matched.length +
      " programs have a recorded monthly USD figure at or below " +
      money(income) +
      ". This is not an eligibility decision.";

    var html = "<h2>Meets the recorded monthly USD figure</h2>";
    if (!matched.length) {
      html += "<p>No active program has a recorded monthly USD figure at or below this income.</p>";
    } else {
      html += "<ul class=\"list-plain\">";
      matched.forEach(function (row) {
        html +=
          "<li><a href=\"" +
          row.href +
          "\">" +
          row.country +
          "</a>: recorded figure " +
          money(row.income) +
          (row.rule ? ". Stated rule: " + row.rule : "") +
          "</li>";
      });
      html += "</ul>";
    }

    html += "<h2>Monthly USD figure not officially stated</h2><ul class=\"list-plain\">";
    unknown.forEach(function (row) {
      html +=
        "<li><a href=\"" +
        row.href +
        "\">" +
        row.country +
        "</a>: not officially stated" +
        (row.rule ? ". Stated rule: " + row.rule : "") +
        "</li>";
    });
    html += "</ul>";
    results.innerHTML = html;
  });
})();
