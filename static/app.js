(function () {
  "use strict";

  // ---------- helpers ----------
  // Text -> number. Returns null for an empty box and NaN if it is not a number.
  function parseNumber(text) {
    var cleaned = String(text).replace(/,/g, "").trim();
    if (cleaned === "") return null;
    var value = Number(cleaned);
    return Number.isNaN(value) ? NaN : value;
  }

  function isNum(value) {
    return value !== null && !Number.isNaN(value);
  }

  // 2177 -> "2177", 107.5 -> "107.5" (also hides float noise like 0.1 + 0.2)
  function format(value) {
    return String(Math.round(value * 100) / 100);
  }

  // ---------- upload: file picking, drag and drop, timer ----------
  var uploadForm = document.getElementById("upload-form");
  if (uploadForm) {
    var fileInput = document.getElementById("photo");
    var dropzone = document.getElementById("dropzone");
    var dzTitle = document.getElementById("dz-title");
    var uploadBtn = document.getElementById("upload-btn");
    var working = document.getElementById("working");
    var elapsed = document.getElementById("elapsed");
    var timer = null;

    function showChosenFile() {
      var file = fileInput.files[0];
      if (!file) {
        uploadBtn.disabled = true;
        return;
      }
      dzTitle.textContent = file.name + " (" + Math.round(file.size / 1024) + " KB)";
      uploadBtn.disabled = false;
    }

    fileInput.addEventListener("change", showChosenFile);

    ["dragenter", "dragover"].forEach(function (eventName) {
      dropzone.addEventListener(eventName, function (event) {
        event.preventDefault();
        dropzone.classList.add("dragging");
      });
    });

    ["dragleave", "drop"].forEach(function (eventName) {
      dropzone.addEventListener(eventName, function () {
        dropzone.classList.remove("dragging");
      });
    });

    dropzone.addEventListener("drop", function (event) {
      event.preventDefault();
      if (event.dataTransfer.files.length) {
        fileInput.files = event.dataTransfer.files;
        showChosenFile();
      }
    });

    uploadForm.addEventListener("submit", function () {
      var start = Date.now();
      // Wait a tick so the browser sends the form before we hide it
      setTimeout(function () {
        uploadForm.hidden = true;
        working.hidden = false;
        timer = setInterval(function () {
          var seconds = Math.floor((Date.now() - start) / 1000);
          elapsed.textContent = Math.floor(seconds / 60) + ":" + String(seconds % 60).padStart(2, "0");
        }, 1000);
      }, 0);
    });

    // Coming back with the browser's Back button: reset the upload card
    window.addEventListener("pageshow", function (event) {
      if (event.persisted) {
        clearInterval(timer);
        uploadForm.hidden = false;
        working.hidden = true;
      }
    });
  }

  // ---------- review: live totals, add and remove lines ----------
  var rows = document.getElementById("rows");
  if (rows) {
    var reviewForm = document.getElementById("review-form");
    var totalInput = document.getElementById("total");
    var sumEl = document.getElementById("sum");
    var diffEl = document.getElementById("diff");
    var diffStat = document.getElementById("diff-stat");
    var template = document.getElementById("row-template");

    function recalc() {
      var sum = 0;
      var anyAmount = false;

      rows.querySelectorAll("tr").forEach(function (tr) {
        var qtyBox = tr.querySelector('[name="quantity"]');
        var rateBox = tr.querySelector('[name="rate"]');
        var amountBox = tr.querySelector('[name="amount"]');
        var qty = parseNumber(qtyBox.value);
        var rate = parseNumber(rateBox.value);
        var amount = parseNumber(amountBox.value);

        // Outline boxes that contain something that is not a number
        qtyBox.classList.toggle("invalid", Number.isNaN(qty));
        rateBox.classList.toggle("invalid", Number.isNaN(rate));
        amountBox.classList.toggle("invalid", Number.isNaN(amount));

        if (isNum(amount)) {
          sum += amount;
          anyAmount = true;
        }

        // When quantity, rate and amount are all filled in, qty x rate should equal the amount
        var mismatch = isNum(qty) && isNum(rate) && isNum(amount) && Math.abs(qty * rate - amount) > 0.01;
        tr.classList.toggle("mismatch", mismatch);
      });

      var total = parseNumber(totalInput.value);
      totalInput.classList.toggle("invalid", Number.isNaN(total));
      sumEl.textContent = anyAmount ? format(sum) : "–";

      diffStat.classList.remove("ok", "bad");
      if (isNum(total) && anyAmount) {
        var diff = Math.round((total - sum) * 100) / 100;
        diffEl.textContent = format(diff);
        diffStat.classList.add(diff === 0 ? "ok" : "bad");
      } else {
        diffEl.textContent = "–";
      }
    }

    // Any typing in the form updates the totals straight away
    reviewForm.addEventListener("input", recalc);

    // Remove a line (one handler for all rows, including rows added later)
    rows.addEventListener("click", function (event) {
      var button = event.target.closest("[data-remove]");
      if (!button) return;
      button.closest("tr").remove();
      recalc();
    });

    // Add a blank line
    document.getElementById("add-row").addEventListener("click", function () {
      rows.appendChild(template.content.cloneNode(true));
      rows.lastElementChild.querySelector("input").focus();
      recalc();
    });

    recalc();
  }

  // ---------- photo lightbox ----------
  var photoBtn = document.getElementById("photo-btn");
  var lightbox = document.getElementById("lightbox");
  if (photoBtn && lightbox) {
    var lightboxImg = document.getElementById("lb-img");

    photoBtn.addEventListener("click", function () {
      lightboxImg.classList.remove("zoomed");
      lightbox.showModal();
    });

    lightboxImg.addEventListener("click", function () {
      lightboxImg.classList.toggle("zoomed");
    });

    document.getElementById("lb-close").addEventListener("click", function () {
      lightbox.close();
    });

    // Clicking the dark area around the photo closes it (Esc works by default)
    lightbox.addEventListener("click", function (event) {
      if (event.target === lightbox) lightbox.close();
    });
  }
})();