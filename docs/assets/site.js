// Mobile menu toggle. Without JavaScript the menu simply stays open.
document.documentElement.classList.add('js');
document.addEventListener('DOMContentLoaded', function () {
  var btn = document.querySelector('.menu-btn');
  var nav = document.getElementById('site-nav');
  if (btn && nav) {
    btn.addEventListener('click', function () {
      var open = nav.classList.toggle('open');
      btn.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
  }
  // Close the Sell Your Cards menu when clicking elsewhere.
  document.addEventListener('click', function (e) {
    document.querySelectorAll('.nav details[open]').forEach(function (d) {
      if (!d.contains(e.target)) d.removeAttribute('open');
    });
  });
  // Forms: send in the background and show a message on the page.
  // Without JavaScript the form still posts normally.
  document.querySelectorAll('form[data-ajax]').forEach(function (form) {
    var status = form.nextElementSibling;
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      var button = form.querySelector('button[type="submit"]');
      if (button) button.disabled = true;
      if (status) status.textContent = 'Sending...';
      fetch(form.action, { method: 'POST', body: new FormData(form), headers: { Accept: 'application/json' } })
        .then(function (r) { return r.json(); })
        .then(function (data) {
          if (data && data.success) {
            form.reset();
            if (status) status.textContent = form.getAttribute('data-ok');
          } else {
            throw new Error('not sent');
          }
        })
        .catch(function () {
          if (status) status.textContent = 'Sorry, that did not go through. Please email support@m2mcollectibles.com instead.';
        })
        .finally(function () { if (button) button.disabled = false; });
    });
  });
});
