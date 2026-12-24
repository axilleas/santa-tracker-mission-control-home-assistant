// Local Lovelace module. The tracker element and its artwork belong to the separate provider.
const tag = 'santa-mission-control-card';
const trackerTag = 'santa-tracker-card';
const labels = {
  tracker: ['Santa Tracker','Suivi du Père Noël','Διαδρομή Αϊ-Βασίλη'],
  cctv: ['North Pole cameras','Caméras du pôle Nord','Κάμερες Βόρειου Πόλου'],
  telemetry: ['Sleigh performance','Télémétrie du traîneau','Τηλεμετρία έλκηθρου'],
  delivery_stats: ['Delivery log','Livraisons','Παραδόσεις'],
  refreshments: ['Refreshments','Ravitaillement','Κεράσματα'],
  flight_path: ['Flight path','Itinéraire','Διαδρομή'],
  gauges: ['Mission overview','Vue d’ensemble','Επισκόπηση'],
  alcohol: ['Beer, wine and port','Bière, vin et porto','Μπίρα, κρασί και πόρτο'],
  elapsed: ['Flight time','Temps de vol','Χρόνος πτήσης'],
  speed: ['Speed','Vitesse','Ταχύτητα'], altitude: ['Altitude','Altitude','Υψόμετρο'],
  weight: ['Weight','Poids','Βάρος'], distance: ['Distance flown','Distance parcourue','Απόσταση πτήσης'],
  presents: ['Presents','Cadeaux','Δώρα'], homes: ['Homes','Foyers','Σπίτια'],
  chimneys: ['Chimneys','Cheminées','Καμινάδες'], laughs: ['Ho ho hos','Ho ho ho','Χο χο χο'],
  cookies: ['Cookies','Biscuits','Μπισκότα'], carrots: ['Carrots','Carottes','Καρότα'],
  pies: ['Mince pies','Tartelettes','Πιτάκια'], milk: ['Milk','Lait','Γάλα'],
  beer: ['Beer','Bière','Μπίρα'], wine: ['Wine','Vin','Κρασί'], port: ['Port','Porto','Πόρτο'],
  progress: ['Journey','Trajet','Πρόοδος'], preview: ['Preview','Simulation','Προεπισκόπηση'],
  recent_stops: ['Last visited','Dernières étapes','Προηγούμενοι σταθμοί'],
  upcoming_stops: ['Up next','À suivre','Επόμενοι σταθμοί'],
  location: ['Position','Position','Θέση'], takeoff: ['Takeoff','Décollage','Απογείωση'],
  arrival_at_home: ['Near home','Près de chez vous','Κοντά στο σπίτι'],
  pre_flight: ['Preparing','Préparatifs','Προετοιμασία'], flying: ['In flight','En vol','Σε πτήση'],
  at_stop: ['Delivering','Livraison','Παράδοση'], landed: ['Landed','Atterri','Προσγειώθηκε'],
  lost: ['Signal lost','Signal perdu','Εκτός σύνδεσης'],
  desk: ['Global transit command','Centre de contrôle','Κέντρο ελέγχου πτήσης'],
  screen: ['Toggle full screen','Plein écran','Πλήρης οθόνη'],
  missing: ['Set up TinyJettyApps Santa Tracker and reload the dashboard.',
    'Configurez Santa Tracker de TinyJettyApps et rechargez le tableau de bord.',
    'Ρυθμίστε το Santa Tracker της TinyJettyApps και ανανεώστε τον πίνακα.'],
};
const groups = {
  telemetry: ['elapsed','distance','speed','altitude','weight'],
  delivery_stats: ['presents','homes','chimneys','laughs'],
  refreshments: ['cookies','milk','pies','carrots','beer','wine','port'],
};
const dials = ['progress','presents','pies','carrots'];
const liquids = ['beer','wine','port','milk'];
const sections = ['tracker','cctv','telemetry','delivery_stats','refreshments','gauges','flight_path'];
const enums = {layout:['hybrid','capcom','compact'], theme:['dark','light'],
  units:['metric','imperial'], language:['auto','en','fr','el']};
const formLabels = {entity_prefix:'Sensor prefix (optional)', animated_counters:'Animate counters',
  cctv_count:'Number of clips', cctv_folder:'Local video folder (optional)',show_tracker:'Show map or village' };
const template = document.createElement('template');
template.innerHTML = `
<style>
  :host {display:block; min-width:0; container-type:inline-size}
  :host([hidden]),[hidden] {display:none!important}
  * {box-sizing:border-box}
  ha-card {
    --base:#080f1c;--panel:#111d2c;--line:#253448;--dim:#a7bacd;--ink:#f1f6fc;
    --aqua:#63e4ca;--amber:#ffce7e;--red:#ff747a;--blue:#8dc4ff;
    color:var(--ink);background:var(--base);display:block;overflow:hidden;
    font:500 14px/1.35 system-ui,sans-serif;font-variant-numeric:tabular-nums;
    border:1px solid var(--line);border-radius:var(--ha-card-border-radius,16px);
    padding:clamp(10px,1.3cqw,22px);overflow-wrap:anywhere;
  }
  ha-card.light {--base:#e9eff4;--panel:#fff;--line:#cbd8e3;--dim:#455d71;--ink:#0c2437;
    --aqua:#00745e;--amber:#935000;--red:#be2638;--blue:#195f9e}
  :host(:fullscreen) {background:#080f1c;overflow:auto;display:grid;align-content:safe center}
  h2,h3,dl,dd,p,ol {margin:0;padding:0}
  header, #signal, .line, .chips {display:flex;align-items:center;gap:10px}
  header {flex-wrap:wrap;margin:0 0 14px;gap:10px 16px}
  .mark {color:var(--red);width:46px;height:46px;flex-shrink:0}
  h2 {font-size:clamp(18px,2.1cqw,32px);font-weight:850;letter-spacing:-.04em;line-height:1.08}
  h2 span {color:var(--red)}
  .micro,h3,#mode,#signal,time {font:700 clamp(10px,.87cqw,14px)/1.4 ui-monospace,monospace;text-transform:uppercase;letter-spacing:.105em}
  .micro {color:var(--dim);display:block;margin-top:4px}
  .chips {margin-left:auto;flex-wrap:wrap}
  #signal {color:var(--aqua);gap:7px}
  #signal[data-phase=lost] {color:var(--red)}
  #signal:before {content:'';height:7px;width:7px;border-radius:50%;background:currentColor;box-shadow:0 0 10px currentColor}
  #mode {border:1px solid currentColor;color:var(--amber);border-radius:6px;padding:3px 7px}
  time {border-left:1px solid var(--line);padding-left:12px;letter-spacing:.04em}
  button {display:grid;place-items:center;cursor:pointer;background:var(--panel);color:var(--ink);border:1px solid var(--line);border-radius:8px;width:38px;height:38px}
  button:hover,button:focus-visible {color:var(--aqua);border-color:currentColor}
  #deck,#screens {display:grid;gap:clamp(9px,1cqw,18px);grid-template-columns:minmax(0,1fr);align-content:start}
  #screens {display:contents}
  section,#tracker,#cctv {min-width:0;background:var(--panel);border:1px solid var(--line);border-radius:12px;overflow:hidden}
  section {padding:clamp(12px,1.15cqw,22px)}
  h3 {display:flex;align-items:center;gap:9px;color:var(--ink);margin-bottom:13px;font-size:clamp(11px,1cqw,16px)}
  h3:before {content:'';width:3px;height:1.15em;border-radius:2px;background:var(--red)}
  #tracker {display:grid;place-items:center;height:clamp(258px,52cqw,490px);grid-template-rows:minmax(0,1fr)}
  #tracker p {padding:18px;max-width:32em}
  santa-tracker-card,iframe {display:block;width:100%;height:100%;border:0;min-width:0}
  #cctv {height:clamp(246px,calc(56cqw + 83px),520px)}
  #instruments,dl,.route {display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:13px 10px}
  dt,.line,.route b {font-weight:500;font-size:clamp(12px,1cqw,17px);color:var(--dim)}
  dd,.line strong {font-weight:650;font-size:clamp(15px,1.29cqw,25px);color:var(--ink);letter-spacing:-.02em}
  dd {margin-top:3px}
  .line {justify-content:space-between;margin-top:8px}
  .line strong {text-align:right;font-size:clamp(14px,1.12cqw,22px);max-width:66%}
  #location {color:var(--aqua)}
  dl>div {border-top:1px solid var(--line);padding-top:8px}
  #telemetry dl>div:first-child,#refreshments dl>div:last-child {grid-column:1/-1;display:flex;align-items:center;justify-content:space-between;gap:6px}
  #telemetry dl>div:first-child dd {color:var(--aqua);font:700 clamp(20px,1.9cqw,32px) ui-monospace,monospace}
  .route {margin-top:13px;padding-top:12px;border-top:1px solid var(--line)}
  ol {list-style:none}li {margin-top:6px;font-size:clamp(13px,1.07cqw,18px)}
  #upcoming_stops li:first-child {color:var(--amber);font-weight:700}
  .rail {height:5px;border-radius:5px;background:var(--line);overflow:hidden;margin-top:8px}
  #fill {height:100%;background:var(--aqua)}
  .dial {text-align:center;position:relative;min-width:0}
  .dial svg {width:100%;max-width:195px;display:block;margin:auto;overflow:visible}
  .dial path {stroke:var(--line);stroke-width:6;fill:none;stroke-linecap:round}
  .dial path.arc {stroke:var(--tone);transition:stroke-dasharray .5s ease}
  .dial path.ticks {stroke:var(--dim);stroke-width:3;stroke-linecap:butt;stroke-dasharray:1 9}
  .dial strong {display:block;font:700 clamp(15px,1.5cqw,26px) system-ui;margin-top:-30%;letter-spacing:-.04em}
  .dial small {color:var(--dim);font-size:clamp(12px,1cqw,17px)}
  .dial .face {max-width:195px;margin:auto}
  @media(prefers-reduced-motion:reduce){.dial path.arc {transition:none}}
  @container (min-width:960px){
    ha-card:not([data-layout=compact]) #deck {
      grid-template-columns:minmax(0,1fr) minmax(0,1.18fr) minmax(0,1fr);
      align-items:stretch;
    }
    #deck.hybrid {grid-template-areas:'overview tracker cctv' 'gauges tracker cctv'
      'gauges telemetry flight_path' 'delivery_stats refreshments refreshments'}
    #deck.classic {grid-template-areas:'overview telemetry cctv' 'gauges telemetry cctv'
      'gauges delivery_stats flight_path' 'refreshments refreshments refreshments'}
    #deck:is(.classic,.hybrid) :is(section,#tracker,#cctv) {grid-area:var(--slot)}
    #deck:is(.classic,.hybrid) #gauges {display:grid;grid-template-rows:auto 1fr}
    #deck:is(.classic,.hybrid) #instruments {align-items:center;gap:12px}
    #deck:is(.classic,.hybrid) #refreshments dl>div:last-child {grid-column:auto;display:block}
    #deck.hybrid #refreshments dl:has(> div:last-child:not([hidden])) {grid-template-columns:repeat(4,minmax(0,1fr))}
    #deck.classic #refreshments dl {grid-template-columns:repeat(auto-fit,minmax(114px,1fr))}
    #deck.classic #telemetry dl {gap:24px 12px}
    ha-card:not([data-layout=compact]) :is(#tracker,#cctv) {height:auto;min-height:clamp(298px,24cqw,500px)}
    #deck.sparse :is(#tracker,#cctv) {height:clamp(298px,24cqw,500px)}
    #deck.sparse {grid-template-columns:repeat(auto-fit,minmax(300px,1fr))!important}
  }
  @container (max-width:959px){
    #screens:has(> :not([hidden])) {display:grid;order:-1}
    #overview {order:-2}
    #instruments {grid-template-columns:repeat(4,minmax(0,1fr))}
    #gauges {padding-bottom:20px}
  }
  @container (min-width:620px) and (max-width:959px){
    #deck {grid-template-columns:repeat(2,minmax(0,1fr))}
    #screens, #gauges, #overview {grid-column:1/-1}
    #screens:has(> :not([hidden]) + :not([hidden])) {grid-template-columns:1fr 1fr}
    #screens:has(> :not([hidden]) + :not([hidden])) > div {height:clamp(262px,calc(26cqw + 82px),360px)}
  }
  @container (max-width:619px){
    #instruments {grid-template-columns:repeat(2,minmax(0,1fr))}
    header {gap:10px}.mark {width:34px;height:34px}.chips {margin-left:0;width:100%}time {display:none}button {margin-left:auto}
  }
  [data-layout=compact] #screens:has(> :not([hidden])) {display:grid;order:-1}
  [data-layout=compact] #overview {order:-2}
  @container (min-width:960px){
    [data-layout=compact] #deck {grid-template-columns:repeat(2,minmax(0,1fr))}
    [data-layout=compact] #screens,[data-layout=compact] #overview,[data-layout=compact] #gauges {grid-column:1/-1}
    [data-layout=compact] #screens:has(> :not([hidden]) + :not([hidden])) {grid-template-columns:1fr 1fr}
    [data-layout=compact] #screens > div {height:clamp(300px,calc(25cqw + 88px),510px)}
    [data-layout=compact] #instruments {grid-template-columns:repeat(4,minmax(0,1fr))}
  }
</style>
<ha-card>
  <header>
    <svg class="mark" viewBox="0 0 48 48" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
      <circle cx="24" cy="24" r="20" stroke-dasharray="26 5.42"/><circle cx="24" cy="24" r="13" opacity=".4"/>
      <path d="M24 0l4 19 17 5-17 4-4 19-4-19-17-4 17-5z" fill="currentColor" stroke="none"/>
      <circle cx="24" cy="24" r="3" fill="var(--base)"/>
    </svg>
    <div><h2>SANTA <span>CAPCOM</span></h2><small class="micro" data-label="desk"></small></div>
    <div class="chips"><span id="mode" hidden></span><span id="signal"></span><time></time>
      <button id="expand" type="button"><svg width="18" height="18" viewBox="0 0 20 20" stroke="currentColor" fill="none" stroke-width="2"><path d="M2 7V2H7M13 2H18V7M18 13V18H13M7 18H2V13"/></svg></button>
    </div>
  </header>
  <div id="deck">

      <section id="overview">
        <div class="line"><span data-label="location"></span><strong id="location"></strong></div>
        <div class="line"><span data-label="takeoff" id="when"></span><strong id="eta"></strong></div>
        <div id="progress"><div class="line"><span data-label="progress"></span><strong id="percent"></strong></div>
          <div class="rail"><div id="fill"></div></div></div>
      </section>
      <section id="gauges"><h3 data-label="gauges"></h3><div id="instruments"></div></section>
    <div id="screens">
      <div id="tracker"><p data-label="missing"></p></div><div id="cctv"></div>
    </div>
      <section id="flight_path"><h3 data-label="flight_path"></h3><div class="route">
        <div><b data-label="recent_stops"></b><ol id="recent_stops"></ol></div>
        <div><b data-label="upcoming_stops"></b><ol id="upcoming_stops"></ol></div>
      </div></section>
  </div>
</ha-card>`;

function duration(seconds) {
  return [Math.floor(seconds / 3600), Math.floor(seconds / 60) % 60, Math.floor(seconds) % 60]
    .map(x => String(x).padStart(2, '0')).join(':');
}

class SantaMissionControlCard extends HTMLElement {
  static getStubConfig() { return {layout:'hybrid'}; }
  static getConfigForm() {
    const schema = Object.entries(enums).map(([name,options]) =>
      ({name,default:options[0],selector:{select:{options,mode:'dropdown'}}}));
    for (const key of ['tracker','cctv','telemetry','delivery_stats','refreshments','flight_path','alcohol']) {
      const field = {name:`show_${key}`,selector:{boolean:{}}};
      field.default = key!=='alcohol';
      schema.push(field);
    }
    schema.push({name:'show_gauges',selector:{boolean:{}},default:true},
      {name:'animated_counters',selector:{boolean:{}},default:true},
      {name:'cctv_folder',selector:{text:{}}},
      {name:'cctv_count',selector:{number:{min:1,max:100,mode:'box'}},default:3},
      {name:'entity_prefix',selector:{text:{}}});
    const help = {show_tracker:'Hidden by default in CAPCOM unless explicitly enabled.',
      show_gauges:'Hidden by default in Compact unless explicitly enabled.'};
    return {schema,computeHelper:({name})=>help[name],computeLabel:({name}) => formLabels[name] || labels[name.slice(5)]?.[0] ||
      name[0].toUpperCase()+name.slice(1)};
  }
  getCardSize() { return Math.ceil(this.offsetHeight / 50) || 18; }
  getGridOptions() { return {columns: 12, min_columns: 6, rows: 'auto'}; }

  constructor() {
    super();
    const root = this.attachShadow({mode:'open'});
    root.append(template.content.cloneNode(true));
    this.el = id => root.getElementById(id);
    this.panel = root.querySelector('ha-card');
    this.metrics = new Map();
    this.gauges = new Map();
    this.motion = matchMedia('(prefers-reduced-motion: reduce)');
    const deck = this.el('deck');
    for (const [group,keys] of Object.entries(groups)) {
      const section = document.createElement('section');
      section.id = group;
      section.innerHTML = `<h3 data-label="${group}"></h3><dl></dl>`;
      for (const key of keys) {
        const cell = document.createElement('div');
        cell.innerHTML = `<dt data-label="${key}"></dt><dd data-value="${key}"></dd>`;
        this.metrics.set(key,cell.lastChild);
        section.lastChild.append(cell);
      }
      deck.append(section);
    }
    for (const id of [...sections,'overview']) this.el(id).style.setProperty('--slot',id);
    for (const key of dials) {
      const figure = document.createElement('div');
      figure.className = 'dial';
      figure.innerHTML = `<div class="face"><svg aria-hidden="true" viewBox="0 0 120 84">
        <path d="M14 69 A47 47 0 1 1 106 69"/>
        <path class="arc" pathLength="100" d="M14 69 A47 47 0 1 1 106 69"/>
        <path class="ticks" pathLength="101" d="M22 67 A39 39 0 1 1 98 67"/>
      </svg><strong></strong></div><small data-label="${key}"></small>`;
      this.gauges.set(key,{figure,arc:figure.querySelector('.arc'),value:figure.querySelector('strong')});
      this.el('instruments').append(figure);
    }
    const expand = this.el('expand');
    expand.hidden = !document.fullscreenEnabled;
    expand.onclick = async () => {
      try {
        if (this.matches(':fullscreen')) await document.exitFullscreen();
        else await this.requestFullscreen();
      } catch { expand.hidden = true; }
    };
    this.visibility = () => this.syncMedia();
    this.observer = new IntersectionObserver(([entry]) => {
      this.inView = entry.isIntersecting;
      this.syncMedia();
    });
  }

  connectedCallback() {
    this.inView = false;
    this.observer.observe(this);
    document.addEventListener('visibilitychange', this.visibility);
    this.syncMedia();
    if (!customElements.get(trackerTag) && !this.waiting) {
      this.waiting = true;
      const ref = new WeakRef(this);
      customElements.whenDefined(trackerTag).then(() => ref.deref()?.syncMedia());
    }
  }

  disconnectedCallback() {
    document.removeEventListener('visibilitychange', this.visibility);
    this.observer.disconnect();
    this.syncMedia();
  }

  setConfig(config) {
    const cfg = {...config};
    for (const [key, choices] of Object.entries(enums)) {
      cfg[key] ??= choices[0];
      if (!choices.includes(cfg[key])) throw Error(`${key}: ${choices.join(', ')}`);
    }
    const folder = cfg.cctv_folder?.trim();
    if (folder && !/^\/local\/(?:[A-Za-z0-9_-]+\/)*[A-Za-z0-9_-]+\/?$/.test(folder)) {
      throw Error('Use a folder under /local/ such as /local/santa/');
    }
    cfg.cctv_count ??= 3;
    if (!Number.isInteger(cfg.cctv_count) || cfg.cctv_count<1 || cfg.cctv_count>100) {
      throw Error('cctv_count: 1–100');
    }
    cfg.cctv_folder = folder && (folder.endsWith('/') ? folder : folder+'/');
    this.cfg = cfg;
    const prefix = cfg.entity_prefix?.trim() || 'sensor.santa_mission_control_';
    this.sensorPrefix = (prefix.includes('.') ? prefix : 'sensor.' + prefix).replace(/_?$/, '_');
    this.panel.dataset.layout = cfg.layout;
    this.panel.classList.toggle('light',cfg.theme==='light');
    for (const section of sections) this.el(section).hidden = cfg[`show_${section}`]===false;
    this.el('tracker').hidden = !(cfg.show_map ?? cfg.show_tracker ?? cfg.layout!=='capcom');
    this.el('gauges').hidden = !(cfg.show_gauges ?? cfg.layout!=='compact');
    this.el('overview').hidden = this.el('telemetry').hidden && this.el('flight_path').hidden;
    this.el('progress').hidden = !this.el('gauges').hidden || this.el('telemetry').hidden;
    for (const key of ['beer','wine','port']) this.metrics.get(key).parentNode.hidden = cfg.show_alcohol !== true;
    for (const [key,{figure}] of this.gauges) {
      figure.hidden = this.el(key==='progress'?'telemetry':key==='presents'?'delivery_stats':'refreshments').hidden;
    }
    if (dials.every(key=>this.gauges.get(key).figure.hidden)) this.el('gauges').hidden=true;
    const sparse = sections.some(k=>k!=='tracker' && this.el(k).hidden);
    this.el('deck').className = cfg.layout==='compact' ? '' : sparse ? 'sparse' : this.el('tracker').hidden ? 'classic' : 'hybrid';
    this.lang = null;
    this.setupLanguage();
    this.refresh();
    this.syncMedia();
  }

  label(key) { return labels[key]?.[this.index] ?? '—'; }
  setupLanguage() {
    if (!this.cfg) return;
    const lang = this.cfg.language==='auto' ? (this._hass?.locale?.language || this._hass?.language || 'en').split('-')[0] : this.cfg.language;
    if (this.lang===lang) return;
    this.lang=lang;
    this.index = Math.max(0,['en','fr','el'].indexOf(lang));
    this.langCode = ['en','fr','el'][this.index];
    this.panel.lang = this.langCode;
    this.int = new Intl.NumberFormat(this.langCode,{maximumFractionDigits:0});
    this.decimal = new Intl.NumberFormat(this.langCode,{maximumFractionDigits:1});
    this.short = new Intl.NumberFormat(this.langCode,{notation:'compact',maximumFractionDigits:2});
    this.shadowRoot.querySelectorAll('[data-label]').forEach(n=>n.textContent=this.label(n.dataset.label));
    this.el('expand').title = this.label('screen');
    this.el('expand').setAttribute('aria-label',this.label('screen'));
    const params = new URLSearchParams({count:this.cfg.cctv_count});
    if (this.cfg.cctv_folder) params.set('folder',this.cfg.cctv_folder);
    if (this.index) params.set('lang',this.langCode);
    this.src = '/santa_mission_control/cctv.html?'+params;
    if (this.frame && this.frame.getAttribute('src')!==this.src) this.syncMedia();
  }

  set hass(hass) {
    this._hass = hass;
    if (this.tracker && hass && this.tracker.isConnected) this.tracker.hass = hass;
    this.setupLanguage();
    this.refresh();
  }

  syncMedia() {
    const mounted = this.isConnected && this.sensorPrefix;
    const visible = mounted && this.inView && !document.hidden;
    if (visible && !this.timer) {
      this.refresh();
      this.timer = setInterval(()=>this.refresh(),1000);
    } else if (!visible && this.timer) {
      clearInterval(this.timer);
      this.timer = null;
    }
    const map = this.el('tracker');
    if (!visible || map.hidden) {
      this.tracker?.remove();
    } else if (customElements.get(trackerTag) && !this.tracker?.isConnected) {
      if (!this.tracker) {
        this.tracker = document.createElement(trackerTag);
        this.tracker.setConfig({type:'custom:santa-tracker-card'});
      }
      if (this._hass) this.tracker.hass = this._hass;
      map.replaceChildren(this.tracker);
    }
    const camera = this.el('cctv');
    if (!mounted || camera.hidden || (this.frame && this.frame.getAttribute('src')!==this.src)) {
      this.video?.pause();
      this.frame?.remove();
      this.frame = this.video = null;
      this.resume = false;
      if (!mounted || camera.hidden) return;
    }
    if (!this.frame && visible) {
      const frame = this.frame = document.createElement('iframe');
      frame.title = this.label('cctv');
      frame.src = this.src;
      frame.addEventListener('load', () => {
        if (frame !== this.frame) return;
        this.video = frame.contentDocument?.querySelector('video');
        this.video?.addEventListener('playing', this.visibility);
        this.syncMedia();
      });
      camera.append(frame);
    }
    if (!this.video) return;
    if (!visible && !this.video.paused) {
      this.resume = true;
      this.video.pause();
    } else if (visible && this.resume) {
      this.resume = false;
      this.video.play().catch(() => {}); // The player has its own Play control.
    }
  }

  source(key) {
    const ha = this._hass;
    if (!ha) return undefined;
    if (this.entities !== ha.entities || !this.sources) {
      this.entities = ha.entities;
      this.sources = {};
      for (const [id,row] of Object.entries(ha.entities || {})) {
        if (row?.platform==='santa_tracker' && row.translation_key && id.startsWith('sensor.')) {
          this.sources[row.translation_key] = id;
        }
      }
    }
    return ha.states[this.sources[key] || 'sensor.santa_'+key];
  }

  format(key,n) {
    if (n===null) return '—';
    const imperial = this.cfg.units==='imperial';
    if (key==='elapsed') return duration(n);
    if (key==='progress') return this.decimal.format(n)+'%';
    if (key==='weight') return imperial ? this.int.format(n*1.10231131)+' US ton' : this.int.format(n)+' t';
    if (key==='altitude') return imperial ? this.int.format(n/0.3048)+' ft' : this.int.format(n)+' m';
    if (key==='distance' || key==='speed') {
      const unit = key==='speed' ? (imperial?' mph':' km/h') : (imperial?' mi':' km');
      return this.int.format(imperial?n/1.609344:n)+unit;
    }
    if (liquids.includes(key)) return imperial ? this.decimal.format(n/3.785411784)+' US gal' : this.decimal.format(n)+' L';
    return this.int.format(n);
  }

  // Only interpolate the current leg. The provider assigns 30% in transit and 70% at the stop.
  gifts(now, phase, fallback) {
    const {clock,from_stop:origin,to_stop:dest} = this.source('location')?.attributes || {};
    if (!origin || !dest || !clock || fallback===null) return fallback;
    const flight = phase==='flying';
    const start = flight ? origin.departure : dest.arrival;
    const end = flight ? dest.arrival : dest.departure;
    const a=origin.presents_delivered, b=dest.presents_delivered;
    const {real_anchor_ms,virtual_anchor_ms,offset_ms,speed} = clock;
    if (![start,end,a,b,real_anchor_ms,virtual_anchor_ms,offset_ms,speed].every(Number.isFinite) ||
        end<=start || b<a || a<0 || ![1,60].includes(speed)) return fallback;
    const time = virtual_anchor_ms + (now + offset_ms - real_anchor_ms)*speed;
    const ratio = Math.min(1,Math.max(0,(time-start)/(end-start)));
    return Math.max(fallback,Math.round(a+(b-a)*(flight?ratio*.3:.3+ratio*.7)));
  }

  refresh() {
    if (!this.cfg) return;
    const entity = key => this._hass?.states?.[this.sensorPrefix+key];
    const valid = value => value!=null && !['','unknown','unavailable'].includes(String(value).trim());
    const numeric = v => valid(v) && Number.isFinite(+v) && +v>=0 ? +v : null;
    const text = (node,value) => {if (node.textContent!==value) node.textContent=value;};
    const now = Date.now();
    const preview = entity('preview')?.state;
    const connected = ['off','on'].includes(preview);
    const meta = entity('progress')?.attributes || {};
    const targets = meta.targets || {};
    const speed = meta.speed_multiplier===60 ? 60 : 1;
    const phase = connected ? meta.phase || this.source('status')?.state : 'lost';
    const mode = this.el('mode');
    mode.hidden = preview!=='on';
    text(mode,this.label('preview')+(speed===60?' ×60':''));
    this.el('signal').dataset.phase = phase;
    text(this.el('signal'),this.label(phase));
    text(this.shadowRoot.querySelector('time'),new Date(now).toISOString().slice(11,19)+' UTC');

    const pos = this.source('location')?.state;
    text(this.el('location'), !connected || !valid(pos) ? '—' : phase==='flying' ? this.label(phase) : pos);
    const when = phase==='pre_flight' ? 'takeoff':'arrival_at_home';
    text(this.el('when'),this.label(when));
    const eta = Date.parse(this.source(when)?.state);
    const left = Math.max(0,Math.ceil((eta-now)/1000));
    text(this.el('eta'),!connected || !Number.isFinite(eta) ? '—' : left===0 ? '✓' :
      (left>=86400 ? Math.floor(left/86400)+'d ' : '')+duration(left%86400));

    for (const key of ['recent_stops','upcoming_stops']) {
      const ended = key==='upcoming_stops' && phase==='landed';
      const sensor = ended ? undefined : entity(key);
      let cities = valid(sensor?.state) ? sensor.attributes?.cities : null;
      if (!Array.isArray(cities) || !cities.length) {
        const fallback = connected && !ended && key==='upcoming_stops' ? this.source('next_stop')?.state : null;
        cities = [valid(sensor?.state) && sensor.state!=='—' ? sensor.state : valid(fallback) ? fallback : '—'];
      }
      const list = this.el(key);
      const names = cities.slice(0,5).map(x=>String(x).slice(0,255));
      const signature = JSON.stringify(names);
      if (list.signature!==signature) {
        list.signature=signature;
        list.replaceChildren(...names.map(name=>{
          const li = document.createElement('li'); li.textContent=name; return li;
        }));
      }
    }

    // Display-only projection, bounded to one normal sampling interval. Never write to HA.
    const sample = entity('elapsed');
    const elapsed = numeric(sample?.state);
    if (this.sample!==sample) {this.sample=sample;this.sampleTime=now;}
    const age = Math.max(0,(now-(Date.parse(sample?.last_updated)||this.sampleTime))/1000);
    const rolling = elapsed!==null && ['at_stop','flying'].includes(phase) &&
      this.cfg.animated_counters!==false && !this.motion.matches && this.inView && !document.hidden;
    const delta = rolling ? Math.min(speed===60?2:30,age)*speed : 0;
    const values = {};
    for (const [key,node] of this.metrics) {
      let n = numeric(key==='presents' ? this.source('presents_delivered')?.state : entity(key)?.state);
      if (key==='presents') n=!connected ? null : rolling ? this.gifts(now,phase,n) : n;
      if (n!==null && delta>0) {
        if (key==='elapsed') n=Math.min(89999,n+delta);
        else if (key!=='presents' && numeric(targets[key])) {
          const projected = targets[key]*Math.min(89999,elapsed+delta)/90000;
          n = Math.max(n,liquids.includes(key)?projected:Math.floor(projected));
        }
      }
      values[key]=n;
      text(node,this.format(key,n));
    }
    values.progress = numeric(entity('progress')?.state);
    text(this.el('percent'),this.format('progress',values.progress));
    this.el('fill').style.width=Math.min(100,values.progress??0)+'%';
    for (const [key,{figure,arc,value}] of this.gauges) {
      const goal = key==='progress'?100:numeric(targets[key]);
      const n = values[key];
      const pct = n===null || !goal ? 0 : Math.min(100,100*n/goal);
      arc.style.strokeDasharray=`${pct} 100`;
      arc.style.visibility=pct?'visible':'hidden';
      figure.style.setProperty('--tone',pct>=90?'var(--aqua)':pct>=50?'var(--amber)':'var(--blue)');
      const formatted = this.format(key,n);
      figure.title = formatted + (goal?' / '+this.format(key,goal):'');
      text(value,n===null || key==='progress' ? formatted : this.short.format(n));
    }
  }
}

if (!customElements.get(tag)) customElements.define(tag, SantaMissionControlCard);
window.customCards ??= [];
if (!window.customCards.some(card => card.type === tag)) {
  window.customCards.push({type:tag, name:'Santa Mission Control', preview:true,
    description:'Follow Santa Tracker with flight instruments, delivery totals and North Pole cameras.'});
}