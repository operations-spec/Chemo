/* Restore the selected theme before styles paint on each page. */
(function () {
    'use strict';
    var theme = 'light';
    try {
        if (window.localStorage.getItem('cgi-theme') === 'dark') theme = 'dark';
    } catch (error) {
        /* Storage may be blocked; the theme toggle still works on this page. */
    }
    document.documentElement.setAttribute('data-theme', theme);
})();
