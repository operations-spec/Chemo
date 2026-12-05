/* Edit /site/data/team.json to maintain the directory; no HTML rebuild needed. */
(function () {
    'use strict';
    var directory = document.getElementById('teamDirectory');
    var status = document.getElementById('teamStatus');
    if (!directory) return;

    function text(value) { return typeof value === 'string' ? value.trim() : ''; }
    function profile(member) {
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
            var members = data.teamMembers.filter(function (member) { return member && member.enabled === true; });
            members.sort(function (a, b) { return order(a) - order(b); });
            var fragment = document.createDocumentFragment();
            members.forEach(function (member) { fragment.appendChild(profile(member)); });
            directory.replaceChildren(fragment);
            status.textContent = members.length ? '' : 'Our team directory will be available soon.';
            status.hidden = members.length > 0;
        })
        .catch(function () { status.textContent = 'Our team directory is temporarily unavailable. Please contact us below.'; })
        .finally(function () { directory.setAttribute('aria-busy', 'false'); });
}());
