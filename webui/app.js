const h = React.createElement;
const nav = ['Operations Centre', 'Asset Management', 'Condition Monitoring', 'Substation Digital Twin', 'Predictive Maintenance', 'Maintenance Management System', 'Alarm & Event Management', 'Engineering Reports', 'System Administration', 'Ask GridSentra'];
const iconPaths = ['M3 3H10V10H3Z M14 3H21V10H14Z M3 14H10V21H3Z M14 14H21V21H14Z', 'M2 7L12 2L22 7L12 12Z M2 12L12 17L22 12 M2 17L12 22L22 17', 'M2 12H6L9 4L14 20L17 12H22', 'M12 4L4 18H20Z M12 4V12 M4 18L12 12L20 18', 'M3 20V4 M3 20H22 M6 15L12 9L16 12L22 5', 'M4 20L16 8 M14 3L21 10 M3 5L19 21', 'M5 17H19L17 13V8A5 5 0 0 0 7 8V13Z M10 21H14', 'M5 2H15L20 7V22H5Z M8 11H17 M8 15H17 M8 18H14', 'M12 2V5 M12 19V22 M2 12H5 M19 12H22 M5 5L7 7 M17 17L19 19 M5 19L7 17 M17 7L19 5 M12 5A7 7 0 1 0 12 19A7 7 0 1 0 12 5', 'M3 5H21V17H10L5 21V17H3Z M7 10H17 M7 13H14'];
const icons = iconPaths.map(d => h('svg', { viewBox: '0 0 24 24', width: 22, height: 22, fill: 'none', stroke: 'currentColor', strokeWidth: 1.7, strokeLinecap: 'round', strokeLinejoin: 'round' }, h('path', { d })));
const api = async (url, opts) => { const r = await fetch(url, opts); if (!r.ok)
    throw Error(await r.text()); return r.json(); };
const fmt = (v) => v == null ? '—' : typeof v === 'number' ? (Number.isInteger(v) ? String(v) : v.toFixed(2)) : v;
const logo = () => h('svg', { viewBox: '0 0 48 54', width: 42 }, h('path', { d: 'M24 2L45 10V25Q45 43 24 52Q3 43 3 25V10Z', fill: 'none', stroke: 'white', strokeWidth: 2.5 }), h('path', { d: 'M27 7L12 30H24L20 46L37 21H25Z', fill: '#38bdf8' }));
const shapes = { turbine: 'M-29 -24L20 -12V12L-29 24Z M-29 -24L-8 0L-29 24 M-29 -12L-8 0L-29 12 M20 0H35', line: 'M-28 32L0 -35L28 32 M-21 15H21 M-15 0H15 M-8 -18H8 M-28 32L18 0 M28 32L-18 0', grid: 'M-28 32L0 -35L28 32 M-21 15H21 M-15 0H15 M-8 -18H8', solar: 'M-30 -18H30L24 18H-36Z M-32 0H27 M-10 -18L-15 18 M10 -18L5 18 M-5 18V27 M-20 27H10', inverter: 'M-28 -23H28V23H-28Z M-28 23L28 -23 M-19 -9H-5 M-19 -3H-5 M5 10Q12 0 19 10', bess: 'M-28 -18H25V18H-28Z M25 -7H32V7H25 M-18 0H-4 M-11 -7V7 M6 0H18', feeder: 'M-26 0H26 M14 -10L26 0L14 10', diesel: 'M-30 -19H30V19H-30Z M-20 -10H0V10H-20Z M8 -10H20 M8 0H20 M8 10H20 M-23 19V25 M23 19V25', ats: 'M-30 -22H30V22H-30Z M-20 -10L0 0L20 12 M-20 12L0 0' };
function symbol(n) { let c = n[1], k = n[0]; const circle = (x, y, r) => h('circle', { cx: x, cy: y, r }); if (c === 'transformer')
    return [circle(-13, 0, 21), circle(13, 0, 21)]; if (c === 'generator')
    return [circle(0, 0, 28), h('text', { y: 7, fill: '#12366b', stroke: 'none', fontSize: 22, textAnchor: 'middle' }, 'G~')]; if (c === 'breakers')
    return h('rect', { x: -15, y: -15, width: 30, height: 30, stroke: '#d14343' }); if (c === 'busbar')
    return h('path', { d: 'M0 -65V65', strokeWidth: 7 }); if (c === 'ctvt')
    return k === 'vt' ? [circle(0, -10, 13), circle(0, 10, 13), h('path', { d: 'M0 23V31 M-14 31H14 M-8 37H8' })] : circle(0, 0, 17); if (c === 'disconnector')
    return [h('path', { d: 'M-28 0H-12 M12 0H28 M-12 0L12 -17' }), circle(-12, 0, 3), circle(12, 0, 3)]; return h('path', { d: shapes[c] || shapes.feeder }); }
class App extends React.Component {
    constructor() {
        super(...arguments);
        this.state = { orgs: [], sites: [], org: 'KENGEN', site: '', industrial: false, page: 0, collapsed: false, data: null, error: '', interval: 5, selected: null, overview: null, full: false, info: null, hover: null, edit: false, nodes: [], edges: [], connect: null, zoom: 1 };
        this.seq = 0;
    }
    async componentDidMount() { try {
        this.setState({ orgs: await api('/api/orgs') });
        await this.changeOrg('KENGEN');
    }
    catch (e) {
        this.setState({ error: String(e) });
    } this.timer = setInterval(() => { if (!this.state.edit && Date.now() - (this.state.last || 0) > this.state.interval * 1000)
        this.load(); }, 1000); }
    componentWillUnmount() { clearInterval(this.timer); }
    async changeOrg(org) { this.seq++; this.setState({ org, site: '', data: null, selected: null, overview: null, info: null, full: false, hover: null, edit: false }); try {
        const sites = await api('/api/sites/' + org);
        if (this.state.org !== org)
            return;
        this.setState({ sites, site: sites[0]?.id || '', industrial: org === 'INDUSTRIAL' }, () => this.load());
    }
    catch (e) {
        this.setState({ error: String(e) });
    } }
    async load() { const s = this.state; if (!s.site)
        return; const seq = ++this.seq; try {
        const data = await api(`/api/twin/${s.org}/${s.site}?industrial=${s.industrial}`);
        if (seq !== this.seq)
            return;
        this.setState({ data, error: '', last: Date.now(), nodes: data.nodes, edges: data.edges }, () => { if (this.state.page === 0) {
            const id = this.state.overview || data.assets.find((a) => a.category === 'transformer')?.id || data.assets[0]?.id;
            if (id)
                this.overview(id);
        }
        else if (this.state.selected)
            this.inspect(this.state.selected); });
    }
    catch (e) {
        if (seq === this.seq)
            this.setState({ error: String(e) });
    } }
    async inspect(id) { const org = this.state.org, site = this.state.site; try {
        const info = await api(`/api/equipment/${org}/${site}/${encodeURIComponent(id)}`);
        if (this.state.org === org && this.state.site === site && (this.state.selected === id || this.state.overview === id))
            this.setState({ info });
    }
    catch (e) {
        this.setState({ error: String(e) });
    } }
    select(id, full = false) { this.setState({ selected: id, page: 1, hover: null, full, info: null }, () => this.inspect(id)); }
    overview(id) { this.setState({ overview: id, info: this.state.overview === id ? this.state.info : null }, () => this.inspect(id)); }
    async save() { const s = this.state; try {
        await api(`/api/layout/${s.org}/${s.site}?industrial=${s.industrial}`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ nodes: s.nodes, edges: s.edges }) });
        this.setState({ edit: false, connect: null }, () => this.load());
    }
    catch (e) {
        this.setState({ error: String(e) });
    } }
    chart(info) { const rows = info?.history || []; if (!rows.length)
        return h('p', { className: 'empty' }, 'No valid measurement history available'); const t0 = rows[0].observed, t1 = rows[rows.length - 1].observed; return h('div', null, ...info.presentation.legend.map((l) => { const rr = rows.filter((r) => r.code === l.code && Number.isFinite(Number(r.value))); if (!rr.length)
        return null; const vv = rr.map((r) => Number(r.value)), lo = Math.min(...vv), hi = Math.max(...vv); return h('div', null, h('small', null, l.label + ' · ' + lo.toFixed(2) + '–' + hi.toFixed(2)), h('svg', { viewBox: '0 0 500 100', width: '100%', role: 'img', 'aria-label': l.label + ' trend' }, h('path', { d: 'M10 5V90H490', stroke: '#cbd5e1', fill: 'none' }), h('polyline', { points: rr.map((r) => `${10 + 480 * (r.observed - t0) / Math.max(1, t1 - t0)},${90 - 80 * (Number(r.value) - lo) / Math.max(.001, hi - lo)}`).join(' '), stroke: l.color, strokeWidth: 2, fill: 'none' }))); })); }
    render() {
        const s = this.state, d = s.data, aa = d?.assets || [], by = Object.fromEntries(aa.map((a) => [a.id, a])), mapped = (k) => by[d?.mapping[k]], a = by[s.selected] || mapped(s.hover || 'tx'), org = s.orgs.find((o) => o.id === s.org);
        const button = (t, f) => h('button', { onClick: f }, t);
        const table = (rows) => h('table', null, h('tbody', null, ...rows.map((r, i) => h('tr', { key: i }, ...r.map((v, j) => h('td', { key: j }, v))))));
        const panel = (title, ...children) => h('section', { className: 'panel' }, h('h3', null, title), ...children);
        const metrics = (asset) => table(Object.entries(asset?.metrics || {}).map(([k, v]) => [k, v == null ? 'Unavailable / not applicable' : fmt(v)]));
        const alarms = panel('Recent alarms & events', table([['Equipment', 'Event', 'Severity', 'Status'], ...(d?.alerts || []).slice(0, 8).map((x) => [x.equipment, x.title, x.severity, x.status])]));
        const kpis = h('div', { className: 'kpis' }, ...([['Registered assets', aa.length], ['Critical alarms', d?.kpis[1]], ['Warnings', d?.kpis[2]], ['Unavailable', d?.kpis[3]], ['Open work orders', d?.kpis[4]], ['Transformer MW', mapped('tx')?.metrics.MW]]).map(([k, v]) => h('div', { className: 'kpi', key: k }, h('small', null, k), h('strong', null, fmt(v)))));
        const pos = Object.fromEntries(s.nodes.map((n) => [n[0], n]));
        const width = Math.max(1250, ...s.nodes.map((n) => n[4] + 100)), height = Math.max(380, ...s.nodes.map((n) => n[5] + 110));
        const diagram = h('div', { className: 'canvas' }, h('svg', { viewBox: `0 0 ${width} ${height}`, style: { width: (s.zoom * 100) + '%' }, onPointerMove: (e) => { if (!this.drag)
                return; const p = e.currentTarget.createSVGPoint(); p.x = e.clientX; p.y = e.clientY; const q = p.matrixTransform(e.currentTarget.getScreenCTM().inverse()); this.setState({ nodes: s.nodes.map((n) => n[0] === this.drag ? [...n.slice(0, 4), Math.max(40, Math.min(4000, q.x)), Math.max(40, Math.min(2000, q.y))] : n) }); }, onPointerUp: () => { this.drag = null; } }, ...s.edges.map(([x, y]) => { const n = pos[x], m = pos[y]; if (!n || !m)
            return null; const mid = (n[4] + m[4]) / 2; return h('path', { key: x + y, d: `M${n[4]} ${n[5]}H${mid}V${m[5]}H${m[4]}`, fill: 'none', stroke: '#8797ac', strokeWidth: 2.5, strokeDasharray: x === 't' ? '5 5' : undefined, onClick: () => { if (s.edit)
                this.setState({ edges: s.edges.filter((e) => e[0] !== x || e[1] !== y) }); } }); }), ...s.nodes.map((n) => { const asset = mapped(n[0]), color = { Normal: '#159447', Warning: '#d88a13', Critical: '#d14343' }[asset?.condition] || '#94a3b8'; return h('g', { key: n[0], transform: `translate(${n[4]} ${n[5]})`, role: 'button', tabIndex: 0, 'aria-label': n[3], className: 'device', onMouseEnter: () => this.setState({ hover: n[0] }), onPointerDown: (e) => { if (s.edit && !s.connect) {
                this.drag = n[0];
                e.currentTarget.setPointerCapture(e.pointerId);
            } }, onClick: () => { if (s.edit) {
                if (s.connect && s.connect !== n[0]) {
                    this.setState({ edges: [...s.edges, [s.connect, n[0]]], connect: null });
                }
            }
            else if (asset)
                this.select(asset.id); }, onKeyDown: (e) => { if (e.key === 'Enter' && asset && !s.edit)
                this.select(asset.id); } }, h('rect', { x: -43, y: -39, width: 86, height: 78, rx: 8, fill: n[1] === 'busbar' ? 'transparent' : 'white' }), h('title', null, n[3] + ' · ' + (asset?.id || 'Unmapped')), h('g', { stroke: n[1] === 'transformer' ? '#6d28a8' : n[1] === 'solar' ? '#0755e9' : n[1] === 'bess' ? '#168447' : '#153b79', strokeWidth: 2.6, fill: 'none' }, symbol(n)), h('circle', { cx: 33, cy: -28, r: 5, fill: color }), h('text', { y: 51, textAnchor: 'middle', fontSize: 12, fontWeight: 700 }, n[3].length > 17 ? n[3].slice(0, 16) + '…' : n[3]), h('text', { y: 65, textAnchor: 'middle', fontSize: 10, fill: color }, asset ? asset.condition : 'Unmapped'), h('text', { y: 80, textAnchor: 'middle', fontSize: 10 }, asset?.metrics.MW != null ? fmt(asset.metrics.MW) + ' MW' : '')); })), h('small', null, 'REFERENCE CONNECTIVITY  ·  Grey: energisation unverified  ·  Green / amber / red dots: condition  ·  Select equipment to inspect'));
        const detail = panel(a?.name || 'Equipment summary', a ? h('div', null, h('p', { className: 'status' }, a.condition + ' · ' + a.quality), table([['Asset ID', a.id], ['Category', a.category_label]]), h('h4', null, 'Operating measurements'), h('small', null, a.measurement_basis), metrics(a), h('h4', null, 'Monitored features'), table(a.points.slice(0, s.page === 1 ? 100 : 8).map((p) => [p.name, p.quality === 'Good' && p.observed && d.now - p.observed <= d.stale ? `${p.value} ${p.unit}` : 'Unavailable'])), button('Open equipment page', () => this.select(a.id, true))) : 'Hover over a mapped device');
        return h('div', { className: 'shell ' + (s.collapsed ? 'mini' : '') }, h('header', null, logo(), h('div', { className: 'brand' }, 'GridSentra ', h('b', null, '2.0'), h('small', null, 'Unified Workspace')), h('span', { className: 'tagline' }, 'Electrical Asset Performance Management & Condition Monitoring'), h('select', { value: s.org, onChange: (e) => this.changeOrg(e.target.value) }, ...s.orgs.map((o) => h('option', { value: o.id, key: o.id }, o.short))), h('select', { value: s.site, onChange: (e) => this.setState({ site: e.target.value, selected: null, overview: null, info: null, full: false, hover: null, edit: false }, () => this.load()) }, ...s.sites.map((x) => h('option', { value: x.id, key: x.id }, x.name))), h('span', { className: 'mode' }, d?.source === 'demo' ? 'Simulated' : d?.source === 'jsonl' ? 'Gateway' : 'Acquisition pending'), button('Alerts ' + (d?.alerts.length || 0), () => this.setState({ page: 6 })), h('span', { className: 'profile' }, 'Local Engineer')), h('aside', null, button(s.collapsed ? '»' : '«  MAIN MENU', () => this.setState({ collapsed: !s.collapsed })), ...nav.map((n, i) => h('button', { key: n, className: s.page === i ? 'active' : '', onClick: () => this.setState({ page: i, selected: null, edit: false }) }, h('span', { className: 'navicon' }, icons[i]), !s.collapsed ? n : '')), null), h('main', null, h('div', { className: 'crumb' }, org?.name || 'GridSentra', ' / ', nav[s.page]), h('h1', null, s.page === 3 ? (s.industrial ? 'Industrial Hybrid Energy System' : 'Generation & Transmission Switchyard') : s.page === 1 && s.selected ? a?.name : nav[s.page]), s.error && h('p', { className: 'error' }, s.error), !d ? h('p', null, 'Loading registered assets…') : s.page === 3 ? h('div', null, kpis, h('div', { className: 'toolbar' }, h('select', { value: String(s.industrial), onChange: (e) => this.setState({ industrial: e.target.value === 'true', edit: false, hover: null }, () => this.load()) }, h('option', { value: 'false' }, 'Generation switchyard'), h('option', { value: 'true' }, 'Industrial hybrid')), h('select', { value: s.interval, onChange: (e) => this.setState({ interval: +e.target.value }) }, ...[2, 5, 10, 15, 30, 60].map(v => h('option', { value: v }, `Refresh ${v}s`))), button('Topology editor', () => this.setState({ edit: !s.edit, connect: null })), button('+', () => this.setState({ zoom: s.zoom * 1.2 })), button('−', () => this.setState({ zoom: s.zoom / 1.2 })), button('Fit', () => this.setState({ zoom: 1 })), s.edit && button('Save layout', () => this.save()), s.edit && h('select', { value: s.connect || '', onChange: (e) => this.setState({ connect: e.target.value || null }) }, h('option', { value: '' }, 'Connect from…'), ...s.nodes.map((n) => h('option', { value: n[0] }, n[3])))), h('div', { className: 'twin' }, h('div', null, panel('Single-line diagram', diagram), alarms), detail)) : s.page === 0 ? h('div', null, kpis, h('div', { className: 'overview-grid' }, alarms, panel('Selected equipment', h('select', { 'aria-label': 'Equipment category', value: by[s.overview]?.category || '', onChange: (e) => { const x = aa.find((x) => x.category === e.target.value); if (x)
                this.overview(x.id); } }, ...Array.from(new Set(aa.map((x) => x.category))).map((c) => h('option', { value: c }, aa.find((x) => x.category === c)?.category_label || c))), h('select', { value: s.overview || '', onChange: (e) => this.overview(e.target.value) }, ...aa.filter((x) => !by[s.overview] || x.category === by[s.overview].category).map((x) => h('option', { value: x.id }, x.name))), s.info?.asset.id === s.overview ? h('div', null, s.info.photo && h('img', { className: 'equipment-photo', src: s.info.photo, alt: 'Representative equipment' }), table([['Condition', s.info.asset.condition], ['Data quality', s.info.asset.quality], ...s.info.presentation.facts.map((f) => { const p = s.info.asset.points.find((p) => p.code === f.code); return [f.label, p && p.quality === 'Good' && p.observed && d.now - p.observed <= d.stale ? p.value + ' ' + p.unit : 'Unavailable']; })]), h('h4', null, 'Operating measurements'), h('small', null, s.info.asset.measurement_basis), metrics(s.info.asset), button('Open equipment page', () => this.select(s.overview, true))) : 'Loading equipment…'), panel('Measurement trends · last 60 minutes', this.chart(s.info)), panel('Maintenance actions', table([['Task', 'Due', 'Status'], ...d.workorders.map((w) => [w.title, w.due, w.status])]), button('View work orders', () => this.setState({ page: 5 })))), panel('Equipment condition', table([['Equipment', 'Asset ID', 'Condition', 'Data quality', 'Sample age (s)'], ...aa.filter((x) => !s.info || x.category === s.info.asset.category).map((x) => [button(x.name, () => this.select(x.id)), x.id, x.condition, x.quality, fmt(x.age)])]))) : s.page === 1 ? h('div', null, s.selected ? (s.full ? panel('Equipment details', button('Back to asset register', () => this.setState({ selected: null, full: false })), s.info?.photo && h('img', { className: 'equipment-photo', src: s.info.photo, alt: 'Representative equipment' }), detail, panel('Asset health', table(Object.entries(s.info?.health || {}).filter(([k]) => k !== 'details').map(([k, v]) => [k, fmt(v)]))), panel('Historical trends', this.chart(s.info)), panel('Nameplate / passport', h('pre', null, JSON.stringify(JSON.parse(a.passport || '{}'), null, 2))), panel('Maintenance and alarms', table((s.info?.workorders || []).map((w) => [w.title, w.status, w.due])), table((s.info?.alerts || []).map((w) => [w.title, w.severity, w.status])))) : h('div', null, button('Back to asset register', () => this.setState({ selected: null })), detail)) : panel('Asset register', table(aa.map((a) => [button(a.name, () => this.select(a.id)), a.category_label, a.condition, a.quality, button('Open equipment page', () => this.select(a.id, true))])))) : s.page === 6 ? alarms : s.page === 5 ? panel('Maintenance work orders', table([['Task', 'Asset', 'Owner', 'Due', 'Status'], ...d.workorders.map((w) => [w.title, w.asset, w.owner, w.due, w.status])])) : s.page === 7 ? panel('Engineering reports', ...['pdf', 'docx', 'xlsx', 'csv'].map(k => h('a', { className: 'report-link', href: `/api/report/${s.org}/${s.site}/${k}`, download: true }, k.toUpperCase() + ' condition report'))) : s.page === 8 ? panel('System settings', table([['Acquisition', d.source], ['Stale interval (s)', d.stale], ['Collector', d.now - d.heartbeat < 45 ? 'Reporting' : 'Not reporting']])) : s.page === 2 ? panel('Condition monitoring', table(aa.map((x) => [button(x.name, () => this.select(x.id, true)), x.condition, x.quality]))) : panel(nav[s.page], h('p', null, 'This workflow has not yet been migrated.'))));
    }
}
ReactDOM.render(h(App), document.getElementById('root'));
