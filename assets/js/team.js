/* Edit /site/data/team.json to maintain the directory; no HTML rebuild needed. */
(function () {
    'use strict';
    var directory = document.getElementById('teamDirectory');
    var status = document.getElementById('teamStatus');
    if (!directory) return;

    function text(value) { return typeof value === 'string' ? value.trim() : ''; }
    function contactLink(value, type) {
        var label = text(value);
        if (!label) return null;
        var isEmail = type === 'email';
        var destination = isEmail ? encodeURIComponent(label).replace('%40', '@') : label.replace(/[^\d+]/g, '');
        if (!destination) return null;
        var link = document.createElement('a');
        link.className = 'profile-contact-link';
        link.href = (isEmail ? 'mailto:' : 'tel:') + destination;
        var icon = document.createElement('i');
        icon.className = 'fa-solid ' + (isEmail ? 'fa-envelope' : 'fa-phone');
        icon.setAttribute('aria-hidden', 'true');
        var copy = document.createElement('span');
        copy.textContent = label;
        link.append(icon, copy);
        return link;
    }
    function renderLeadershipContacts(contacts) {
        document.querySelectorAll('figcaption[data-leader-contact]').forEach(function (caption) {
            var contact = contacts && contacts[caption.dataset.leaderContact];
            if (!contact) return;
            var email = contactLink(contact.email, 'email');
            var phone = contactLink(contact.phone, 'phone');
            if (!email && !phone) return;
            var row = document.createElement('div');
            row.className = 'journey-leader-contacts';
            if (email) row.appendChild(email);
            if (phone) row.appendChild(phone);
            caption.appendChild(row);
        });
    }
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
        icon.addEventListener('error', showFallback, { once: true });
        icon.src = path;
        container.appendChild(icon);
        return container;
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
        var email = contactLink(member.email, 'email');
        var phone = contactLink(member.phone, 'phone');
        var details = copy;
        if (email || phone) {
            var info = document.createElement('div');
            info.className = 'staff-info';
            details = document.createElement('div');
            details.className = 'staff-info-copy';
            var column = document.createElement('div');
            column.className = 'staff-contact-column';
            var contacts = document.createElement('div');
            contacts.className = 'staff-contact-block';
            if (email) contacts.appendChild(email);
            if (phone) contacts.appendChild(phone);
            column.appendChild(contacts);
            info.append(details, column);
            copy.appendChild(info);
        }
        var heading = document.createElement('h2');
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
            var badges = document.createElement('ul');
            badges.className = 'team-support-roles';
            badges.setAttribute('aria-label', 'Support areas');
            badges.setAttribute('role', 'list');
            validAreas.forEach(function (area) {
                var item = document.createElement('li');
                item.className = 'team-support-badge';
                var label = document.createElement('span');
                label.textContent = area.label;
                item.appendChild(supportIcon(area));
                item.appendChild(label);
                badges.appendChild(item);
            });
            copy.appendChild(badges);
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
                seen.add(area.id);
                return true;
            });
            var members = data.teamMembers.filter(function (member) { return member && member.enabled === true; });
            members.sort(function (a, b) { return order(a) - order(b); });
            var fragment = document.createDocumentFragment();
            members.forEach(function (member) { fragment.appendChild(profile(member, areas)); });
            directory.replaceChildren(fragment);
            renderLeadershipContacts(data.leadershipContacts);
            status.textContent = members.length ? '' : 'Our team directory will be available soon.';
            status.hidden = members.length > 0;
        })
        .catch(function () { status.textContent = 'Our team directory is temporarily unavailable. Please contact us below.'; })
        .finally(function () { directory.setAttribute('aria-busy', 'false'); });
}());
