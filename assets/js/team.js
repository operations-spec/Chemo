/* Edit /site/data/team.json to maintain the directory; no HTML rebuild needed. */
(function () {
    'use strict';
    var directory = document.getElementById('teamDirectory');
    var status = document.getElementById('teamStatus');
    if (!directory) return;
    var variants = JSON.parse(directory.dataset.images || '{}');

    function text(value) { return typeof value === 'string' ? value.trim() : ''; }
    function supportIcon(area) {
        var container = document.createElement('span');
        container.className = 'team-support-icon';
        container.setAttribute('aria-hidden', 'true');
        function showFallback() {
            // Lucide Circle Check
            container.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="m9 12 2 2 4-4"/></svg>';
        }
        var path = text(area.icon);
        if (path.charAt(0) !== '/' || path.charAt(1) === '/') {
            showFallback();
            return container;
        }
        var icon = document.createElement('img');
        icon.alt = '';
        icon.width = 22;
        icon.height = 22;
        icon.loading = 'lazy';
        icon.decoding = 'async';
        if (variants[path] && variants[path].srcset) {
            icon.sizes = '22px';
            icon.srcset = variants[path].srcset;
        }
        icon.addEventListener('error', showFallback, { once: true });
        icon.src = path;
        container.appendChild(icon);
        return container;
    }
    function profile(member, areas) {
        var name = text(member.name) || 'Team member';
        var row = document.createElement('article');
        row.className = 'team-entry';
        var expertiseLabels = member.expertiseLabels;
        if (expertiseLabels) row.classList.add('team-entry-featured');
        var portrait = document.createElement('div');
        portrait.className = 'team-portrait';
        var placeholder = document.createElement('span');
        placeholder.className = 'team-portrait-placeholder';
        placeholder.setAttribute('role', 'img');
        placeholder.setAttribute('aria-label', 'Portrait unavailable for ' + name);
        placeholder.textContent = name.split(/\s+/).slice(0, 2).map(function (part) { return part.charAt(0); }).join('');
        portrait.appendChild(placeholder);
        var photo = text(member.photo);
        if (photo.charAt(0) === '/' && photo.charAt(1) !== '/') {
            var image = document.createElement('img');
            image.alt = name;
            image.width = 240;
            image.height = 300;
            image.loading = 'lazy';
            image.decoding = 'async';
            image.style.opacity = '0';
            image.addEventListener('load', function () { image.style.opacity = ''; placeholder.hidden = true; });
            image.addEventListener('error', function () { image.remove(); placeholder.hidden = false; });
            var variant = variants[photo];
            if (variant && variant.srcset) {
                image.sizes = 'auto, 320px';
                image.srcset = variant.srcset;
            }
            image.src = photo;
            portrait.appendChild(image);
        }
        var copy = document.createElement('div');
        copy.className = 'team-card-content';
        var details = document.createElement('div');
        details.className = 'staff-info';
        copy.appendChild(details);
        var heading = document.createElement('h4');
        heading.textContent = name;
        details.appendChild(heading);
        if (text(member.designation)) {
            var designation = document.createElement('p');
            designation.textContent = text(member.designation);
            details.appendChild(designation);
        }
        var assigned = Array.isArray(member.supportAreas) ? member.supportAreas : [];
        var validAreas = areas.filter(function (area) { return assigned.indexOf(area.id) !== -1; });
        if (validAreas.length) {
            var expertise = document.createElement('div');
            expertise.className = 'team-expertise';
            var expertiseHeading = document.createElement('h5');
            expertiseHeading.className = 'team-expertise-heading';
            expertiseHeading.textContent = expertiseLabels ? 'Expertise' : 'Professional Expertise';
            var badges = document.createElement('ul');
            badges.className = 'team-support-roles';
            badges.setAttribute('role', 'list');
            validAreas.forEach(function (area) {
                var item = document.createElement('li');
                item.className = 'team-support-badge';
                var label = document.createElement('span');
                label.textContent = text(expertiseLabels && expertiseLabels[area.id]) || area.label;
                item.appendChild(supportIcon(area));
                item.appendChild(label);
                badges.appendChild(item);
            });
            expertise.append(expertiseHeading, badges);
            copy.appendChild(expertise);
        }
        row.appendChild(portrait);
        row.appendChild(copy);
        return row;
    }
    function order(member) { return typeof member.order === 'number' && Number.isFinite(member.order) ? member.order : Number.MAX_SAFE_INTEGER; }
    fetch(directory.getAttribute('data-source'))
        .then(function (response) {
            if (!response.ok) throw new Error('Team directory unavailable');
            return response.json();
        })
        .then(function (data) {
            if (!Array.isArray(data.teamMembers)) throw new Error('Invalid team directory');
            var seen = new Set();
            var areas = (Array.isArray(data.supportAreas) ? data.supportAreas : []).filter(function (area) {
                if (!area || !text(area.id) || !text(area.label) || seen.has(area.id)) return false;
                seen.add(area.id);
                return true;
            });
            var members = data.teamMembers.filter(function (member) { return member && member.enabled === true; });
            members.sort(function (a, b) { return order(a) - order(b); });
            var fragment = document.createDocumentFragment();
            var groupGrids = new Map();
            (Array.isArray(data.groups) ? data.groups : []).forEach(function (group) {
                if (!members.some(function (member) { return member.group === group.id; })) return;
                var section = document.createElement('section');
                var heading = document.createElement('h3');
                heading.className = 'team-group-heading';
                heading.textContent = group.label;
                var grid = document.createElement('div');
                grid.className = 'team-group-grid';
                section.append(heading, grid);
                fragment.appendChild(section);
                groupGrids.set(group.id, grid);
            });
            members.forEach(function (member) {
                (groupGrids.get(member.group) || fragment).appendChild(profile(member, areas));
            });
            directory.replaceChildren(fragment);
            status.textContent = members.length ? '' : 'Our team directory will be available soon.';
            status.hidden = members.length > 0;
        })
        .catch(function () { status.textContent = 'Our team directory is temporarily unavailable. Please contact us below.'; })
        .finally(function () { directory.setAttribute('aria-busy', 'false'); });
}());
