(function () {
  var table = document.querySelector("[data-compare-table]");
  if (!table) return;

  var tbody = table.querySelector("tbody");
  var rows = Array.prototype.slice.call(tbody.querySelectorAll("tr"));
  var cards = Array.prototype.slice.call(document.querySelectorAll("[data-compare-card]"));
  var search = document.querySelector("#filter-search");
  var region = document.querySelector("#filter-region");
  var renewable = document.querySelector("#filter-renewable");
  var confidence = document.querySelector("#filter-confidence");
  var reset = document.querySelector("#filter-reset");
  var count = document.querySelector("[data-visible-count]");
  var sortState = { key: "country", dir: "asc" };

  function text(value) {
    return (value || "").toString().toLowerCase();
  }

  function matches(el) {
    var q = text(search && search.value);
    var regionValue = region ? region.value : "";
    var renewableValue = renewable ? renewable.value : "";
    var confidenceValue = confidence ? confidence.value : "";
    var hay = text(el.getAttribute("data-search"));
    if (q && hay.indexOf(q) === -1) return false;
    if (regionValue && el.getAttribute("data-region") !== regionValue) return false;
    if (renewableValue && el.getAttribute("data-renewable") !== renewableValue) return false;
    if (confidenceValue && el.getAttribute("data-confidence") !== confidenceValue) return false;
    return true;
  }

  function compare(a, b) {
    var key = sortState.key;
    var dir = sortState.dir === "desc" ? -1 : 1;
    var av = a.getAttribute("data-" + key) || "";
    var bv = b.getAttribute("data-" + key) || "";
    var an = parseFloat(av);
    var bn = parseFloat(bv);
    var numeric = key === "income" || key === "fee" || key === "duration";
    if (numeric) {
      var aMissing = av === "";
      var bMissing = bv === "";
      if (aMissing && bMissing) return a.getAttribute("data-country").localeCompare(b.getAttribute("data-country"));
      if (aMissing) return 1;
      if (bMissing) return -1;
      if (an !== bn) return (an - bn) * dir;
    } else if (av !== bv) {
      return av.localeCompare(bv) * dir;
    }
    return a.getAttribute("data-country").localeCompare(b.getAttribute("data-country"));
  }

  function apply() {
    var visible = 0;
    rows.sort(compare);
    rows.forEach(function (row) {
      tbody.appendChild(row);
      var show = matches(row);
      row.classList.toggle("hidden", !show);
      if (show) visible += 1;
    });
    cards.sort(compare);
    var cardRoot = document.querySelector("[data-compare-cards]");
    cards.forEach(function (card) {
      if (cardRoot) cardRoot.appendChild(card);
      card.classList.toggle("hidden", !matches(card));
    });
    if (count) count.textContent = String(visible);
    table.querySelectorAll("th[data-sort]").forEach(function (th) {
      var key = th.getAttribute("data-sort");
      th.setAttribute("aria-sort", key === sortState.key ? (sortState.dir === "asc" ? "ascending" : "descending") : "none");
    });
  }

  table.querySelectorAll("th[data-sort] button").forEach(function (button) {
    button.addEventListener("click", function () {
      var key = button.parentElement.getAttribute("data-sort");
      if (sortState.key === key) {
        sortState.dir = sortState.dir === "asc" ? "desc" : "asc";
      } else {
        sortState.key = key;
        sortState.dir = "asc";
      }
      apply();
    });
  });

  [search, region, renewable, confidence].forEach(function (el) {
    if (!el) return;
    el.addEventListener("input", apply);
    el.addEventListener("change", apply);
  });

  if (reset) {
    reset.addEventListener("click", function () {
      if (search) search.value = "";
      if (region) region.value = "";
      if (renewable) renewable.value = "";
      if (confidence) confidence.value = "";
      sortState = { key: "country", dir: "asc" };
      apply();
    });
  }

  apply();
})();
