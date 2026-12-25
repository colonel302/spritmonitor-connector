        // Stift-Button am Fahrzeugfoto: direktes Austauschen per Dateidialog
        // (Auftrag 25.12.); laeuft auch ohne Sessions. Ohne JS greift der
        // Link auf /settings#foto.
        (function () {
            const btn = document.getElementById('vehiclePhotoEdit');
            const input = document.getElementById('vehiclePhotoInput');
            if (!btn || !input) return;
            btn.addEventListener('click', (ev) => {
                ev.preventDefault();
                input.click();
            });
            input.addEventListener('change', async () => {
                const f = input.files && input.files[0];
                if (!f) return;
                const csrf = (document.querySelector('meta[name="csrf-token"]') || {}).content || '';
                const fd = new FormData();
                fd.append('photo', f);
                fd.append('_csrf', csrf);
                try {
                    const r = await fetch('{{ url_for("settings_photo") }}', {
                        method: 'POST',
                        body: fd,
                        headers: { 'X-CSRF-Token': csrf },
                    });
                    if (r.ok || r.redirected) {
                        location.reload();
                    } else {
                        location.href = '{{ url_for("settings_page") }}#foto';
                    }
                } catch (e) {
                    location.href = '{{ url_for("settings_page") }}#foto';
                }
            });
        })();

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

        // --- Eine exakte Palette (Auftrag 25.12.): vier Farben mit
        // identischen Tokens fuer ALLE Charts und ALLE Themes — keine
        // Hue-Drifts zwischen Charts. Verlauf: hell -> basis -> dunkel.
        const PAL = {
            green:  { base: '#10b981', light: '#6ee7b7', dark: '#047857' },
            blue:   { base: '#0ea5e9', light: '#7dd3fc', dark: '#0369a1' },
            purple: { base: '#6366f1', light: '#a5b4fc', dark: '#4338ca' },
            orange: { base: '#f97316', light: '#fdba74', dark: '#c2410c' }
        };
        function parseColor(c) {
            if (!c || typeof c !== 'string') return null;
            if (c.startsWith('#')) {
                let h = c.slice(1);
                if (h.length === 3) h = h.split('').map(x => x + x).join('');
                const n = parseInt(h, 16);
                return [(n >> 16) & 255, (n >> 8) & 255, n & 255, 1];
            }
            const m = c.match(/rgba?\(([^)]+)\)/);
            if (m) {
                const q = m[1].split(',').map(parseFloat);
                return [q[0], q[1], q[2], q.length > 3 ? q[3] : 1];
            }
            return null;
        }
        // mischt eine Farbe Richtung Weiss (fuer Hover: Flaechen werden greller)
        function brighten(c, f) {
            const p = parseColor(c);
            if (!p) return c;
            const k = f == null ? .35 : f;
            const mix = (v) => Math.round(v + (255 - v) * k);
            return `rgb(${mix(p[0])}, ${mix(p[1])}, ${mix(p[2])})`;
        }
        function haloFor(c, alpha) {
            const p = parseColor(c);
            const rgb = p ? `${p[0] | 0}, ${p[1] | 0}, ${p[2] | 0}` : '129, 140, 248';
            return `rgba(${rgb}, ${alpha == null ? .55 : alpha})`;
        }
        // neonBase traegt jetzt einen Palette-Key ('green'/'blue'/'purple'/'orange')
        function baseOf(ds, ctx) {
            let b = ds && ds.neonBase;
            if (Array.isArray(b)) b = b[ctx ? ctx.dataIndex : 0];
            return PAL[b] ? b : 'purple';
        }
        // Balken: flache Paletten-Farbe (keine Verlaeufe/Schattenkanten)
        function barGradient(ctx) {
            return PAL[baseOf(ctx.dataset, ctx)].base;
        }
        // Punkte: flache Paletten-Farbe
        function pointGradient(ctx) {
            return PAL[baseOf(ctx.dataset, ctx)].base;
        }
        // Donut-Arcs: flache Paletten-Farbe
        function ringGradient(ctx, pal) {
            return pal.base;
        }

        // Neon-Text-Effekt pro Diagramm-Element (Ref: CodePen qEaXVPo,
        // Barmajli — dreifaches drop-shadow-Rezept), NUR im Neon-Theme,
        // in der Farbe des jeweiligen Elements; Achsen/Legende bleiben sauber
        const neonHaloPlugin = {
            id: 'neonHalo',
            afterDatasetsDraw(chart) {
                if (document.documentElement.getAttribute('data-ui-theme') !== 'neon') return;
                const ctx = chart.ctx;
                // Basis-Rezept (straffer als 30px-Rand: naeher + saettigter,
                // damit auf dem dunklen Panel kein blauer Rand um die Donuts
                // entsteht) + Hover-Rezept (Neon-Text-Hover aus dem Pen:
                // Glow wird auf dem aktiven Element staerker)
                const BASE = [[6, 1], [20, .55]];
                const HOVER = [[10, 1], [28, .7], [48, .35]];
                const paint = (el, ds, i, layers) => {
                    const pal = PAL[baseOf(ds, { dataIndex: i })];
                    if (!pal || typeof el.draw !== 'function') return;
                    for (const [blur, a] of layers) {
                        ctx.save();
                        ctx.shadowBlur = blur;
                        ctx.shadowColor = haloFor(pal.base, a);
                        el.draw(ctx);
                        ctx.restore();
                    }
                };
                chart.data.datasets.forEach((ds, di) => {
                    const meta = chart.getDatasetMeta(di);
                    if (meta.hidden || !meta.data) return;
                    meta.data.forEach((el, i) => paint(el, ds, i, BASE));
                });
                const actives = chart.getActiveElements ? chart.getActiveElements() : [];
                actives.forEach((a) => {
                    const ds = chart.data.datasets[a.datasetIndex];
                    const meta = chart.getDatasetMeta(a.datasetIndex);
                    if (ds && meta && meta.data[a.index]) paint(meta.data[a.index], ds, a.index, HOVER);
                });
            }
        };
        Chart.register(neonHaloPlugin);

        window.kwhChart = new Chart(document.getElementById('kwhChart'), {
            type: 'bar',
            data: {
                labels: labels,
                datasets: [{
                    label: 'kWh',
                    data: kwhData,
                    neonBase: 'purple',
                    backgroundColor: barGradient,
                    hoverBackgroundColor: (ctx) => brighten(PAL[baseOf(ctx.dataset, ctx)].base),
                    borderRadius: 6,
                    maxBarThickness: 40
                }, {
                    type: 'line',
                    label: 'Ø kWh',
                    data: kwhData.map(() => kwhAvg),
                    neonBase: 'green',
                    borderColor: PAL.green.base,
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
                    neonBase: 'green',
                    backgroundColor: barGradient,
                    hoverBackgroundColor: (ctx) => brighten(PAL[baseOf(ctx.dataset, ctx)].base),
                    borderRadius: 6,
                    maxBarThickness: 40
                }, {
                    type: 'line',
                    label: 'Ø Dauer',
                    data: [],
                    neonBase: 'green',
                    borderColor: PAL.green.base,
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
            window.durChart.data.datasets[0].neonBase = visible.map(s =>
                s.type === 'dc' ? 'orange' : 'green');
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
                    neonBase: scatterData.map(p =>
                        p.type === 'dc' ? 'orange' : 'green'),
                    backgroundColor: pointGradient,
                    hoverBackgroundColor: (ctx) => brighten(PAL[baseOf(ctx.dataset, ctx)].base),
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

        // Status-Verteilung (Donut) — gleiche Anzeige-Labels werden
        // zusammengefasst (pending + cost_set => "nicht gesendet"), damit die
        // Legende eine Zeile hat und beide Donuts gleich groß bleiben
        const statusCounts = {};
        {% for s in sessions %}statusCounts["{{ s.status }}"] = (statusCounts["{{ s.status }}"] || 0) + 1;{% endfor %}
        const statusLabels = {pending: 'nicht gesendet', cost_set: 'nicht gesendet', uploaded: 'uploaded', missing: 'fehlende Daten', error: 'Fehler'};
        const mergedStatus = {};
        for (const [sk, sv] of Object.entries(statusCounts)) {
            const g = statusLabels[sk] || sk;
            mergedStatus[g] = (mergedStatus[g] || 0) + sv;
        }
        const chartStatusKeys = Object.keys(mergedStatus);
        window.statusChart = new Chart(document.getElementById('statusChart'), {
            type: 'doughnut',
            data: {
                labels: chartStatusKeys,
                datasets: [{
                    data: Object.values(mergedStatus),
                    neonBase: chartStatusKeys.map((_, i) => statusPalKey(i)),
                    backgroundColor: statusGradient,
                    hoverBackgroundColor: (ctx) => brighten(PAL[statusPalKey(ctx.dataIndex)].base),
                    borderWidth: 2,
                    borderColor: 'transparent',
                    borderRadius: 8,
                    spacing: 3,
                    hoverOffset: 8
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                cutout: '65%',
                layout: { padding: { top: 26, left: 26, right: 26, bottom: 6 } },
                plugins: { legend: { position: 'bottom', labels: { color: textColor() } } }
            }
        });

        // Ladeverteilung AC/DC (Donut) — gleiches Farbschema wie ueberall:
        // gruen = AC, orange = DC
        const typeCounts = { ac: 0, dc: 0 };
        {% for s in sessions %}
        {% if s.charge_type in ('ac', 'dc') %}typeCounts["{{ s.charge_type }}"] += 1;{% endif %}
        {% endfor %}

        function donutGradient(ctx) {
            return ringGradient(ctx, PAL[ctx.dataIndex === 0 ? 'green' : 'orange']);
        }
        function statusPalKey(i) {
            const key = chartStatusKeys[i];
            const map = { 'nicht gesendet': 'blue', 'uploaded': 'green', 'fehlende Daten': 'orange', 'Fehler': 'purple' };
            return map[key] || 'blue';
        }
        function statusGradient(ctx) {
            return ringGradient(ctx, PAL[statusPalKey(ctx.dataIndex)]);
        }

        window.typeChart = new Chart(document.getElementById('typeChart'), {
            type: 'doughnut',
            data: {
                labels: ['AC', 'DC'],
                datasets: [{
                    data: [typeCounts.ac, typeCounts.dc],
                    neonBase: ['green', 'orange'],
                    backgroundColor: donutGradient,
                    hoverBackgroundColor: (ctx) => brighten(PAL[ctx.dataIndex === 0 ? 'green' : 'orange'].base),
                    borderWidth: 2,
                    borderColor: 'transparent',
                    borderRadius: 8,
                    spacing: 3,
                    hoverOffset: 8
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                cutout: '65%',
                layout: { padding: { top: 26, left: 26, right: 26, bottom: 6 } },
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
                    borderColor: PAL.purple.base,
                    backgroundColor: 'rgba(99, 102, 241, .15)',
                    fill: true,
                    tension: 0.4,
                    cubicInterpolationMode: 'monotone',
                    pointRadius: 4,
                    neonBase: 'purple',
                    pointBackgroundColor: pointGradient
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
                            datasets: [{ label: 'km', data: per.map(p => p.km), backgroundColor: PAL.purple.base,
                                         hoverBackgroundColor: () => brighten(PAL.purple.base) }] },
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

// Kennzahlen pro 100 km: Jahresfilter aktualisiert Werte + Basiszeilen
(function () {
    const METRICS = {{ metrics|tojson }};
    function deNum(x, dec) {
        const s = Number(x).toFixed(dec);
        const parts = s.split('.');
        return parts[0].replace(/\B(?=(\d{3})+(?!\d))/g, '.') + (parts[1] ? ',' + parts[1] : '');
    }
    function updateMetrics() {
        const sel = document.getElementById('metricsYearFilter');
        if (!sel || !METRICS) return;
        const m = METRICS[sel.value] || METRICS['all'];
        if (!m) return;
        const set = (id, txt) => { const el = document.getElementById(id); if (el) el.textContent = txt; };
        const d = m.d || {};
        set('m-verbrauch', d.verbrauch); set('m-co2', d.co2); set('m-kosten', d.kosten);
        set('m-verbrauch-base', d.verbrauch_base); set('m-co2-base', d.co2_base);
        set('m-kosten-base', d.kosten_base);
    }
    const ms = document.getElementById('metricsYearFilter');
    if (ms) ms.addEventListener('change', updateMetrics);
})();
