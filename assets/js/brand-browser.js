/* One active brand; boxes never move or change their grid columns. */
(function () {
    'use strict';
    var boxes = Array.prototype.slice.call(document.querySelectorAll('.brand-box'));
    var reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
    var activeBrandId = null;
    if (!boxes.length) return;

    function cancel(box) {
        if (box.brandAnimation) {
            box.brandAnimation.cancel();
            box.brandAnimation = null;
        }
    }
    function render(box, expanded) {
        var panel = box.querySelector('.brand-panel');
        var fromHeight = panel.hidden ? 0 : panel.getBoundingClientRect().height;
        var fromOpacity = panel.hidden ? 0 : Number(getComputedStyle(panel).opacity);
        cancel(box);
        box.classList.toggle('is-open', expanded);
        box.querySelectorAll('[data-brand-toggle]').forEach(function (button) {
            button.setAttribute('aria-expanded', String(expanded));
            button.setAttribute('aria-label', (expanded ? 'Collapse ' : 'Expand ') + document.getElementById(panel.getAttribute('aria-labelledby')).textContent + ' products');
        });
        panel.setAttribute('aria-hidden', String(!expanded));
        panel.inert = !expanded;
        if (!expanded && fromHeight === 0) { panel.hidden = true; return; }
        panel.hidden = false;
        var targetHeight = expanded ? panel.scrollHeight : 0;
        if (reducedMotion.matches || !panel.animate) { panel.hidden = !expanded; return; }
        var animation = panel.animate([
            { height: fromHeight + 'px', opacity: fromOpacity },
            { height: targetHeight + 'px', opacity: expanded ? 1 : 0 }
        ], { duration: expanded ? 220 : 180, easing: 'ease-out', fill: 'forwards' });
        box.brandAnimation = animation;
        animation.onfinish = function () {
            if (box.brandAnimation !== animation) return;
            panel.hidden = !expanded;
            box.brandAnimation = null;
            animation.cancel();
        };
    }
    function selectBrand(identity) {
        activeBrandId = identity;
        boxes.forEach(function (box) {
            var expanded = box.getAttribute('data-brand-id') === activeBrandId;
            if (expanded !== box.classList.contains('is-open') || box.brandAnimation) render(box, expanded);
        });
    }
    boxes.forEach(function (box) {
        var identity = box.getAttribute('data-brand-id');
        box.querySelectorAll('[data-brand-toggle]').forEach(function (button) {
            button.addEventListener('click', function (event) {
                event.stopPropagation();
                selectBrand(activeBrandId === identity ? null : identity);
            });
        });
        box.querySelector('[data-brand-collapse]').addEventListener('click', function () {
            box.querySelector('[data-brand-toggle]').focus({ preventScroll: true });
            selectBrand(null);
        });
        box.querySelectorAll('.brand-view-link, .brand-view-more, .brand-product').forEach(function (link) {
            link.addEventListener('click', function (event) { event.stopPropagation(); });
        });
    });
    document.querySelectorAll('[data-category-toggle]').forEach(function (button) {
        button.addEventListener('click', function () {
            var content = document.getElementById(button.getAttribute('aria-controls'));
            var expanded = button.getAttribute('aria-expanded') === 'true';
            button.setAttribute('aria-expanded', String(!expanded));
            content.hidden = expanded;
            if (!expanded && !reducedMotion.matches && content.animate) {
                content.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 160 });
            }
        });
    });
    function settleAnimations() {
        boxes.forEach(function (box) {
            if (!box.brandAnimation) return;
            cancel(box);
            box.querySelector('.brand-panel').hidden = box.getAttribute('data-brand-id') !== activeBrandId;
        });
    }
    window.addEventListener('resize', settleAnimations);
    reducedMotion.addEventListener('change', settleAnimations);
}());
