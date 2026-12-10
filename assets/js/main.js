/* Chemo Graphic International â€” interactions */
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

    /* One scrollLeft owner per marquee; native gestures keep control through inertia. */
    function startMarquee(viewport, sequence, pixelsPerSecond) {
        var track = sequence.parentNode;
        var before = sequence.cloneNode(true);
        var after = sequence.cloneNode(true);
        [before, after].forEach(function (copy) {
            copy.setAttribute('aria-hidden', 'true');
            copy.setAttribute('inert', '');
        });
        track.insertBefore(before, sequence);
        track.appendChild(after);

        var motion = window.matchMedia('(prefers-reduced-motion: reduce)');
        var hovering = false;
        var touching = false;
        var quietUntil = 0;
        var previousTime = 0;
        var runningSince = null;
        var loopWidth = 0;
        var speed = 0;
        var position = 0;
        var expectedScroll = 0;

        function measure() {
            loopWidth = sequence.getBoundingClientRect().width;
            var seconds = parseFloat(getComputedStyle(viewport).getPropertyValue('--marquee-duration')) || 70;
            speed = pixelsPerSecond || loopWidth / seconds;
        }
        function writePosition(next) {
            position = next;
            viewport.scrollLeft = next;
            expectedScroll = viewport.scrollLeft;
        }
        function resetMotion() {
            measure();
            writePosition(motion.matches ? 0 : loopWidth);
            runningSince = null;
        }
        function observeNativeScroll() {
            var actual = viewport.scrollLeft;
            if (Math.abs(actual - expectedScroll) > 0.1) {
                position = actual;
                expectedScroll = actual;
                quietUntil = performance.now() + 220;
            }
        }
        viewport.addEventListener('scroll', observeNativeScroll, { passive: true });
        viewport.addEventListener('touchstart', function () {
            touching = true;
            runningSince = null;
        }, { passive: true });
        function releaseTouch() {
            touching = false;
            quietUntil = performance.now() + 220;
        }
        viewport.addEventListener('touchend', releaseTouch, { passive: true });
        viewport.addEventListener('touchcancel', releaseTouch, { passive: true });
        viewport.addEventListener('wheel', function () {
            quietUntil = performance.now() + 220;
        }, { passive: true });
        viewport.addEventListener('pointerenter', function (event) {
            if (event.pointerType === 'mouse') hovering = true;
        });
        viewport.addEventListener('pointerleave', function (event) {
            if (event.pointerType === 'mouse') hovering = false;
        });
        window.addEventListener('resize', measure);
        if ('ResizeObserver' in window) new ResizeObserver(measure).observe(sequence);
        motion.addEventListener('change', resetMotion);
        resetMotion();

        function advance(time) {
            var elapsed = previousTime ? Math.min(time - previousTime, 64) : 0;
            previousTime = time;
            observeNativeScroll();
            if (motion.matches || hovering || touching || document.hidden || time < quietUntil || !loopWidth) {
                position = viewport.scrollLeft;
                expectedScroll = position;
                runningSince = null;
            } else {
                if (runningSince === null) runningSince = time;
                var acceleration = Math.min((time - runningSince) / 300, 1);
                var next = position + elapsed * speed * acceleration / 1000;
                /* Rebase only after native scrolling has stopped, to an identical copy. */
                next = loopWidth + ((next - loopWidth) % loopWidth + loopWidth) % loopWidth;
                writePosition(next);
            }
            window.requestAnimationFrame(advance);
        }
        window.requestAnimationFrame(advance);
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
    var mobileNavigation = window.matchMedia(document.body.hasAttribute('data-page') ? '(max-width: 1100px)' : '(max-width: 980px)');
    function syncNavigationAccess() {
        if (nav) nav.inert = mobileNavigation.matches && !nav.classList.contains('open');
    }
    mobileNavigation.addEventListener('change', syncNavigationAccess);
    syncNavigationAccess();
    if (toggle && nav) {
        toggle.addEventListener('click', function () {
            var opened = nav.classList.toggle('open');
            toggle.classList.toggle('open', opened);
            toggle.setAttribute('aria-expanded', String(opened));
            toggle.setAttribute('aria-label', opened ? 'Close navigation' : 'Open navigation');
            syncNavigationAccess();
            if (opened) nav.querySelector('a').focus();
        });
        nav.querySelectorAll('a').forEach(function (link) {
            link.addEventListener('click', function () {
                nav.classList.remove('open');
                toggle.classList.remove('open');
                toggle.setAttribute('aria-expanded', 'false');
                toggle.setAttribute('aria-label', 'Open navigation');
                syncNavigationAccess();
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

    document.addEventListener('keydown', function (event) {
        if (event.key !== 'Escape') return;
        if (nav && nav.classList.contains('open')) {
            nav.classList.remove('open');
            toggle.classList.remove('open');
            toggle.setAttribute('aria-expanded', 'false');
            toggle.setAttribute('aria-label', 'Open navigation');
            syncNavigationAccess();
            toggle.focus();
        }
    });

    var productInterest = document.getElementById('productInterest');
    var enquiryForm = document.getElementById('contactForm');
    var enquiryMessage = enquiryForm && enquiryForm.querySelector('textarea[name="message"]');
    function prefillProductEnquiry(product, isRange) {
        if (!product) return;
        if (productInterest) {
            productInterest.value = product;
            document.getElementById('productField').hidden = false;
        }
        if (enquiryMessage) {
            enquiryMessage.value = 'Hello Chemo Graphic International,\n\n' +
                'I would like to enquire about ' + product + '. Please share further details about ' +
                (isRange ? 'the available products.' : 'this product.') + '\n\n' +
                'Thank you.';
        }
    }
    function showEnquiry(name, queryKey, value) {
        prefillProductEnquiry(name, queryKey === 'range');
        var destination = new URL(window.location.href);
        destination.searchParams.delete('product');
        destination.searchParams.delete('productId');
        destination.searchParams.delete('range');
        destination.searchParams.set(queryKey, value);
        destination.hash = 'contactForm';
        try { window.history.replaceState(null, '', destination); } catch (error) { /* Scrolling and prefill still work. */ }
        requestAnimationFrame(function () {
            enquiryForm.scrollIntoView({ behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth', block: 'start' });
        });
    }
    var productNames = {};
    var productData = document.getElementById('productEnquiryData');
    try { productNames = JSON.parse(productData ? productData.textContent : '{}'); } catch (error) { /* Leave normal contact enquiries available. */ }
    function openProductEnquiry(productId) {
        if (!Object.prototype.hasOwnProperty.call(productNames, productId)) return false;
        var name = productNames[productId];
        if (typeof name !== 'string' || !name) return false;
        if (!enquiryForm) {
            window.location.assign('/products/?productId=' + encodeURIComponent(productId) + '#contactForm');
            return true;
        }
        showEnquiry(name, 'productId', productId);
        return true;
    }
    var rangeLinks = Array.from(document.querySelectorAll('[data-enquiry-range]'));
    var ranges = new Set(rangeLinks.map(function (link) { return link.dataset.enquiryRange; }));
    function openRangeEnquiry(range) {
        if (!enquiryForm || !ranges.has(range)) return false;
        showEnquiry(range, 'range', range);
        return true;
    }
    var enquiryParams = new URLSearchParams(window.location.search);
    var selectedProduct = enquiryParams.get('productId');
    var selectedRange = enquiryParams.get('range');
    if (selectedProduct) openProductEnquiry(selectedProduct);
    else if (selectedRange) openRangeEnquiry(selectedRange);
    else {
        var legacyProduct = enquiryParams.get('product');
        var legacyId = Object.keys(productNames).find(function (id) { return productNames[id] === legacyProduct; });
        if (legacyId) openProductEnquiry(legacyId);
        else prefillProductEnquiry(legacyProduct);
    }
    /* Native catalogue hashes retain browser history and work without JavaScript. */
    var catalogueHighlightTimer;
    function highlightCatalogueDestination() {
        document.querySelectorAll('.catalogue-selected').forEach(function (entry) {
            entry.classList.remove('catalogue-selected');
        });
        clearTimeout(catalogueHighlightTimer);
        var id;
        try { id = decodeURIComponent(window.location.hash.slice(1)); } catch (error) { return; }
        var entry = document.getElementById(id);
        if (entry && entry.matches('.brand-catalogue-anchor')) {
            var brand = entry.closest('.brand-box');
            if (!brand.classList.contains('is-open')) brand.querySelector('[data-brand-toggle]').click();
            brand.classList.add('catalogue-selected');
            requestAnimationFrame(function () { brand.scrollIntoView({ behavior: 'smooth', block: 'start' }); });
            catalogueHighlightTimer = setTimeout(function () { brand.classList.remove('catalogue-selected'); }, 3000);
            return;
        }
        if (!entry || !entry.matches('.portfolio-category, .portfolio-category .cat-item, .cat-product-group')) return;
        var catalogue = entry.closest('.catalogue-reference');
        if (catalogue && !catalogue.open) {
            catalogue.open = true;
            requestAnimationFrame(function () { entry.scrollIntoView({ behavior: 'smooth', block: 'start' }); });
        }
        entry.classList.add('catalogue-selected');
        catalogueHighlightTimer = setTimeout(function () { entry.classList.remove('catalogue-selected'); }, 3000);
    }
    window.addEventListener('hashchange', highlightCatalogueDestination);
    window.addEventListener('pageshow', highlightCatalogueDestination);
    highlightCatalogueDestination();
    document.querySelectorAll('[data-enquiry-product]').forEach(function (link) {
        link.addEventListener('click', function () {
            prefillProductEnquiry(link.getAttribute('data-enquiry-product'));
        });
    });
    document.querySelectorAll('[data-enquiry-id]').forEach(function (link) {
        link.addEventListener('click', function (event) {
            if (event.button > 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
            if (openProductEnquiry(link.getAttribute('data-enquiry-id'))) event.preventDefault();
        });
    });
    rangeLinks.forEach(function (link) {
        link.addEventListener('click', function (event) {
            if (event.button > 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
            if (openRangeEnquiry(link.dataset.enquiryRange)) event.preventDefault();
        });
    });
    /* Route links stay active until the user reaches a shared anchor section. */
    if (nav && document.body.hasAttribute('data-page')) {
        var routeLink = nav.querySelector('.nav-link.active');
        var footerSection = document.getElementById('site-footer');
        function updateAnchorNavigation() {
            var contactVisible = footerSection && footerSection.getBoundingClientRect().top < innerHeight * 0.45;
            var current = contactVisible ? nav.querySelector('a[href="#site-footer"]') : routeLink;
            nav.querySelectorAll('.nav-link').forEach(function (link) {
                var selected = link === current;
                link.classList.toggle('active', selected);
                if (selected) link.setAttribute('aria-current', link === routeLink ? 'page' : 'location');
                else link.removeAttribute('aria-current');
            });
        }
        window.addEventListener('scroll', updateAnchorNavigation, { passive: true });
        window.addEventListener('resize', updateAnchorNavigation);
        updateAnchorNavigation();
    }
    /* Preserve bookmarks to the former homepage sections. */
    if (document.body.getAttribute('data-page') === 'home') {
        var oldRoute = { '#about': '/about', '#products': '/products', '#contact': '/#site-footer' }[window.location.hash];
        if (oldRoute) window.location.replace(oldRoute);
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

    /* Current year */
    var yearEl = document.getElementById('year');
    if (yearEl) yearEl.textContent = new Date().getFullYear();

    /* Customer cards use native scrolling with hover and touch handling. */
    var customerTrack = document.getElementById('customerTrack');
    if (customerTrack && window.fetch) {
        var customerImages = JSON.parse(customerTrack.dataset.images || '{}');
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
                        var logoContainer = document.createElement('div');
                        logoContainer.className = 'customer-logo';
                        var logo = document.createElement('img');
                        logo.alt = '';
                        logo.loading = 'lazy';
                        logo.decoding = 'async';
                        var photo = customerImages[item.logo];
                        if (photo) {
                            logo.width = photo.width;
                            logo.height = photo.height;
                            if (photo.srcset) {
                                logo.sizes = 'auto, 110px';
                                logo.srcset = photo.srcset;
                            }
                        }
                        logo.src = item.logo;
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
                customerTrack.replaceChildren(group);
                startMarquee(customerTrack.parentNode, group);
            })
            .catch(function () {
                customerTrack.textContent = 'Customer logos are temporarily unavailable.';
            });
    }

    /* Active nav link on scroll (home page) */
    var sections = document.querySelectorAll('section[id]');
    var navLinks = document.querySelectorAll('.nav-link');
    if (!document.body.hasAttribute('data-page') && sections.length && navLinks.length) {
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
    /* Catalogue photographs: click/tap toggles playback; arrows preserve that state. */
    document.querySelectorAll('.hero-slideshow').forEach(function (heroSlideshow) {
        var heroSlides = JSON.parse(heroSlideshow.getAttribute('data-slides'));
        var heroMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
        var heroPlayback = heroSlideshow.querySelector('.hero-playback');
        var heroCaption = heroSlideshow.querySelector('.hero-slide-caption');
        var heroCurrent = heroSlideshow.querySelector('.hero-slide');
        var heroIndex = 0;
        var heroTargetIndex = 0;
        var heroPaused = false;
        var heroTimer;
        var heroStarted = 0;
        var heroInterval = 3000;
        var heroRemaining = heroInterval;
        var heroGeneration = 0;
        var heroPhotos = {};
        var heroSizes = heroSlideshow.dataset.slideSizes;
        var initialPhoto = heroCurrent;
        heroPhotos[0] = {
            photo: initialPhoto,
            ready: initialPhoto.decode().then(function () { return true; }, function () { return false; })
        };
        var categoryInteraction = heroSlideshow.classList.contains('category-slideshow');
        var categoryHover = false;
        var categoryFocus = false;
        var categoryTouch = false;

        function heroRunning() {
            return heroSlides.length > 1 && !heroPaused && !heroMotion.matches && !document.hidden &&
                !(categoryHover || categoryFocus || categoryTouch);
        }

        function prepareHeroSlide(index) {
            if (heroPhotos[index]) return heroPhotos[index];
            var photo = new Image();
            photo.decoding = 'async';
            var ready = new Promise(function (resolve) {
                photo.onload = function () {
                    if (photo.decode) photo.decode().then(function () { resolve(true); }, function () { resolve(true); });
                    else resolve(true);
                };
                photo.onerror = function () { resolve(false); };
            });
            photo.fetchPriority = 'low';
            if (heroSlides[index].srcset) {
                photo.sizes = heroSizes;
                photo.srcset = heroSlides[index].srcset;
            }
            photo.src = heroSlides[index].src;
            heroPhotos[index] = { photo: photo, ready: ready };
            return heroPhotos[index];
        }

        function stopHeroTimer(preserveProgress) {
            heroSlideshow.setAttribute('aria-busy', 'false');
            if (preserveProgress) heroTargetIndex = heroIndex;
            if (heroTimer !== undefined) {
                if (preserveProgress) heroRemaining = Math.max(0, heroRemaining - (performance.now() - heroStarted));
                window.clearTimeout(heroTimer);
                heroTimer = undefined;
            }
            heroGeneration += 1;
        }

        function showHeroSlide(index) {
            var generation = ++heroGeneration;
            heroSlideshow.setAttribute('aria-busy', 'true');
            var prepared = prepareHeroSlide(index);
            return prepared.ready.then(function (loaded) {
                if (generation !== heroGeneration) return false;
                heroSlideshow.setAttribute('aria-busy', 'false');
                if (loaded) {
                    var previous = heroCurrent;
                    var photo = prepared.photo.cloneNode();
                    photo.className = 'hero-slide';
                    photo.fetchPriority = 'auto';
                    photo.alt = heroSlides[index].name;
                    photo.width = 800;
                    photo.height = 640;
                    heroCurrent.parentNode.appendChild(photo);
                    photo.getBoundingClientRect();
                    photo.classList.add('is-active');
                    heroCaption.textContent = heroSlides[index].name;
                    heroCurrent = photo;
                    heroIndex = index;
                    if (heroMotion.matches) previous.remove();
                    else window.setTimeout(function () { previous.remove(); }, 320);
                    if (heroRunning()) prepareHeroSlide((index + 1) % heroSlides.length);
                }
                return true;
            });
        }

        function scheduleHeroSlide() {
            if (!heroRunning()) return;
            heroStarted = performance.now();
            heroTimer = window.setTimeout(function () {
                heroTimer = undefined;
                heroTargetIndex = (heroIndex + 1) % heroSlides.length;
                showHeroSlide(heroTargetIndex).then(function (settled) {
                    if (settled) {
                        heroRemaining = heroInterval;
                        scheduleHeroSlide();
                    }
                });
            }, heroRemaining);
        }

        function syncHeroPlayback() {
            var paused = heroPaused || heroMotion.matches;
            heroPlayback.setAttribute('aria-pressed', String(paused));
            heroPlayback.setAttribute('aria-label', heroMotion.matches ? 'Automatic slideshow paused for reduced motion. Use previous and next controls.' : paused ? 'Resume product slideshow' : 'Pause product slideshow');
            heroSlideshow.setAttribute('data-paused', String(paused));
        }
        heroPlayback.addEventListener('click', function () {
            if (heroMotion.matches) return;
            stopHeroTimer(true);
            heroPaused = !(heroPaused || heroMotion.matches);
            syncHeroPlayback();
            scheduleHeroSlide();
        });
        function navigateHero(direction, event) {
            event.stopPropagation();
            stopHeroTimer(false);
            heroRemaining = heroInterval;
            heroTargetIndex = (heroTargetIndex + direction + heroSlides.length) % heroSlides.length;
            showHeroSlide(heroTargetIndex).then(function (settled) { if (settled) scheduleHeroSlide(); });
        }
        heroSlideshow.querySelector('.hero-slide-previous').addEventListener('click', function (event) { navigateHero(-1, event); });
        heroSlideshow.querySelector('.hero-slide-next').addEventListener('click', function (event) { navigateHero(1, event); });
        heroPlayback.addEventListener('keydown', function (event) {
            if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') {
                event.preventDefault();
                navigateHero(event.key === 'ArrowLeft' ? -1 : 1, event);
            }
        });
        heroMotion.addEventListener('change', function () {
            stopHeroTimer(true);
            syncHeroPlayback();
            scheduleHeroSlide();
        });
        document.addEventListener('visibilitychange', function () {
            stopHeroTimer(true);
            scheduleHeroSlide();
        });
        if (categoryInteraction) {
            function interactionChanged() {
                stopHeroTimer(true);
                scheduleHeroSlide();
            }
            heroSlideshow.addEventListener('mouseenter', function () { categoryHover = true; interactionChanged(); });
            heroSlideshow.addEventListener('mouseleave', function () { categoryHover = false; interactionChanged(); });
            heroSlideshow.addEventListener('focusin', function () { categoryFocus = true; interactionChanged(); });
            heroSlideshow.addEventListener('focusout', function (event) {
                categoryFocus = heroSlideshow.contains(event.relatedTarget);
                interactionChanged();
            });
            var touchStart;
            heroSlideshow.addEventListener('touchstart', function (event) {
                var touch = event.touches[0];
                touchStart = { x: touch.clientX, y: touch.clientY };
                categoryTouch = true;
                interactionChanged();
            }, { passive: true });
            heroSlideshow.addEventListener('touchend', function (event) {
                categoryTouch = false;
                var touch = event.changedTouches[0];
                var dx = touchStart ? touch.clientX - touchStart.x : 0;
                var dy = touchStart ? touch.clientY - touchStart.y : 0;
                touchStart = null;
                if (Math.abs(dx) > 40 && Math.abs(dx) > Math.abs(dy)) navigateHero(dx < 0 ? 1 : -1, event);
                else interactionChanged();
            }, { passive: true });
            heroSlideshow.addEventListener('touchcancel', function () {
                categoryTouch = false;
                touchStart = null;
                interactionChanged();
            }, { passive: true });
        }
        heroPhotos[0].ready.then(function () {
            if (heroRunning()) prepareHeroSlide(1 % heroSlides.length);
        });
        syncHeroPlayback();
        scheduleHeroSlide();
    });
})();
