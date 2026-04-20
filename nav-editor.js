// Browser-based nav editor.
// Activate by appending ?edit=1 to any page URL. Edits persist in localStorage
// (per-origin), so they show across pages but only in your browser.
// Use the "Export HTML" button to copy the markup back into the source files.

(function () {
    const STORAGE_KEY = 'breatheon-nav-v1';
    const isEditMode = new URLSearchParams(window.location.search).get('edit') === '1';

    function loadModel() {
        try {
            const stored = localStorage.getItem(STORAGE_KEY);
            if (stored) return JSON.parse(stored);
        } catch (_) {}
        return parseDomToModel();
    }

    function parseDomToModel() {
        const items = [];
        document.querySelectorAll('nav > ul > li').forEach(li => {
            const a = li.querySelector(':scope > a');
            if (!a) return;
            items.push({
                text: a.textContent.trim(),
                href: a.getAttribute('href') || '#',
                target: a.getAttribute('target') || null,
                rel: a.getAttribute('rel') || null,
                className: a.className || null,
                subheadings: []
            });
        });
        return { items };
    }

    function saveModel(model) {
        try {
            localStorage.setItem(STORAGE_KEY, JSON.stringify(model));
        } catch (_) {}
    }

    function renderNav(model) {
        const ul = document.querySelector('nav > ul');
        if (!ul) return;
        ul.innerHTML = '';
        model.items.forEach(item => {
            const li = document.createElement('li');
            li.className = 'nav-item';
            const hasSubs = Array.isArray(item.subheadings) && item.subheadings.length > 0;
            if (hasSubs) li.classList.add('has-dropdown');

            const a = document.createElement('a');
            a.href = item.href || '#';
            a.textContent = item.text;
            if (item.target) a.setAttribute('target', item.target);
            if (item.rel) a.setAttribute('rel', item.rel);
            if (item.className) a.className = item.className;
            li.appendChild(a);

            if (hasSubs) {
                const sub = document.createElement('ul');
                sub.className = 'nav-dropdown';
                item.subheadings.forEach(s => {
                    const subLi = document.createElement('li');
                    const subA = document.createElement('a');
                    subA.href = s.href || '#';
                    subA.textContent = s.text;
                    subLi.appendChild(subA);
                    sub.appendChild(subLi);
                });
                li.appendChild(sub);
            }

            ul.appendChild(li);
        });
    }

    function attachEditor(model) {
        document.body.classList.add('nav-editing');

        const toolbar = document.createElement('div');
        toolbar.className = 'nav-editor-toolbar';
        toolbar.innerHTML =
            '<span class="status">● Editing nav</span>' +
            '<button data-action="export">Export HTML</button>' +
            '<button data-action="reset">Reset</button>' +
            '<button data-action="exit">Exit</button>';
        document.body.appendChild(toolbar);

        toolbar.addEventListener('click', e => {
            const btn = e.target.closest('button');
            if (!btn) return;
            const action = btn.dataset.action;
            if (action === 'export') exportHtml(model);
            else if (action === 'reset') {
                if (confirm('Discard all edits and revert to the original nav?')) {
                    localStorage.removeItem(STORAGE_KEY);
                    location.reload();
                }
            } else if (action === 'exit') {
                const url = new URL(location.href);
                url.searchParams.delete('edit');
                location.href = url.toString();
            }
        });

        document.querySelectorAll('nav > ul > li').forEach((li, idx) => {
            wireNavItem(li, idx, model);
        });
    }

    function wireNavItem(li, idx, model) {
        const a = li.querySelector(':scope > a');
        if (a) {
            a.contentEditable = 'true';
            a.classList.add('nav-editable');
            a.addEventListener('click', e => e.preventDefault(), true);
            a.addEventListener('input', () => {
                model.items[idx].text = a.textContent.trim();
                saveModel(model);
            });
            a.addEventListener('keydown', e => {
                if (e.key === 'Enter') { e.preventDefault(); a.blur(); }
            });
        }

        const controls = document.createElement('div');
        controls.className = 'nav-edit-controls';
        controls.innerHTML =
            '<button data-action="add-sub" title="Add subheading">+ subheading</button>' +
            '<button data-action="edit-href" title="Edit link URL">link</button>' +
            '<button data-action="delete-item" title="Delete this item">×</button>';
        li.appendChild(controls);

        controls.addEventListener('click', e => {
            const btn = e.target.closest('button');
            if (!btn) return;
            e.preventDefault();
            const action = btn.dataset.action;
            if (action === 'add-sub') {
                const text = prompt('Subheading label:');
                if (!text) return;
                const href = prompt('Subheading link (URL or #anchor):', '#') || '#';
                model.items[idx].subheadings = model.items[idx].subheadings || [];
                model.items[idx].subheadings.push({ text: text.trim(), href: href.trim() });
                saveModel(model);
                rerender(model);
            } else if (action === 'edit-href') {
                const newHref = prompt('Link URL for this item:', model.items[idx].href || '#');
                if (newHref !== null) {
                    model.items[idx].href = newHref.trim();
                    saveModel(model);
                    rerender(model);
                }
            } else if (action === 'delete-item') {
                if (confirm('Delete this nav item?')) {
                    model.items.splice(idx, 1);
                    saveModel(model);
                    rerender(model);
                }
            }
        });

        const subUl = li.querySelector(':scope > .nav-dropdown');
        if (!subUl) return;
        subUl.querySelectorAll(':scope > li').forEach((subLi, sidx) => {
            const subA = subLi.querySelector('a');
            if (subA) {
                subA.contentEditable = 'true';
                subA.classList.add('nav-editable');
                subA.addEventListener('click', e => e.preventDefault(), true);
                subA.addEventListener('input', () => {
                    model.items[idx].subheadings[sidx].text = subA.textContent.trim();
                    saveModel(model);
                });
                subA.addEventListener('keydown', e => {
                    if (e.key === 'Enter') { e.preventDefault(); subA.blur(); }
                });
            }

            const subControls = document.createElement('span');
            subControls.className = 'nav-edit-sub-controls';
            subControls.innerHTML =
                '<button data-action="edit-sub-href" title="Edit link">🔗</button>' +
                '<button data-action="delete-sub" title="Delete subheading">×</button>';
            subLi.appendChild(subControls);

            subControls.addEventListener('click', e => {
                const btn = e.target.closest('button');
                if (!btn) return;
                e.preventDefault();
                e.stopPropagation();
                const action = btn.dataset.action;
                if (action === 'edit-sub-href') {
                    const cur = model.items[idx].subheadings[sidx].href || '#';
                    const next = prompt('Subheading link:', cur);
                    if (next !== null) {
                        model.items[idx].subheadings[sidx].href = next.trim();
                        saveModel(model);
                        rerender(model);
                    }
                } else if (action === 'delete-sub') {
                    if (confirm('Delete this subheading?')) {
                        model.items[idx].subheadings.splice(sidx, 1);
                        saveModel(model);
                        rerender(model);
                    }
                }
            });
        });
    }

    function rerender(model) {
        renderNav(model);
        document.querySelectorAll('nav > ul > li').forEach((li, idx) => wireNavItem(li, idx, model));
        if (typeof window.attachNavTransitions === 'function') {
            window.attachNavTransitions();
        }
    }

    function exportHtml(model) {
        const lines = ['<ul>'];
        model.items.forEach(item => {
            const attrs = ['href="' + esc(item.href || '#') + '"'];
            if (item.target) attrs.push('target="' + esc(item.target) + '"');
            if (item.rel) attrs.push('rel="' + esc(item.rel) + '"');
            if (item.className) attrs.push('class="' + esc(item.className) + '"');
            const open = '<li><a ' + attrs.join(' ') + '>' + esc(item.text) + '</a>';
            const hasSubs = item.subheadings && item.subheadings.length;
            if (hasSubs) {
                lines.push('    ' + open);
                lines.push('        <ul class="nav-dropdown">');
                item.subheadings.forEach(s => {
                    lines.push('            <li><a href="' + esc(s.href || '#') + '">' + esc(s.text) + '</a></li>');
                });
                lines.push('        </ul>');
                lines.push('    </li>');
            } else {
                lines.push('    ' + open + '</li>');
            }
        });
        lines.push('</ul>');
        const html = lines.join('\n');

        const modal = document.createElement('div');
        modal.className = 'nav-editor-modal';
        modal.innerHTML =
            '<div class="nav-editor-modal-inner">' +
            '<h3>Export nav HTML</h3>' +
            '<p>Replace the <code>&lt;ul&gt;</code> inside <code>&lt;nav&gt;</code> in <code>index.html</code>, <code>about.html</code>, <code>contact.html</code>, and <code>get-involved.html</code> with this:</p>' +
            '<textarea readonly></textarea>' +
            '<div class="nav-editor-modal-actions">' +
            '<button data-action="copy">Copy to clipboard</button>' +
            '<button data-action="close">Close</button>' +
            '</div></div>';
        const ta = modal.querySelector('textarea');
        ta.value = html;
        document.body.appendChild(modal);

        modal.addEventListener('click', e => {
            if (e.target === modal) { modal.remove(); return; }
            const btn = e.target.closest('button');
            if (!btn) return;
            const action = btn.dataset.action;
            if (action === 'copy') {
                ta.select();
                try {
                    navigator.clipboard.writeText(ta.value);
                } catch (_) {
                    document.execCommand('copy');
                }
                btn.textContent = 'Copied!';
                setTimeout(() => { btn.textContent = 'Copy to clipboard'; }, 1500);
            } else if (action === 'close') {
                modal.remove();
            }
        });
    }

    function esc(s) {
        return String(s).replace(/[&<>"']/g, c => ({
            '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
        }[c]));
    }

    document.addEventListener('DOMContentLoaded', () => {
        const model = loadModel();
        saveModel(model);
        renderNav(model);
        if (isEditMode) attachEditor(model);
    });
})();
