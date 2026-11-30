/* Copia comandos de instalación sin depender de librerías externas. */
(function () {
  "use strict";

  function fallbackCopy(text) {
    var area = document.createElement("textarea");
    area.value = text;
    area.setAttribute("readonly", "");
    area.style.position = "fixed";
    area.style.opacity = "0";
    document.body.appendChild(area);
    area.select();
    var copied = false;

    try {
      copied = document.execCommand("copy");
    } catch (error) {
      copied = false;
    }

    document.body.removeChild(area);
    return copied;
  }

  async function copyText(text) {
    if (navigator.clipboard && window.isSecureContext) {
      try {
        await navigator.clipboard.writeText(text);
        return true;
      } catch (error) {
        return fallbackCopy(text);
      }
    }

    return fallbackCopy(text);
  }

  document.addEventListener("click", async function (event) {
    var button = event.target.closest("[data-copy]");
    if (!button) {
      return;
    }

    var original = button.textContent;
    var copied = await copyText(button.getAttribute("data-copy") || "");

    button.textContent = copied ? "Copiado" : "No disponible";
    button.classList.toggle("is-copied", copied);

    window.setTimeout(function () {
      button.textContent = original;
      button.classList.remove("is-copied");
    }, 1800);
  });
})();
