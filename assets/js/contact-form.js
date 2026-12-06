/* Enhance the native Formspree POST with inline feedback. */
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
        var body = new URLSearchParams(new FormData(form)).toString();
        var controller = window.AbortController ? new AbortController() : null;
        var timeout = controller ? setTimeout(function () { controller.abort(); }, 30000) : null;
        fetch(form.action, {
            method: form.method,
            headers: { Accept: 'application/json' },
            redirect: 'error',
            body: new URLSearchParams(body),
            signal: controller ? controller.signal : undefined
        }).then(function (response) {
            if (!response.ok) throw new Error('Submission was not accepted');
            return response.json();
        }).then(function (result) {
            if (!result || result.ok !== true) throw new Error('Submission was not confirmed');
            if (new URLSearchParams(new FormData(form)).toString() === body) {
                form.reset();
                document.getElementById('productField').hidden = true;
            }
            announce('Thank you for contacting Chemo Graphic International. Your enquiry has been received. Our team will get back to you shortly.', 'success');
        }).catch(function () {
            announce('We could not confirm your enquiry was sent. Your entries have been kept. Please try again, or contact us using the email or phone details beside this form.', 'error');
            status.focus({ preventScroll: true });
        }).finally(function () {
            clearTimeout(timeout);
            form.setAttribute('aria-busy', 'false');
            sending = false;
            button.disabled = false;
            button.textContent = originalLabel;
        });
    });
}());
