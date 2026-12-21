(function () {
  "use strict";

  var reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function money(locale, value) {
    return new Intl.NumberFormat(locale === "es" ? "es-US" : "en-US", {
      style: "currency",
      currency: "USD",
      maximumFractionDigits: 0,
    }).format(value);
  }

  var calc = document.querySelector("[data-calc]");
  if (calc) {
    var locale = calc.getAttribute("data-locale") || document.documentElement.lang || "en";
    var calls = calc.querySelector("#calc-calls");
    var job = calc.querySelector("#calc-value");
    var rate = calc.querySelector("#calc-rate");
    var callsOut = calc.querySelector("[data-out-calls]");
    var jobOut = calc.querySelector("[data-out-value]");
    var rateOut = calc.querySelector("[data-out-rate]");
    var result = calc.querySelector("[data-calc-result]");
    var weeksPerMonth = 52 / 12;

    var render = function () {
      var weekly = Number(calls.value);
      var value = Number(job.value);
      var booked = Number(rate.value);
      callsOut.textContent = String(weekly);
      jobOut.textContent = money(locale, value);
      rateOut.textContent = booked + "%";
      result.textContent = money(locale, Math.round(weekly * weeksPerMonth * value * (booked / 100)));
    };

    [calls, job, rate].forEach(function (input) {
      input.addEventListener("input", render);
    });
    render();
  }

  var call = document.querySelector("[data-call]");
  if (call) {
    var lines = Array.prototype.slice.call(call.querySelectorAll(".rx-call-line"));
    var replay = call.querySelector(".rx-replay");
    var shown = 0;
    var timer = 0;
    var started = false;

    var setVisible = function (count) {
      lines.forEach(function (line, i) {
        line.classList.toggle("is-pending", i >= count);
      });
      call.classList.toggle("is-complete", count >= lines.length);
      if (replay) replay.hidden = count < lines.length;
    };

    var play = function () {
      window.clearTimeout(timer);
      shown = 0;
      call.classList.add("is-animated");
      setVisible(0);
      var step = function () {
        shown += 1;
        setVisible(shown);
        if (shown < lines.length) {
          timer = window.setTimeout(step, reduced ? 0 : 1500);
        }
      };
      timer = window.setTimeout(step, reduced ? 0 : 400);
    };

    if (replay) {
      replay.addEventListener("click", function () {
        play();
      });
    }

    if ("IntersectionObserver" in window) {
      var io = new IntersectionObserver(
        function (entries) {
          if (entries[0] && entries[0].isIntersecting && !started) {
            started = true;
            io.disconnect();
            play();
          }
        },
        { threshold: 0.35 }
      );
      io.observe(call);
    } else {
      play();
    }
  }
})();
