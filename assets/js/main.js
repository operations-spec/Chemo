/* Chemo Graphic International — interactions */
(function () {
    'use strict';

    var root = document.documentElement;
    var themeToggle = document.getElementById('themeToggle');
    function applyTheme(theme) {
        var nextTheme = theme === 'dark' ? 'dark' : 'light';
        root.setAttribute('data-theme', nextTheme);
        if (themeToggle) {
            var isDark = nextTheme === 'dark';
            themeToggle.setAttribute('aria-checked', String(isDark));
            themeToggle.setAttribute('aria-label', isDark ? 'Switch to light theme' : 'Switch to dark theme');
        }
    }

    applyTheme(root.getAttribute('data-theme'));

    /* Product showcase: native touch scrolling with a continuous duplicated loop. */
    var productRange = document.getElementById('productRange');
    if (productRange) {
        var sequence = productRange.querySelector('.range-sequence');
        var duplicate = sequence.cloneNode(true);
        duplicate.setAttribute('aria-hidden', 'true');
        duplicate.setAttribute('inert', '');
        sequence.parentNode.appendChild(duplicate);
        /* Keep the neutral image area until optional product photos are supplied. */
        productRange.querySelectorAll('.range-card-placeholder img').forEach(function (image) {
            function hideMissingPhoto() { image.style.visibility = 'hidden'; }
            image.addEventListener('error', hideMissingPhoto);
            if (image.complete && !image.naturalWidth) hideMissingPhoto();
        });
        var reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
        var hovering = false;
        var touching = false;
        var previousTime = 0;
        var position = 0;
        productRange.addEventListener('pointerenter', function (event) {
            if (event.pointerType === 'mouse') hovering = true;
        });
        productRange.addEventListener('pointerleave', function () { hovering = false; });
        productRange.addEventListener('pointerdown', function (event) {
            if (event.pointerType === 'touch') touching = true;
        });
        function releaseRange() {
            if (!touching) return;
            touching = false;
        }
        window.addEventListener('pointerup', releaseRange);
        window.addEventListener('pointercancel', releaseRange);
        function advanceRange(time) {
            var elapsed = previousTime ? Math.min(time - previousTime, 64) : 0;
            previousTime = time;
            if (!reducedMotion.matches && !hovering && !touching && !document.hidden) {
                var loopWidth = sequence.getBoundingClientRect().width;
                if (loopWidth) {
                    position = (position + elapsed * 0.028) % loopWidth;
                    productRange.scrollLeft = position;
                }
            } else {
                position = productRange.scrollLeft;
            }
            window.requestAnimationFrame(advanceRange);
        }
        window.requestAnimationFrame(advanceRange);
    }

    /* Back/forward cache can restore a page with an older theme selection. */
    window.addEventListener('pageshow', function (event) {
        if (!event.persisted) return;
        try {
            applyTheme(window.localStorage.getItem('cgi-theme'));
        } catch (error) {
            /* Keep the current theme if storage is unavailable. */
        }
    });

    /* Sticky header state */
    var header = document.getElementById('siteHeader');
    var backToTop = document.getElementById('backToTop');
    var headerPinned = header && header.getAttribute('data-header-mode') === 'solid';
    function onScroll() {
        var y = window.pageYOffset;
        if (header) header.classList.toggle('scrolled', headerPinned || y > 30);
        if (backToTop) backToTop.classList.toggle('show', y > 500);
    }
    window.addEventListener('scroll', onScroll, { passive: true });
    onScroll();

    /* Mobile nav */
    var toggle = document.getElementById('navToggle');
    var nav = document.getElementById('mainNav');
    if (toggle && nav) {
        toggle.addEventListener('click', function () {
            nav.classList.toggle('open');
            toggle.classList.toggle('open');
        });
        nav.querySelectorAll('a').forEach(function (link) {
            link.addEventListener('click', function () {
                nav.classList.remove('open');
                toggle.classList.remove('open');
            });
        });
    }

    if (themeToggle) {
        themeToggle.addEventListener('click', function () {
            var currentTheme = root.getAttribute('data-theme') === 'dark' ? 'dark' : 'light';
            var nextTheme = currentTheme === 'dark' ? 'light' : 'dark';
            applyTheme(nextTheme);
            try {
                window.localStorage.setItem('cgi-theme', nextTheme);
            } catch (error) {
                /* A blocked storage API must not break the toggle. */
            }
        });
    }

    /* Reveal on scroll */
    var reveals = document.querySelectorAll('.reveal');
    if ('IntersectionObserver' in window) {
        var io = new IntersectionObserver(function (entries) {
            entries.forEach(function (entry) {
                if (entry.isIntersecting) {
                    entry.target.classList.add('visible');
                    io.unobserve(entry.target);
                }
            });
        }, { threshold: 0.12 });
        reveals.forEach(function (el) { io.observe(el); });
    } else {
        reveals.forEach(function (el) { el.classList.add('visible'); });
    }

    /* Animated stats counters */
    var counters = document.querySelectorAll('.stat-value');
    var counted = false;
    function runCounters() {
        if (counted) return;
        var statsSection = document.querySelector('.section-stats');
        if (!statsSection) return;
        var rect = statsSection.getBoundingClientRect();
        if (rect.top < window.innerHeight - 80 && rect.bottom > 0) {
            counted = true;
            counters.forEach(function (el) {
                var target = parseInt(el.getAttribute('data-target'), 10) || 0;
                var start = 0;
                var duration = 1800;
                var startTime = null;
                function step(ts) {
                    if (!startTime) startTime = ts;
                    var progress = Math.min((ts - startTime) / duration, 1);
                    var eased = 1 - Math.pow(1 - progress, 3);
                    el.textContent = Math.floor(start + (target - start) * eased).toLocaleString();
                    if (progress < 1) requestAnimationFrame(step);
                    else el.textContent = target.toLocaleString();
                }
                requestAnimationFrame(step);
            });
        }
    }
    window.addEventListener('scroll', runCounters, { passive: true });
    runCounters();

    /* Current year */
    var yearEl = document.getElementById('year');
    if (yearEl) yearEl.textContent = new Date().getFullYear();

    /* Two identical groups travel exactly one group width per loop. */
    var customerTrack = document.getElementById('customerTrack');
    if (customerTrack && window.fetch) {
        fetch('/company-testimonials/testimonials.json')
            .then(function (res) {
                if (!res.ok) throw new Error('Customer logos not found');
                return res.json();
            })
            .then(function (items) {
                var group = document.createElement('ul');
                group.className = 'customer-group';
                items.filter(function (item) { return item && item.company && item.logo; })
                    .forEach(function (item) {
                        var customer = document.createElement('li');
                        customer.className = 'customer-card';
                        customer.style.setProperty('--customer-logo-url', 'url("' + item.logo + '")');
                        var logoContainer = document.createElement('div');
                        logoContainer.className = 'customer-logo';
                        var logo = document.createElement('img');
                        logo.src = item.logo;
                        logo.alt = '';
                        logoContainer.appendChild(logo);
                        var copy = document.createElement('div');
                        copy.className = 'customer-copy';
                        var name = document.createElement('strong');
                        name.className = 'customer-company';
                        name.textContent = item.company;
                        copy.appendChild(name);
                        customer.appendChild(logoContainer);
                        customer.appendChild(copy);
                        group.appendChild(customer);
                    });
                if (!group.children.length) throw new Error('No customer logos configured');
                var duplicate = group.cloneNode(true);
                duplicate.setAttribute('aria-hidden', 'true');
                duplicate.setAttribute('inert', '');
                customerTrack.replaceChildren(group, duplicate);
            })
            .catch(function () {
                customerTrack.textContent = 'Customer logos are temporarily unavailable.';
            });
    }

    /* Active nav link on scroll (home page) */
    var sections = document.querySelectorAll('section[id]');
    var navLinks = document.querySelectorAll('.nav-link');
    if (sections.length && navLinks.length) {
        function updateActiveNav() {
            var headerOffset = header ? header.offsetHeight + 24 : 120;
            var pos = window.pageYOffset + headerOffset;
            var currentId = '';
            var docBottom = window.pageYOffset + window.innerHeight >= document.documentElement.scrollHeight - 8;

            sections.forEach(function (sec) {
                var top = sec.offsetTop - headerOffset;
                var bottom = top + sec.offsetHeight;
                if (pos >= top && pos < bottom) currentId = sec.getAttribute('id');
            });

            if (!currentId && docBottom) {
                currentId = sections[sections.length - 1].getAttribute('id');
            }

            navLinks.forEach(function (link) {
                var href = link.getAttribute('href') || '';
                link.classList.toggle('active', href === '#' + currentId);
            });
        }
        window.addEventListener('scroll', updateActiveNav, { passive: true });
        window.addEventListener('resize', updateActiveNav);
        updateActiveNav();
    }
})();
