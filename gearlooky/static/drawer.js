/*
 * RML Gear Looky — drawer collapse state.
 * Toggles data-state on #drawer ("open" | "collapsed") and remembers it in
 * localStorage("gearlooky.drawer"). The category flyout is pure CSS.
 */
(function () {
  "use strict";

  var KEY = "gearlooky.drawer";
  var drawer = document.getElementById("drawer");
  if (!drawer) return;
  var toggle = drawer.querySelector(".drawer__toggle");

  function load() {
    try {
      return window.localStorage.getItem(KEY) === "collapsed" ? "collapsed" : "open";
    } catch (e) {
      return "open"; // file:// storage can throw in some browsers
    }
  }

  function save(state) {
    try {
      window.localStorage.setItem(KEY, state);
    } catch (e) {
      /* not persisted; the toggle still works for this page */
    }
  }

  function apply(state) {
    drawer.setAttribute("data-state", state);
    if (!toggle) return;
    var open = state === "open";
    toggle.setAttribute("aria-expanded", open ? "true" : "false");
    toggle.setAttribute("aria-label", open ? "Collapse navigation" : "Expand navigation");
  }

  apply(load());

  if (toggle) {
    toggle.addEventListener("click", function () {
      var next = drawer.getAttribute("data-state") === "collapsed" ? "open" : "collapsed";
      apply(next);
      save(next);
    });
  }
})();
