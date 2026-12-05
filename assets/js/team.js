/* Edit /site/data/team.json to maintain the directory; no HTML rebuild needed. */
(function () {
    'use strict';
    var directory = document.getElementById('teamDirectory');
    var status = document.getElementById('teamStatus');
    var supportIndex = document.getElementById('teamSupportIndex');
    var supportList = document.getElementById('teamSupportList');
    if (!directory) return;

    function text(value) { return typeof value === 'string' ? value.trim() : ''; }
    function supportIcon(area, decorative) {
        var container = document.createElement('span');
        container.className = 'team-support-icon';
        var icon = document.createElement('img');
        icon.src = area.icon;
        icon.alt = decorative ? '' : area.label;
        icon.width = 40;
        icon.height = 40;
        container.appendChild(icon);
        return container;
    }
    function renderIndex(areas) {
        if (!supportIndex || !supportList) return;
        var entries = document.createDocumentFragment();
        areas.forEach(function (area) {
            var entry = document.createElement('li');
            entry.appendChild(supportIcon(area, true));
            var label = document.createElement('span');
            label.textContent = area.label;
            entry.appendChild(label);
            entries.appendChild(entry);
        });
        supportList.replaceChildren(entries);
        supportIndex.hidden = areas.length === 0;
    }
    function profile(member, areas) {
        var name = text(member.name) || 'Team member';
        var row = document.createElement('article');
        row.className = 'team-entry';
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
            image.hidden = true;
            image.addEventListener('load', function () { image.hidden = false; placeholder.hidden = true; });
            image.addEventListener('error', function () { image.remove(); placeholder.hidden = false; });
            image.src = photo;
            portrait.appendChild(image);
        }
        var copy = document.createElement('div');
        var heading = document.createElement('h2');
        heading.textContent = name;
        copy.appendChild(heading);
        if (text(member.designation)) {
            var designation = document.createElement('p');
            designation.textContent = text(member.designation);
            copy.appendChild(designation);
        }
        var assigned = Array.isArray(member.supportAreas) ? member.supportAreas : [];
        var validAreas = areas.filter(function (area) { return assigned.indexOf(area.id) !== -1; });
        if (validAreas.length) {
            var icons = document.createElement('ul');
            icons.className = 'team-support-roles';
            icons.setAttribute('aria-label', 'Support areas');
            validAreas.forEach(function (area) {
                var item = document.createElement('li');
                item.appendChild(supportIcon(area, false));
                icons.appendChild(item);
            });
            copy.appendChild(icons);
        }
        row.appendChild(portrait);
        row.appendChild(copy);
        return row;
    }
    function order(member) { return typeof member.order === 'number' && Number.isFinite(member.order) ? member.order : Number.MAX_SAFE_INTEGER; }
    fetch(directory.getAttribute('data-source'), { cache: 'no-store' })
        .then(function (response) {
            if (!response.ok) throw new Error('Team directory unavailable');
            return response.json();
        })
        .then(function (data) {
            if (!Array.isArray(data.teamMembers)) throw new Error('Invalid team directory');
            var seen = new Set();
            var areas = (Array.isArray(data.supportAreas) ? data.supportAreas : []).filter(function (area) {
                if (!area || !text(area.id) || !text(area.label) || seen.has(area.id)) return false;
                if (typeof area.icon !== 'string' || area.icon.charAt(0) !== '/' || area.icon.charAt(1) === '/') return false;
                seen.add(area.id);
                return true;
            });
            var members = data.teamMembers.filter(function (member) { return member && member.enabled === true; });
            members.sort(function (a, b) { return order(a) - order(b); });
            var fragment = document.createDocumentFragment();
            members.forEach(function (member) { fragment.appendChild(profile(member, areas)); });
            directory.replaceChildren(fragment);
            renderIndex(areas);
            status.textContent = members.length ? '' : 'Our team directory will be available soon.';
            status.hidden = members.length > 0;
        })
        .catch(function () { status.textContent = 'Our team directory is temporarily unavailable. Please contact us below.'; })
        .finally(function () { directory.setAttribute('aria-busy', 'false'); });
}());
