(function () {
  "use strict";

  // Readable names for the ?s= parameter shown on the contact page.
  var SERVICE_NAMES = {
    es: {
      general: "Diagnóstico general",
      software: "Software a medida",
      "ai-automation": "Automatización con IA",
      "respuesta-a-leads": "Respuesta a leads con IA",
      "recepcionista-ia": "Recepcionista con IA",
      "ai-receptionist": "Recepcionista con IA",
      "procesamiento-de-documentos": "Procesamiento de documentos",
      "automatizacion-de-marketing": "Automatización de marketing",
      "crm-steps": "Acceso anticipado a CRM Steps",
      digital: "Sagara Digital",
      publicidad: "Auditoría de publicidad",
      "generacion-de-leads": "Generación de leads",
      "estrategia-digital": "Estrategia digital",
      "auditoria-software": "Diagnóstico ejecutivo",
      "diagnostico-ejecutivo": "Diagnóstico ejecutivo",
    },
    en: {
      general: "General diagnostic",
      software: "Custom software",
      "ai-automation": "AI automation",
      "lead-response": "AI lead response",
      "ai-receptionist": "AI receptionist",
      "document-processing": "Document processing",
      "marketing-automation": "Marketing automation",
      "crm-steps": "CRM Steps early access",
      digital: "Sagara Digital",
      "ads-audit": "Paid ads written review",
      "lead-generation": "Lead generation",
      "digital-strategy": "Digital strategy",
      "software-audit": "Executive Diagnostic",
      "executive-diagnostic": "Executive Diagnostic",
    },
  };

  // Footer year
  var y = document.getElementById("year");
  if (y) y.textContent = new Date().getFullYear();

  // Mobile navigation
  var toggle = document.getElementById("navToggle");
  var links = document.getElementById("navLinks");
  if (toggle && links) {
    var close = function () {
      links.classList.remove("open");
      toggle.setAttribute("aria-expanded", "false");
    };
    toggle.addEventListener("click", function () {
      var open = links.classList.toggle("open");
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && links.classList.contains("open")) {
        close();
        toggle.focus();
      }
    });
    links.querySelectorAll("a").forEach(function (a) {
      a.addEventListener("click", close);
    });
  }

  // In-page anchors: move focus to the target for keyboard/screen-reader users
  var reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  document.querySelectorAll('a[href^="#"]').forEach(function (a) {
    a.addEventListener("click", function (e) {
      var id = a.getAttribute("href");
      if (id.length < 2) return;
      var target = document.querySelector(id);
      if (!target) return;
      e.preventDefault();
      target.scrollIntoView({ behavior: reduced ? "auto" : "smooth", block: "start" });
      if (!target.hasAttribute("tabindex")) target.setAttribute("tabindex", "-1");
      target.focus({ preventScroll: true });
      history.replaceState(null, "", id);
    });
  });

  // Forms posted to Formspree. Each submission carries a consent record:
  // timestamp, page URL, and the exact disclosure / checkbox text the person saw.
  document.querySelectorAll("form[data-ajax]").forEach(function (form) {
    var status = form.querySelector(".form-status");
    var button = form.querySelector('button[type="submit"]');
    var show = function (cls, msg) {
      if (!status) return;
      status.className = "form-status " + cls;
      status.textContent = msg;
      status.hidden = false;
      status.focus();
    };
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      if (!form.reportValidity()) return;
      var data = new FormData(form);
      data.set("submitted_at", new Date().toISOString());
      data.set("page_url", window.location.href);
      var disclosure = form.querySelector("[data-consent-text]");
      if (disclosure) data.set("contact_disclosure_shown", disclosure.textContent.replace(/\s+/g, " ").trim());
      form.querySelectorAll("input[type=checkbox][data-consent]").forEach(function (box) {
        var text = box.closest("label").textContent.replace(/\s+/g, " ").trim();
        data.set(box.name, box.checked ? "YES — " + text : "NO (not checked)");
      });
      if (button) button.disabled = true;
      fetch(form.action, { method: "POST", body: data, headers: { Accept: "application/json" } })
        .then(function (r) {
          if (!r.ok) throw new Error(r.status);
          form.reset();
          show("ok", form.getAttribute("data-ok"));
        })
        .catch(function () {
          show("err", form.getAttribute("data-err"));
        })
        .then(function () {
          if (button) button.disabled = false;
        });
    });
  });

  // Contact page: pass the originating service to Calendly (utm_content)
  // so every booking shows which page it came from.
  var widget = document.querySelector(".calendly-inline-widget[data-base-url]");
  if (widget) {
    var params = new URLSearchParams(window.location.search);
    var path = window.location.pathname;
    var fallback = "general";
    if (path.indexOf("/software/executive-diagnostic") === 0) fallback = "executive-diagnostic";
    if (path.indexOf("/es/software/diagnostico-ejecutivo") === 0) fallback = "diagnostico-ejecutivo";
    var service = (params.get("s") || fallback).replace(/[^a-z0-9-]/gi, "").slice(0, 60);
    var url =
      widget.getAttribute("data-base-url") +
      "?utm_source=sagaramediagroup.com&utm_medium=website&utm_content=" +
      encodeURIComponent(service) +
      "&hide_gdpr_banner=1";
    widget.setAttribute("data-url", url);
    var label = document.getElementById("serviceLabel");
    var names = SERVICE_NAMES[document.documentElement.lang] || {};
    if (label && names[service]) {
      label.textContent = names[service];
      label.parentElement.hidden = false;
    }
    var s = document.createElement("script");
    s.src = "https://assets.calendly.com/assets/external/widget.js";
    s.async = true;
    document.body.appendChild(s);
  }
})();
