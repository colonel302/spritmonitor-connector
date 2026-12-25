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
                    neonBase: 'rgba(99, 102, 241, .85)',
                    backgroundColor: barGradient,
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
                    neonBase: 'rgba(14, 165, 233, .75)',
                    backgroundColor: barGradient,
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
            window.durChart.data.datasets[0].neonBase = visible.map(s =>
                s.type === 'dc' ? 'rgba(249, 115, 22, .85)' : 'rgba(16, 185, 129, .85)');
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
                        p.type === 'dc' ? 'rgba(249, 115, 22, .85)' : 'rgba(16, 185, 129, .85)'),
                    backgroundColor: pointGradient,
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
                    backgroundColor: statusGradient,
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
                plugins: { legend: { position: 'bottom', labels: { color: textColor() } } }
            }
        });
        window.statusChart.$neonHues = chartStatusKeys.map(k => statusColors[k] || '#6366f1');

        // Ladeverteilung AC/DC (Donut) — gleiches Farbschema wie ueberall:
        // gruen = AC, orange = DC
        const typeCounts = { ac: 0, dc: 0 };
        {% for s in sessions %}
        {% if s.charge_type in ('ac', 'dc') %}typeCounts["{{ s.charge_type }}"] += 1;{% endif %}
        {% endfor %}

        // --- Einheits-Design Neon (Auftrag 25.12.): EIN Verlaufs-Rezept
        // (innen heller -> aussen dunkler) fuer Donuts (radial), Balken
        // (vertical) und Punkte (radial); EIN Halo-Mechanismus: dieser
        // Plugin-Schatten mit einheitlicher Farbe fuer ALLE Charts.
        // Light-Theme: satte, flache Farben. Dark-Theme: Verlaufe ohne Halo.
        // Farb-Helfer + Einheits-Verlaeufe (hell innen -> dunkel aussen)
        function isLightTheme() {
            return document.documentElement.getAttribute('data-ui-theme') === 'light';
        }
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
        function mixWhite(c, f) {
            const p = parseColor(c); if (!p) return c;
            return `rgba(${Math.round(p[0] + (255 - p[0]) * f)}, ${Math.round(p[1] + (255 - p[1]) * f)}, ${Math.round(p[2] + (255 - p[2]) * f)}, ${p[3]})`;
        }
        function mixBlack(c, f) {
            const p = parseColor(c); if (!p) return c;
            return `rgba(${Math.round(p[0] * (1 - f))}, ${Math.round(p[1] * (1 - f))}, ${Math.round(p[2] * (1 - f))}, ${p[3]})`;
        }
        function baseOf(ds, ctx) {
            let b = ds && ds.neonBase;
            if (Array.isArray(b)) b = b[ctx.dataIndex];
            if (!b) b = (ds && typeof ds.borderColor === 'string') ? ds.borderColor : 'rgba(99, 102, 241, .85)';
            return b;
        }
        function barGradient(ctx) {
            const base = baseOf(ctx.dataset, ctx);
            if (isLightTheme()) return base;
            const ch = ctx.chart, a = ch.chartArea;
            if (!a) return base;
            const g = ch.ctx.createLinearGradient(0, a.top, 0, a.bottom);
            g.addColorStop(0, mixWhite(base, .55));
            g.addColorStop(1, mixBlack(base, .30));
            return g;
        }
        function pointGradient(ctx) {
            const base = baseOf(ctx.dataset, ctx);
            if (isLightTheme()) return base;
            const ch = ctx.chart;
            const meta = ch.getDatasetMeta(ctx.datasetIndex);
            const el = meta && meta.data ? meta.data[ctx.dataIndex] : null;
            const x = el ? el.x : NaN, y = el ? el.y : NaN;
            if (!Number.isFinite(x) || !Number.isFinite(y)) return base;
            const g = ch.ctx.createRadialGradient(x, y, 0, x, y, 9);
            g.addColorStop(0, mixWhite(base, .60));
            g.addColorStop(1, mixBlack(base, .25));
            return g;
        }

        // --- Neon-Palette (Auftrag 25.12.): genau vier Neon-Farben, jede
        // aus ihrem Chart: gruen + blau (Status-Verteilung), lila (kWh pro
        // Ladevorgang), orange (Ladeverteilung AC/DC). Ein Design fuer alle
        // Charts: jedes Element (Balken, Pointe, Bogen, avg-Linie) erhaelt
        // einen Halo in seiner eigenen Paletten-Farbe.
        const NEON = {
            green:  'rgba(16, 185, 129, .6)',
            blue:   'rgba(14, 165, 233, .6)',
            purple: 'rgba(99, 102, 241, .6)',
            orange: 'rgba(249, 115, 22, .6)'
        };
        function haloFor(c, alpha) {
            const p = parseColor(c);
            const rgb = p ? `${p[0] | 0}, ${p[1] | 0}, ${p[2] | 0}` : '129, 140, 248';
            return `rgba(${rgb}, ${alpha == null ? .6 : alpha})`;
        }
        const neonHaloPlugin = {
            id: 'neonHalo',
            afterDatasetsDraw(chart) {
                if (document.documentElement.getAttribute('data-ui-theme') !== 'neon') return;
                const ctx = chart.ctx;
                const baseType = chart.config.type;
                chart.data.datasets.forEach((ds, di) => {
                    const meta = chart.getDatasetMeta(di);
                    if (meta.hidden) return;
                    const dsType = ds.type || baseType;
                    const hueOf = i => {
                        let b = ds.neonBase;
                        if (Array.isArray(b)) b = b[i];
                        return b || ds.borderColor;
                    };
                    if (dsType === 'doughnut') {
                        const hues = chart.$neonHues || [];
                        meta.data.forEach((arc, i) => {
                            const h = hues[i] || hueOf(i);
                            if (!h) return;
                            const pr = arc.getProps(['x', 'y', 'startAngle', 'endAngle', 'innerRadius', 'outerRadius'], true);
                            ctx.save();
                            ctx.shadowBlur = 16;
                            ctx.shadowColor = haloFor(h, .6);
                            ctx.beginPath();
                            ctx.arc(pr.x, pr.y, (pr.innerRadius + pr.outerRadius) / 2, pr.startAngle, pr.endAngle);
                            ctx.lineWidth = Math.max(2, pr.outerRadius - pr.innerRadius);
                            ctx.strokeStyle = haloFor(h, .9);
                            ctx.stroke();
                            ctx.restore();
                        });
                    } else if (dsType === 'bar') {
                        meta.data.forEach((el, i) => {
                            const h = hueOf(i);
                            if (!h) return;
                            const pr = el.getProps(['x', 'y', 'base', 'width'], true);
                            if (!isFinite(pr.x) || !isFinite(pr.y)) return;
                            const top = Math.min(pr.y, pr.base), hgt = Math.abs(pr.base - pr.y);
                            ctx.save();
                            ctx.shadowBlur = 14;
                            ctx.shadowColor = haloFor(h, .6);
                            ctx.strokeStyle = haloFor(h, .8);
                            ctx.lineWidth = 1.5;
                            ctx.strokeRect(pr.x - pr.width / 2, top, pr.width, hgt);
                            ctx.restore();
                        });
                    } else {
                        meta.data.forEach((el, i) => {
                            const h = hueOf(i);
                            if (!h) return;
                            const pr = el.getProps(['x', 'y'], true);
                            if (!isFinite(pr.x)) return;
                            const r = (el.options && el.options.radius ? el.options.radius : 4) + 1;
                            ctx.save();
                            ctx.shadowBlur = 14;
                            ctx.shadowColor = haloFor(h, .6);
                            ctx.beginPath();
                            ctx.arc(pr.x, pr.y, r, 0, Math.PI * 2);
                            ctx.strokeStyle = haloFor(h, .8);
                            ctx.lineWidth = 2;
                            ctx.stroke();
                            ctx.restore();
                        });
                        if (ds.borderDash && typeof ds.borderColor === 'string' && meta.data.length > 1) {
                            ctx.save();
                            ctx.shadowBlur = 12;
                            ctx.shadowColor = haloFor(ds.borderColor, .5);
                            ctx.beginPath();
                            meta.data.forEach((pt, i) => {
                                const q = pt.getProps(['x', 'y'], true);
                                if (i === 0) ctx.moveTo(q.x, q.y); else ctx.lineTo(q.x, q.y);
                            });
                            ctx.strokeStyle = haloFor(ds.borderColor, .8);
                            ctx.lineWidth = ds.borderWidth || 2;
                            ctx.stroke();
                            ctx.restore();
                        }
                    }
                });
            }
        };
        Chart.register(neonHaloPlugin);

        // Einheitliche Neon-Optik fuer ALLE Donut-Arcs (Auftrag 25.12.):
        // radialer Verlauf (heller Kern -> Neon-Rand); der Glow selbst
        // kommt per CSS drop-shadow auf den Canvas (theme.css).
        function neonGradient(ctx, inner, outer) {
            const ch = ctx.chart;
            // Hell-Theme: satte, flache Farben — kein Leucht-Kern
            if (document.documentElement.getAttribute('data-ui-theme') === 'light') return outer;
            if (!ch.chartArea) return inner;
            const a = ch.chartArea;
            const cx = (a.left + a.right) / 2, cy = (a.top + a.bottom) / 2;
            const r = Math.min(a.right - a.left, a.bottom - a.top) / 2;
            const g = ch.ctx.createRadialGradient(cx, cy, r * 0.30, cx, cy, r * 1.05);
            g.addColorStop(0, inner);
            g.addColorStop(1, outer);
            return g;
        }
        function donutGradient(ctx) {
            return neonGradient(ctx,
                ctx.dataIndex === 0 ? 'rgba(200, 255, 228, 1)' : 'rgba(255, 220, 160, 1)',
                ctx.dataIndex === 0 ? 'rgba(0, 255, 157, .95)' : 'rgba(255, 149, 0, 1)');
        }
        function statusGradient(ctx) {
            const key = chartStatusKeys[ctx.dataIndex];
            const pairs = {
                pending:   ['rgba(186, 230, 253, 1)', 'rgba(14, 165, 233, 1)'],
                cost_set:  ['rgba(186, 230, 253, 1)', 'rgba(14, 165, 233, 1)'],
                uploaded:  ['rgba(209, 250, 229, 1)', 'rgba(16, 185, 129, 1)'],
                missing:   ['rgba(254, 243, 199, 1)', 'rgba(245, 158, 11, 1)'],
                error:     ['rgba(254, 202, 202, 1)', 'rgba(239, 68, 68, 1)']
            };
            const p = pairs[key] || ['rgba(229, 231, 235, 1)', 'rgba(107, 114, 128, 1)'];
            return neonGradient(ctx, p[0], p[1]);
        }

        window.typeChart = new Chart(document.getElementById('typeChart'), {
            type: 'doughnut',
            data: {
                labels: ['AC', 'DC'],
                datasets: [{
                    data: [typeCounts.ac, typeCounts.dc],
                    backgroundColor: donutGradient,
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
        window.typeChart.$neonHues = ['#10b981', '#f97316'];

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
                    neonBase: '#6366f1',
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

