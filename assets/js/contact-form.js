/* Netlify Forms remains the only form processor. Native POST works without JS. */
(function () {
    'use strict';
    var form = document.getElementById('contactForm');
    if (!form || !window.fetch || !window.FormData || !window.URLSearchParams) return;
    var button = form.querySelector('button[type="submit"]');
    var status = document.getElementById('contactFormStatus');
    var sending = false;
    var originalLabel = button.textContent;

    function announce(message, state) {
        status.textContent = message;
        status.dataset.state = state;
        status.hidden = false;
    }
    form.addEventListener('submit', function (event) {
        event.preventDefault();
        if (sending) return;
        if (!form.reportValidity()) return;
        sending = true;
        button.disabled = true;
        button.textContent = 'Sending...';
        form.setAttribute('aria-busy', 'true');
        announce('Sending your enquiry...', 'sending');
        var body = new URLSearchParams(new FormData(form));
        body.set('form-name', form.getAttribute('name'));
        var controller = window.AbortController ? new AbortController() : null;
        var timeout = controller ? setTimeout(function () { controller.abort(); }, 30000) : null;
        var confirmed = false;
        fetch('/', {
            method: 'POST',
            headers: { 'Content-Type': 'application/x-www-form-urlencoded;charset=UTF-8' },
            credentials: 'same-origin',
            body: body.toString(),
            signal: controller ? controller.signal : undefined
        }).then(function (response) {
            if (!response.ok) throw new Error('Submission was not accepted');
            confirmed = true;
            announce('Your enquiry has been accepted. Opening the confirmation page...', 'success');
            window.location.assign(form.getAttribute('action'));
        }).catch(function () {
            announce('We could not confirm your enquiry was sent. Your entries have been kept. Please try again, or contact us using the email or phone details beside this form.', 'error');
            status.focus({ preventScroll: true });
        }).finally(function () {
            clearTimeout(timeout);
            form.setAttribute('aria-busy', 'false');
            if (!confirmed) {
                sending = false;
                button.disabled = false;
                button.textContent = originalLabel;
            }
        });
    });
}());
