// Pagination der Session-Karten: dynamisch nach Layout —
        // maximal 2 Zeilen, pro Zeile so viele Karten, wie das Grid
        // hergibt (ab lg-Breite 3, darunter 2). Passt sich beim
        // Resize ( debounce ) automatisch an; der Pager wird nur
        // gezeigt, wenn ueberhaupt mehrere Seiten noetig sind.
        (function () {
            const items = Array.from(document.querySelectorAll('#sessionGrid .session-item'));
            const bar = document.getElementById('sessionPagerBar');
            if (!items.length || !bar) return;
            const prev = document.getElementById('sessionPrev');
            const next = document.getElementById('sessionNext');
            const info = document.getElementById('sessionPageInfo');
            let page = 1;
            let resizeTimer;
            // Bootstrap-Breakpoints: lg startet bei 992 px (col-lg-4
            // => 3 Karten pro Zeile), darunter col-6 => 2 pro Zeile.
            const cardsPerRow = () => (window.innerWidth >= 992 ? 3 : 2);
            function apply() {
                const perPage = cardsPerRow() * 2;   // max. 2 Zeilen
                const pages = Math.max(1, Math.ceil(items.length / perPage));
                page = Math.min(Math.max(1, page), pages);
                items.forEach((el, i) => {
                    el.style.display =
                        (i >= (page - 1) * perPage && i < page * perPage) ? '' : 'none';
                });
                info.textContent = `Seite ${page}/${pages}`;
                prev.disabled = page <= 1;
                next.disabled = page >= pages;
                bar.style.display = pages > 1 ? '' : 'none';
            }
            prev.addEventListener('click', () => { page -= 1; apply(); });
            next.addEventListener('click', () => { page += 1; apply(); });
            window.addEventListener('resize', () => {
                clearTimeout(resizeTimer);
                resizeTimer = setTimeout(apply, 200);
            });
            apply();
        })();

// Speichern ohne Seiten-Reload: die Wert-Formulare (Ladetyp,
        // SOC, km) werden per fetch als JSON gesendet; Feedback kommt
        // als Toast, das Status-Badge und die SOC-Anzeige werden
        // direkt in der Karte aktualisiert. Formulare ohne
        // data-ajax (Upload, Loeschen, Sync) bleiben normale POSTs.
        (function () {
            const STATUS_LABELS = {
                pending: 'nicht gesendet', cost_set: 'nicht gesendet',
                uploaded: 'uploaded', changed: 'geaendert',
                missing: 'fehlende Daten', error: 'Fehler'
            };
            function toast(message, category) {
                let box = document.getElementById('toastBox');
                if (!box) {
                    box = document.createElement('div');
                    box.id = 'toastBox';
                    box.className = 'toast-container position-fixed top-0 start-50 translate-middle-x p-3';
                    box.style.zIndex = '1080';
                    document.body.appendChild(box);
                }
                const el = document.createElement('div');
                el.className = 'alert shadow py-2 px-3 mb-2 ' +
                    (category === 'error' ? 'alert-danger' : 'alert-success');
                el.setAttribute('role', 'alert');
                el.textContent = message;
                box.appendChild(el);
                setTimeout(() => el.remove(), 4000);
            }
            function updateBadge(item, status) {
                if (!item || !STATUS_LABELS[status]) return;
                const badge = item.querySelector('.card-title ~ .badge, .d-flex .badge');
                if (!badge) return;
                badge.className = 'badge badge-' + status;
                badge.textContent = STATUS_LABELS[status];
            }
            document.querySelectorAll('form[data-ajax]').forEach(form => {
                form.addEventListener('submit', async ev => {
                    ev.preventDefault();
                    const btn = form.querySelector('button[type="submit"]');
                    const item = form.closest('.session-item');
                    const oldHtml = btn ? btn.innerHTML : '';
                    if (btn) {
                        btn.disabled = true;
                        btn.innerHTML = '<span class="spinner-border spinner-border-sm"></span>';
                    }
                    try {
                        const resp = await fetch(form.action, {
                            method: 'POST',
                            body: new FormData(form),
                            headers: { 'X-Requested-With': 'XMLHttpRequest' }
                        });
                        const data = await resp.json();
                        if (data.status === 'ok' || data.status === 'uploaded') {
                            toast(data.message || 'Gespeichert', 'success');
                            updateBadge(item, data.session_status);
                            const sIn = form.querySelector('[name="start_soc"]');
                            const eIn = form.querySelector('[name="end_soc"]');
                            if (sIn && eIn && item) {
                                item.querySelector('.soc-start').textContent =
                                    sIn.value ? sIn.value + '%' : '–';
                                item.querySelector('.soc-end').textContent =
                                    eIn.value ? eIn.value + '%' : '–';
                            }
                            // Ladetyp-Badge direkt in der Karte aktualisieren
                            const ctIn = form.querySelector('[name="charge_type"]');
                            if (ctIn && item) {
                                const tb = item.querySelector('.type-badge');
                                if (tb) {
                                    tb.textContent = ctIn.value.toUpperCase() + ' ✎';
                                    tb.className = 'badge type-badge ' +
                                        (ctIn.value === 'dc' ? 'text-bg-warning' : 'text-bg-success');
                                }
                            }
                            // "Aenderung zuruecksetzen": Warnung + Button entfernen
                            if (form.action.includes('reset_changed') && item) {
                                item.querySelectorAll('.changed-warning').forEach(el => el.remove());
                            }
                        } else {
                            toast(data.message || data.status || 'Unbekannter Fehler', 'error');
                        }
                    } catch (err) {
                        toast('Verbindungsfehler: ' + err, 'error');
                    } finally {
                        if (btn) {
                            btn.disabled = false;
                            btn.innerHTML = oldHtml;
                        }
                    }
                });
            });
        })();

// Sammel-Upload: sammelt die Werte aller Karten, die ein
        // Upload-Formular mit ausgefuellter kWh und Preis haben, und
        // sendet alles gebuendelt an /upload_all. Karten ohne Preiseingabe
        // (auch ausgeblendete Seiten) werden uebersprungen.
        (function () {
            const btn = document.getElementById('uploadAllBtn');
            if (!btn) return;
            btn.addEventListener('click', () => {
                const bulk = document.createElement('form');
                bulk.method = 'POST';
                bulk.action = '{{ url_for("upload_all") }}';
                let count = 0;
                document.querySelectorAll('#sessionGrid .session-item').forEach(item => {
                    const upForm = item.querySelector('form[action*="/upload"]');
                    if (!upForm) return;
                    const kwh = upForm.querySelector('[name="kwh"]');
                    const price = upForm.querySelector('[name="price"]');
                    if (!kwh || !price || !kwh.value || !price.value) return;
                    const sid = upForm.action.split('/session/')[1].split('/')[0];
                    const add = (name, value) => {
                        const i = document.createElement('input');
                        i.type = 'hidden'; i.name = name; i.value = value;
                        bulk.appendChild(i);
                    };
                    add('session_id', sid);
                    add('kwh', kwh.value);
                    add('price', price.value);
                    const st = upForm.querySelector('[name="stationname"]');
                    if (st) add('stationname', st.value);
                    const no = upForm.querySelector('[name="note"]');
                    if (no) add('note', no.value);
                    count++;
                });
                if (!count) {
                    alert('Keine Karte hat kWh und Preis ausgefüllt.');
                    return;
                }
                if (!confirm(count + ' Karte(n) nacheinander zu Spritmonitor übertragen?\n\nBereits uploadete/geänderte Karten erzeugen einen NEUEN Eintrag — alte Einträge auf Spritmonitor bitte manuell löschen.')) return;
                btn.disabled = true;
                btn.innerHTML = '<span class="spinner-border spinner-border-sm"></span> Übertrage…';
                document.body.appendChild(bulk);
                bulk.submit();
            });
        })();

// Bearbeitungsmodus: der Stift neben dem Status-Badge klappt die
        // Wert-Felder (Ladetyp, SOC, km) pro Karte ein/aus — standardmaessig
        // versteckt, um Platz zu sparen.
        (function () {
            document.addEventListener('click', ev => {
                const btn = ev.target.closest('.btn-edit');
                if (!btn) return;
                const item = btn.closest('.session-item');
                const section = item && item.querySelector('.edit-section');
                if (!section) return;
                const hidden = section.classList.toggle('d-none');
                btn.setAttribute('aria-expanded', String(!hidden));
                btn.innerHTML = hidden ? '<i class="bi bi-pencil"></i>' : '<i class="bi bi-x-lg"></i>';
                btn.title = hidden ? 'Werte bearbeiten (Ladetyp, SOC, km)' : 'Schliessen';
                if (!hidden) section.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
            });
        })();

// Dark Mode Toggle mit localStorage
        const html = document.documentElement;
        const toggle = document.getElementById('themeToggle');
        const saved = localStorage.getItem('theme');
        if (saved) { html.setAttribute('data-bs-theme', saved); }
        updateIcon();

        toggle.addEventListener('click', () => {
            const current = html.getAttribute('data-bs-theme');
            const next = current === 'dark' ? 'light' : 'dark';
            html.setAttribute('data-bs-theme', next);
            localStorage.setItem('theme', next);
            updateIcon();
            // Charts neu faerben
            recolorChart(window.kwhChart);
            recolorChart(window.statusChart);
            recolorChart(window.typeChart);
            recolorChart(window.kmChart);
            recolorChart(window.durChart);
            recolorChart(window.powerChart);
        });

        function updateIcon() {
            const isDark = html.getAttribute('data-bs-theme') === 'dark';
            toggle.className = isDark ? 'bi bi-sun-fill theme-toggle fs-5' : 'bi bi-moon-stars-fill theme-toggle fs-5';
            toggle.title = isDark ? 'Light Mode' : 'Dark Mode';
        }

        // "Heute"-Button: setzt Start auf 00:00 und Ende auf jetzt
        document.getElementById('todayBtn').addEventListener('click', () => {
            const now = new Date();
            const pad = n => String(n).padStart(2, '0');
            const today = `${now.getFullYear()}-${pad(now.getMonth()+1)}-${pad(now.getDate())}`;
            document.getElementById('start').value = `${today}T00:00`;
            document.getElementById('end').value = `${today}T${pad(now.getHours())}:${pad(now.getMinutes())}`;
        });

        // Chart-Helfer (Dark-Mode-faehig) — fuer alle Charts, auch ohne Sessions
        const isDark = () => html.getAttribute('data-bs-theme') === 'dark';
        const gridColor = () => isDark() ? 'rgba(148,163,184,.15)' : 'rgba(0,0,0,.08)';
        const textColor = () => isDark() ? '#e2e8f0' : '#334155';

        // Farben eines Charts neu setzen und neu zeichnen — noetig beim
        // Theme-Wechsel, weil die Optionen nur bei Erstellung ausgewertet
        // werden und chart.update() sie nicht selbst neu berechnet.
        function recolorChart(chart) {
            if (!chart) return;
            const g = gridColor(), t = textColor();
            Object.values(chart.options.scales || {}).forEach(scale => {
                if (scale.grid) scale.grid.color = g;
                if (scale.ticks) scale.ticks.color = t;
            });
            const legend = chart.options.plugins && chart.options.plugins.legend;
            if (legend && legend.labels) legend.labels.color = t;
            chart.update();
        }

        // Charts (Chart.js) — nur wenn Sessions vorhanden
        {% if sessions %}

        // kWh pro Session (letzte 14, aelteste zuerst) — enthaelt zusaetzlich
        // Dauer/Leistung fuer den Scatter-Chart "Ladeleistung vs. Dauer"
        const recent = [
            {% for s in sessions[-14:] | reverse %}
            {
                start_time: "{{ s.start_time }}",
                kwh: {{ s.kwh if s.kwh is not none else 0 }},
                duration_minutes: {{ s.get('duration_minutes') if s.get('duration_minutes') is not none else 'null' }},
                avg_power_kw: {{ s.get('avg_power_kw') if s.get('avg_power_kw') is not none else 'null' }},
                max_power_kw: {{ s.get('max_power_kw') if s.get('max_power_kw') is not none else 'null' }},
                type: "{{ s.get('charge_type') if s.get('charge_type') else '' }}"
            },
            {% endfor %}
        ];
        // Alle Sessions fuer die Top-5-Karte (Anbieter-/Jahres-Filter)
        const top5Data = [
            {% for s in sessions %}
            {
                ts: "{{ s.start_time }}",
                station: {{ (s.stationname or '')|tojson }},
                kwh: {{ s.kwh or 0 }},
                cost: {{ s.total_cost or 0 }},
                dur: {{ (s.duration_minutes or 0)|round|int }}
            },
            {% endfor %}
        ];

        // Anbieter-Dropdown mit allen vorkommenden Anbiern befuellen
        (function () {
            const sel = document.getElementById('topProviderFilter');
            if (!sel) return;
            const stations = [...new Set(top5Data.map(s => s.station).filter(Boolean))].sort((a, b) => a.localeCompare(b, 'de'));
            stations.forEach(name => {
                const opt = document.createElement('option');
                opt.value = name.toLowerCase();
                opt.textContent = name;
                sel.appendChild(opt);
            });
        })();

        // Top 5 Anbieter nach Anzahl Ladungen (nach Jahr gefiltert)
        function renderTop5() {
            const prov = document.getElementById('topProviderFilter').value;
            const year = document.getElementById('topYearFilter').value;
            const filtered = top5Data.filter(s =>
                (prov === 'all' || (s.station || '').toLowerCase() === prov) &&
                (year === 'all' || new Date(s.ts).getFullYear() === parseInt(year, 10)));
            // pro Anbieter gruppieren und zaehlen
            const groups = new Map();
            filtered.forEach(s => {
                const key = (s.station || '').toLowerCase() || '–';
                if (!groups.has(key)) groups.set(key, { name: s.station || '–', count: 0, kwh: 0, cost: 0 });
                const g = groups.get(key);
                g.count += 1;
                g.kwh += s.kwh;
                g.cost += s.cost;
            });
            let rows = [...groups.values()].sort((a, b) => b.count - a.count).slice(0, 5);
            const body = document.getElementById('top5Body');
            if (!body) return;
            if (!rows.length) {
                body.innerHTML = '<tr><td colspan="4" class="text-body-secondary">Keine Ladungen fuer diese Auswahl</td></tr>';
                return;
            }
            body.innerHTML = rows.map(g => {
                const price = g.cost ? g.cost.toFixed(2).replace('.', ',') + ' €' : '–';
                return '<tr><td>' + g.name + '</td>' +
                       '<td class="text-end">' + g.count + '</td>' +
                       '<td class="text-end">' + g.kwh.toFixed(1) + '</td>' +
                       '<td class="text-end">' + price + '</td></tr>';
            }).join('');
        }
        renderTop5();

        const labels = recent.map(s => {
            const d = new Date(s.start_time);
            return d.toLocaleDateString('de-DE', {day: '2-digit', month: '2-digit'});
        });
        const kwhData = recent.map(s => s.kwh);
        // Durchschnitt ueber ALLE Sessions (wie KPI "Ø kWh / Session")
        const kwhAvg = {% if total_sessions > 0 %}{{ (total_kwh / total_sessions) | round(2) }}{% else %}0{% endif %};

        window.kwhChart = new Chart(document.getElementById('kwhChart'), {
            type: 'bar',
            data: {
                labels: labels,
                datasets: [{
                    label: 'kWh',
                    data: kwhData,
                    backgroundColor: 'rgba(99, 102, 241, .75)',
                    borderRadius: 6,
                    maxBarThickness: 40
                }, {
                    type: 'line',
                    label: 'Ø kWh',
                    data: kwhData.map(() => kwhAvg),
                    borderColor: '#10b981',
                    borderWidth: 2,
                    borderDash: [6, 4],
                    pointRadius: 0,
                    fill: false
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { display: false } },
                scales: {
                    x: { grid: { color: gridColor() }, ticks: { color: textColor() } },
                    y: { grid: { color: gridColor() }, ticks: { color: textColor() }, beginAtZero: true }
                }
            }
        });

        // Ladedauer pro Session (letzte 14, aelteste zuerst) — filterbar
        // nach Ladetyp uebers Dropdown; Balken farblich nach Typ:
        // gruen = AC, orange = DC (Farbschema wie ueberall in der GUI)
        const durSessions = [
            {% for s in sessions[-14:] | reverse %}
            {
                dur: {{ s.duration_minutes if s.duration_minutes is not none else 0 }},
                type: "{{ s.charge_type if s.charge_type is defined and s.charge_type else '' }}",
                ts: "{{ s.start_time }}"
            },
            {% endfor %}
        ];
        function fmtDur(min) {
            const h = Math.floor(min / 60);
            const m = Math.round(min % 60);
            return h > 0 ? `${h} h ${m} min` : `${m} min`;
        }
        window.durChart = new Chart(document.getElementById('durChart'), {
            type: 'bar',
            data: {
                labels: [],
                datasets: [{
                    label: 'Dauer',
                    data: [],
                    backgroundColor: 'rgba(14, 165, 233, .75)',
                    borderRadius: 6,
                    maxBarThickness: 40
                }, {
                    type: 'line',
                    label: 'Ø Dauer',
                    data: [],
                    borderColor: '#10b981',
                    borderWidth: 2,
                    borderDash: [6, 4],
                    pointRadius: 0,
                    fill: false
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false },
                    tooltip: {
                        callbacks: {
                            label: (ctx) =>
                                ctx.datasetIndex === 0
                                    ? `Dauer: ${fmtDur(ctx.parsed.y)}`
                                    : `Ø Dauer: ${fmtDur(ctx.parsed.y)}`
                        }
                    }
                },
                scales: {
                    x: { grid: { color: gridColor() }, ticks: { color: textColor() } },
                    y: {
                        grid: { color: gridColor() },
                        ticks: { color: textColor(), callback: (v) => fmtDur(v) },
                        beginAtZero: true
                    }
                }
            }
        });
        function updateDurChart() {
            const type = document.getElementById('durTypeFilter').value;
            const visible = (type === 'all')
                ? durSessions
                : durSessions.filter(s => s.type === type);
            const durData = visible.map(s => s.dur);
            const avg = durData.length
                ? durData.reduce((a, b) => a + b, 0) / durData.length
                : 0;
            window.durChart.data.labels = visible.map(s => {
                const d = new Date(s.ts);
                return isNaN(d)
                    ? s.ts
                    : d.toLocaleDateString('de-DE', { day: '2-digit', month: '2-digit' });
            });
            window.durChart.data.datasets[0].data = durData;
            // Balken nach Ladetyp faerben: gruen = AC, orange = DC
            window.durChart.data.datasets[0].backgroundColor = visible.map(s =>
                s.type === 'dc' ? 'rgba(249, 115, 22, .75)' : 'rgba(16, 185, 129, .75)');
            window.durChart.data.datasets[1].data = durData.map(() => avg);
            window.durChart.update();
        }
        updateDurChart();

        // Ladeleistung vs. Dauer (Scatter, letzte 14) — Leistung
        // bevorzugt avg_power_kw, sonst max_power_kw, sonst aus kWh/Dauer;
        // Punkte nach Ladetyp gefaerbt (gruen = AC, orange = DC)
        const scatterData = recent
            .filter(s => s.duration_minutes)
            .map(s => {
                let p = s.avg_power_kw || s.max_power_kw || 0;
                if (!p && s.kwh) p = s.kwh / (s.duration_minutes / 60);
                return { x: s.duration_minutes, y: Math.round(p * 10) / 10, d: s.start_time, type: s.type };
            })
            .filter(p => p.y > 0);
        window.powerChart = new Chart(document.getElementById('powerChart'), {
            type: 'scatter',
            data: {
                datasets: [{
                    label: 'Ladevorgaenge',
                    data: scatterData,
                    backgroundColor: scatterData.map(p =>
                        p.type === 'dc' ? 'rgba(249, 115, 22, .75)' : 'rgba(16, 185, 129, .75)'),
                    pointRadius: 6,
                    pointHoverRadius: 8
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false },
                    tooltip: {
                        callbacks: {
                            label: (ctx) => {
                                const p = ctx.raw;
                                const d = new Date(p.d);
                                return `${d.toLocaleDateString('de-DE')}: ${fmtDur(p.x)}, Ø ${p.y.toFixed(1)} kW`;
                            }
                        }
                    }
                },
                scales: {
                    x: {
                        grid: { color: gridColor() },
                        ticks: { color: textColor(), callback: (v) => fmtDur(v) },
                        title: { display: true, text: 'Dauer', color: textColor() }
                    },
                    y: {
                        grid: { color: gridColor() },
                        ticks: { color: textColor(), callback: (v) => v + ' kW' },
                        title: { display: true, text: 'Leistung', color: textColor() },
                        beginAtZero: true
                    }
                }
            }
        });

        // Status-Verteilung (Donut) — Farben/Farben namesbasiert, nicht positional
        const statusCounts = {};
        {% for s in sessions %}statusCounts["{{ s.status }}"] = (statusCounts["{{ s.status }}"] || 0) + 1;{% endfor %}
        const statusLabels = {pending: 'nicht gesendet', cost_set: 'nicht gesendet', uploaded: 'uploaded', missing: 'fehlende Daten', error: 'Fehler'};
        const statusColors = {pending: '#0ea5e9', cost_set: '#0ea5e9', uploaded: '#10b981', missing: '#f59e0b', error: '#ef4444'};
        const chartStatusKeys = Object.keys(statusCounts);
        window.statusChart = new Chart(document.getElementById('statusChart'), {
            type: 'doughnut',
            data: {
                labels: chartStatusKeys.map(k => statusLabels[k] || k),
                datasets: [{
                    data: Object.values(statusCounts),
                    backgroundColor: chartStatusKeys.map(k => statusColors[k] || '#6b7280'),
                    borderWidth: 0
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                cutout: '65%',
                plugins: { legend: { position: 'bottom', labels: { color: textColor() } } }
            }
        });

        // Ladeverteilung AC/DC (Donut) — gleiches Farbschema wie ueberall:
        // gruen = AC, orange = DC
        const typeCounts = { ac: 0, dc: 0 };
        {% for s in sessions %}
        {% if s.charge_type in ('ac', 'dc') %}typeCounts["{{ s.charge_type }}"] += 1;{% endif %}
        {% endfor %}
        window.typeChart = new Chart(document.getElementById('typeChart'), {
            type: 'doughnut',
            data: {
                labels: ['AC', 'DC'],
                datasets: [{
                    data: [typeCounts.ac, typeCounts.dc],
                    backgroundColor: ['rgba(16, 185, 129, .85)', 'rgba(249, 115, 22, .85)'],
                    borderWidth: 0
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                cutout: '65%',
                plugins: {
                    legend: { position: 'bottom', labels: { color: textColor() } },
                    tooltip: {
                        callbacks: {
                            label: (ctx) => {
                                const total = ctx.dataset.data.reduce((a, b) => a + b, 0);
                                const pct = total ? Math.round(ctx.parsed / total * 100) : 0;
                                return `${ctx.label}: ${ctx.parsed} Ladung(en) (${pct} %)`;
                            }
                        }
                    }
                }
            }
        });

        // Kosten-KPI nach Jahr filtern
        const allSessions = [
            {% for s in sessions %}
            { start_time: "{{ s.start_time }}", total_cost: {{ s.total_cost if s.total_cost else 0 }} },
            {% endfor %}
        ];
        function updateCostKPI() {
            const sel = document.getElementById('costYearFilter');
            const year = sel.value;
            let sum = 0;
            allSessions.forEach(s => {
                if (year === 'all') {
                    sum += s.total_cost;
                } else {
                    const d = new Date(s.start_time);
                    if (d.getFullYear() === parseInt(year)) {
                        sum += s.total_cost;
                    }
                }
            });
            document.getElementById('costKPIValue').textContent = sum.toFixed(2) + ' €';
        }
        {% endif %}

        // km-Chart: gefahrene km seit Kauf (Basis: KM_BASE_VALUE),
        // filterbar per Dropdown Gesamt/Jahr — nur Jahre mit Werten
        {% if km_points %}
        const kmPoints = [
            {% for p in km_points %}
            { ts: "{{ p.ts }}", odo: {{ p.odo }} },
            {% endfor %}
        ];
        const kmBase = {{ km_base_value }};
        let kmVisible = kmPoints;
        window.kmChart = new Chart(document.getElementById('kmChart'), {
            type: 'line',
            data: {
                labels: [],
                datasets: [{
                    label: 'km seit Kauf',
                    data: [],
                    borderColor: '#6366f1',
                    backgroundColor: 'rgba(99, 102, 241, .15)',
                    fill: true,
                    tension: 0.4,
                    cubicInterpolationMode: 'monotone',
                    pointRadius: 4,
                    pointBackgroundColor: '#6366f1'
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false },
                    tooltip: {
                        callbacks: {
                            label: (ctx) => {
                                const p = kmVisible[ctx.dataIndex];
                                const odo = p ? Math.round(p.odo).toLocaleString('de-DE') : '—';
                                return `${ctx.parsed.y.toLocaleString('de-DE')} km gefahren (Tacho: ${odo} km)`;
                            }
                        }
                    }
                },
                scales: {
                    x: { grid: { color: gridColor() }, ticks: { color: textColor() } },
                    y: {
                        grid: { color: gridColor() },
                        ticks: { color: textColor(), callback: (v) => Number(v).toLocaleString('de-DE') + ' km' },
                        beginAtZero: true
                    }
                }
            }
        });
        function updateKmChart() {
            const year = document.getElementById('kmYearFilter').value;
            kmVisible = (year === 'all')
                ? kmPoints
                : kmPoints.filter(p => new Date(p.ts).getFullYear() === parseInt(year, 10));
            window.kmChart.data.labels = kmVisible.map(p => {
                const d = new Date(p.ts);
                return year === 'all'
                    ? d.toLocaleDateString('de-DE', { day: '2-digit', month: '2-digit', year: '2-digit' })
                    : d.toLocaleDateString('de-DE', { day: '2-digit', month: '2-digit' });
            });
            window.kmChart.data.datasets[0].data = kmVisible.map(p =>
                Math.round((p.odo - kmBase) * 10) / 10);
            window.kmChart.update();
        }
        updateKmChart();
        {% endif %}

        // KennzeichenCSS rendern (wenn Library geladen)
        window.addEventListener('load', () => {
            if (window.KennzeichenCSS && typeof window.KennzeichenCSS.init === 'function') {
                window.KennzeichenCSS.init();
            }
        });

// Gefahrene km pro Ladung (Feature-Freigabe 24.12.2026)
        const KM_PER_CHARGE = {{ km_per_charge|tojson }};
        (function () {
            if (!KM_PER_CHARGE || !KM_PER_CHARGE.per || !KM_PER_CHARGE.per.length) return;
            const el = document.getElementById('kmChargeChart');
            if (el && window.Chart) {
                const per = KM_PER_CHARGE.per.slice(-24);
                new Chart(el, {
                    type: 'bar',
                    data: { labels: per.map(p => p.date),
                            datasets: [{ label: 'km', data: per.map(p => p.km), backgroundColor: '#818cf8' }] },
                    options: { responsive: true, maintainAspectRatio: false,
                               plugins: { legend: { display: false } },
                               scales: { y: { beginAtZero: true } } }
                });
            }
            window.updateKmChargeStats = function () {
                const y = document.getElementById('kmChargeYearFilter').value;
                const val = document.getElementById('kmChargeYearVal');
                const lab = document.getElementById('kmChargeYearLabel');
                if (y === 'all') { val.textContent = KM_PER_CHARGE.total + ' km'; lab.textContent = 'alle Jahre'; }
                else { val.textContent = (KM_PER_CHARGE.by_year[y] || 0) + ' km'; lab.textContent = 'Jahr ' + y; }
            };
            updateKmChargeStats();
        })();

// Bild-Fallback ohne Inline-Event-Handler (CSP-Haertung)
document.querySelectorAll('img[data-fallback]').forEach(function (img) {
    img.addEventListener('error', function () {
        img.onerror = null;
        img.src = img.getAttribute('data-fallback');
    }, { once: true });
});


// Event-Verdrahtung der Filter/Buttons (CSP-Haertung, ersetzt Inline-Handler)
(function () {
    function on(id, fn) {
        var el = document.getElementById(id);
        if (el) el.addEventListener('change', fn);
    }
    on('durTypeFilter', function () { window.updateDurChart && window.updateDurChart(); });
    on('topProviderFilter', function () { window.renderTop5 && window.renderTop5(); });
    on('topYearFilter', function () { window.renderTop5 && window.renderTop5(); });
    on('kmYearFilter', function () { window.updateKmChart && window.updateKmChart(); });
    on('costYearFilter', function () { window.updateCostKPI && window.updateCostKPI(); });
    on('kmChargeYearFilter', function () { window.updateKmChargeStats && window.updateKmChargeStats(); });
    document.querySelectorAll('form[data-confirm]').forEach(function (form) {
        form.addEventListener('submit', function (ev) {
            if (!window.confirm(form.getAttribute('data-confirm'))) ev.preventDefault();
        });
    });
})();
