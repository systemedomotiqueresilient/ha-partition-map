// Partition Map — panneau latéral façon GParted.
// Composant web sans dépendance ni étape de build.

const ROLE_COLORS = {
  boot: "#7f77dd",
  kernel: "#afa9ec",
  system: "#534ab7",
  bootstate: "#cecbf6",
  overlay: "#1d9e75",
  data: "#378add",
  data_orphan: "#e24b4a",
  other: "#888780",
};

const I18N = {
  fr: {
    title: "Partition Map",
    refresh: "Actualiser",
    loading: "Lecture des disques…",
    error: "Lecture impossible",
    boot: "démarrage",
    data: "données",
    partition: "Partition",
    name: "Nom",
    fs: "Système de fichiers",
    size: "Taille",
    used: "Utilisé",
    role: "Rôle",
    mount: "Montage",
    unallocated: "non alloué",
    not_mounted: "non monté",
    active: "actif",
    inactive: "inactif",
    orphan_warning: "Espace mort",
    unalloc_warning: "Espace non alloué",
    updated: "Mis à jour",
    hidden_system: "{count} partitions système HAOS masquées (mode simple, réglable dans les options de l'intégration).",
    network: "Stockages réseau",
    backups: "Sauvegardes",
    backups_on_data: "Sur la data",
    backups_count: "{count} sauvegardes",
    backups_none: "Aucune sauvegarde.",
    backups_unavailable: "Liste des sauvegardes indisponible.",
    backup_types: { full: "complète", partial: "partielle" },
    backup_name: "Nom",
    backup_date: "Date",
    backup_type: "Type",
    backup_where: "Emplacement",
    blocked:
      "Le Supervisor bloque les mises à jour et les sauvegardes : il reste moins de 2 Gio libres sur la data. Voir Paramètres → Système → Réparations.",
    free: "libre",
    units_button: "Unités : {unit}",
    units_title: "Basculer entre Go (base 1000, comme Home Assistant) et Gio (base 1024, comme Proxmox)",
    note_dec:
      "Tailles en Go (base 1000 : 1 Go = 1 000 000 000 octets), comme dans le reste de Home Assistant. " +
      "Proxmox et la plupart des hyperviseurs comptent en Gio (base 1024 : 1 Gio = 1 073 741 824 octets, soit environ 7,4 % de plus). " +
      "Exemple : {example}.",
    note_bin:
      "Tailles en Gio (base 1024), comme dans Proxmox. " +
      "Home Assistant affiche des Go (base 1000) : ses valeurs paraissent environ 7,4 % plus grandes pour la même capacité. " +
      "Exemple : {example}.",
    note_rounding: "Les tailles sont lues à l'octet près ; seul l'affichage est arrondi.",
    roles: {
      boot: "Boot",
      kernel: "Noyau",
      system: "Système",
      bootstate: "État de boot",
      overlay: "Overlay",
      data: "Données",
      data_orphan: "Ancienne data",
      other: "Autre",
      unallocated: "Non alloué",
    },
  },
  en: {
    title: "Partition Map",
    refresh: "Refresh",
    loading: "Reading disks…",
    error: "Couldn't read disks",
    boot: "boot",
    data: "data",
    partition: "Partition",
    name: "Name",
    fs: "File system",
    size: "Size",
    used: "Used",
    role: "Role",
    mount: "Mount",
    unallocated: "unallocated",
    not_mounted: "not mounted",
    active: "active",
    inactive: "inactive",
    orphan_warning: "Dead space",
    unalloc_warning: "Unallocated space",
    updated: "Updated",
    hidden_system: "{count} HAOS system partitions hidden (simple mode, change it in the integration options).",
    network: "Network storage",
    backups: "Backups",
    backups_on_data: "On the data partition",
    backups_count: "{count} backups",
    backups_none: "No backups.",
    backups_unavailable: "Backup list unavailable.",
    backup_types: { full: "full", partial: "partial" },
    backup_name: "Name",
    backup_date: "Date",
    backup_type: "Type",
    backup_where: "Location",
    blocked:
      "The Supervisor blocks updates and backups: less than 2 GiB free on the data partition. See Settings → System → Repairs.",
    free: "free",
    units_button: "Units: {unit}",
    units_title: "Switch between GB (base 1000, like Home Assistant) and GiB (base 1024, like Proxmox)",
    note_dec:
      "Sizes in GB (base 1000: 1 GB = 1,000,000,000 bytes), like the rest of Home Assistant. " +
      "Proxmox and most hypervisors count in GiB (base 1024: 1 GiB = 1,073,741,824 bytes, about 7.4% more). " +
      "Example: {example}.",
    note_bin:
      "Sizes in GiB (base 1024), like Proxmox. " +
      "Home Assistant shows GB (base 1000): its figures look about 7.4% larger for the same capacity. " +
      "Example: {example}.",
    note_rounding: "Sizes are read to the byte; only the display is rounded.",
    roles: {
      boot: "Boot",
      kernel: "Kernel",
      system: "System",
      bootstate: "Boot state",
      overlay: "Overlay",
      data: "Data",
      data_orphan: "Old data",
      other: "Other",
      unallocated: "Unallocated",
    },
  },
};

const UNITS = {
  fr: { dec: ["o", "Ko", "Mo", "Go", "To"], bin: ["o", "Kio", "Mio", "Gio", "Tio"] },
  en: { dec: ["B", "kB", "MB", "GB", "TB"], bin: ["B", "KiB", "MiB", "GiB", "TiB"] },
};
const UNITS_KEY = "partition_map_units";

// Mode « simple » : rôles masqués dans le tableau (la barre reste complète)
const SYSTEM_ROLES = new Set(["boot", "kernel", "system", "bootstate", "overlay"]);

const num = (value, decimals, lang) => {
  const s = Number(value).toFixed(decimals);
  return lang === "fr" ? s.replace(".", ",") : s;
};

// binary = true : base 1024 (Gio, comme Proxmox) ; false : base 1000 (Go, comme HA)
const fmt = (bytes, binary = false, lang = "en") => {
  if (bytes == null) return "—";
  const base = binary ? 1024 : 1000;
  const units = (UNITS[lang] || UNITS.en)[binary ? "bin" : "dec"];
  let i = 0;
  let n = bytes;
  while (n >= base && i < units.length - 1) {
    n /= base;
    i++;
  }
  return `${num(n, n < 10 && i > 0 ? 2 : n < 100 && i > 0 ? 1 : 0, lang)} ${units[i]}`;
};

// Construction du DOM élément par élément : les données passent uniquement par
// textContent et les propriétés de style, jamais par innerHTML (règle du Hub SDR).
// h("div", { class: "card", style: { flex: 1 }, title: "…" }, enfant, "texte", …)
const h = (tag, props = {}, ...children) => {
  const el = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (value == null || value === false) continue;
    if (key === "class") el.className = value;
    else if (key === "style") for (const [k, v] of Object.entries(value)) el.style.setProperty(k, String(v));
    else if (key === "title") el.title = String(value);
    else el.setAttribute(key, String(value));
  }
  for (const child of children.flat(Infinity)) {
    if (child == null || child === false || child === "") continue;
    el.append(child instanceof Node ? child : String(child));
  }
  return el;
};

const STYLE = `
  :host { display:block; background:var(--primary-background-color); min-height:100vh; color:var(--primary-text-color); }
  :host([embedded]) { min-height:0; background:transparent; }
  .toolbar.embedded { background:transparent; color:var(--primary-text-color); height:auto;
    padding:16px 16px 0; max-width:1100px; margin:0 auto; justify-content:flex-end; box-sizing:border-box; }
  .toolbar { display:flex; align-items:center; gap:8px; height:56px; padding:0 12px;
    background:var(--app-header-background-color); color:var(--app-header-text-color, white);
    font-size:20px; }
  .toolbar .title { flex:1; }
  .toolbar button { background:transparent; border:1px solid currentColor; color:inherit;
    border-radius:4px; padding:6px 12px; cursor:pointer; font-size:14px; }
  .content { max-width:1100px; margin:0 auto; padding:16px; display:flex; flex-direction:column; gap:16px; }
  .card { background:var(--card-background-color); border-radius:var(--ha-card-border-radius, 12px);
    border:1px solid var(--divider-color); padding:16px; }
  .head { display:flex; justify-content:space-between; align-items:baseline; gap:8px; flex-wrap:wrap; margin-bottom:12px; }
  .head .dev { font-size:18px; font-weight:500; }
  .muted { color:var(--secondary-text-color); font-size:13px; }
  .badge { font-size:12px; padding:2px 8px; border-radius:10px; margin-left:6px;
    background:var(--secondary-background-color); color:var(--secondary-text-color); }
  .bar { display:flex; height:44px; border-radius:6px; overflow:hidden; gap:2px;
    background:var(--divider-color); padding:2px; }
  .seg { position:relative; min-width:8px; border-radius:3px; overflow:hidden; cursor:default;
    display:flex; align-items:center; padding:0 6px; font-size:12px; color:#fff; white-space:nowrap; }
  .seg .fill { position:absolute; inset:0 auto 0 0; background:rgba(0,0,0,.28); }
  .seg span { position:relative; overflow:hidden; text-overflow:ellipsis; }
  .seg.orphan { background-image:repeating-linear-gradient(45deg, rgba(255,255,255,.25) 0 6px, transparent 6px 12px); }
  .seg.gap { background:var(--card-background-color); color:var(--secondary-text-color);
    border:1px dashed var(--secondary-text-color); }
  .warn { margin-top:10px; font-size:13px; color:var(--error-color); }
  .warn.soft { color:var(--warning-color); }
  table { width:100%; border-collapse:collapse; margin-top:12px; font-size:13px; }
  th, td { text-align:left; padding:6px 8px; border-bottom:1px solid var(--divider-color); vertical-align:top; }
  th { color:var(--secondary-text-color); font-weight:500; }
  td.num, th.num { text-align:right; white-space:nowrap; }
  .dot { display:inline-block; width:10px; height:10px; border-radius:2px; margin-right:6px; vertical-align:-1px; }
  .dot.gap { background:transparent; border:1px dashed var(--secondary-text-color); box-sizing:border-box; }
  .legend { display:flex; flex-wrap:wrap; gap:12px; font-size:12px; color:var(--secondary-text-color); }
  .note { line-height:1.5; max-width:900px; }
  .mount { margin-top:12px; }
  .mount .head { margin-bottom:6px; }
  .hidden-note { margin-top:8px; }
  @media (max-width: 700px) { .hide-narrow { display:none; } }
`;

const roleColor = (role) => ROLE_COLORS[role] || ROLE_COLORS.other;

class PartitionMapPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._data = null;
    this._error = null;
    this._loading = false;
    try {
      this._binary = window.localStorage.getItem(UNITS_KEY) === "bin";
    } catch (err) {
      this._binary = false;
    }
  }

  get _lang() {
    const lang = (this._hass?.language || "en").split("-")[0];
    return UNITS[lang] ? lang : "en";
  }

  _fmt(bytes) {
    return fmt(bytes, this._binary, this._lang);
  }

  _fmtAlt(bytes) {
    return fmt(bytes, !this._binary, this._lang);
  }

  _unitLabel() {
    return UNITS[this._lang][this._binary ? "bin" : "dec"][3];
  }

  _toggleUnits() {
    this._binary = !this._binary;
    try {
      window.localStorage.setItem(UNITS_KEY, this._binary ? "bin" : "dec");
    } catch (err) {
      // stockage indisponible : le choix ne vaut que pour cette page
    }
    this._updateUnitsButton();
    this._renderContent();
  }

  _updateUnitsButton() {
    if (this._unitsButton) this._unitsButton.textContent = this._t.units_button.replace("{unit}", this._unitLabel());
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (this._menu) this._menu.hass = hass;
    if (first) {
      this._renderShell();
      this._load(false);
    }
  }

  set narrow(narrow) {
    this._narrow = narrow;
    if (this._menu) this._menu.narrow = narrow;
  }

  // Hub SDR (socle hub_sdr) : en mode intégré, le hub dessine la barre de titre
  // et le bouton de menu ; la page ne garde que ses boutons.
  set hub(hub) {
    const was = this._embedded;
    this._hub = hub;
    if (this._hass && was !== this._embedded) {
      this._renderShell();
      this._renderContent();
    }
  }

  get _embedded() {
    return Boolean(this._hub && this._hub.embedded);
  }

  // Page sans sections : rien à faire (contrat hub_sdr_api v1).
  set section(_section) {}

  get _t() {
    const lang = (this._hass?.language || "en").split("-")[0];
    return I18N[lang] || I18N.en;
  }

  async _load(refresh) {
    this._loading = true;
    this._error = null;
    this._renderContent();
    try {
      this._data = await this._hass.connection.sendMessagePromise({
        type: "partition_map/layout",
        refresh,
      });
    } catch (err) {
      this._error = err?.message || String(err);
    }
    this._loading = false;
    this._renderContent();
  }

  _renderShell() {
    const t = this._t;
    this._unitsButton = h("button", { title: t.units_title });
    this._unitsButton.addEventListener("click", () => this._toggleUnits());
    const refresh = h("button", {}, t.refresh);
    refresh.addEventListener("click", () => this._load(true));

    const toolbar = h("div", { class: this._embedded ? "toolbar embedded" : "toolbar" });
    if (this._embedded) {
      this._menu = null;
    } else {
      this._menu = document.createElement("ha-menu-button");
      this._menu.hass = this._hass;
      this._menu.narrow = this._narrow;
      toolbar.append(h("span", { class: "menu" }, this._menu), h("span", { class: "title" }, t.title));
    }
    toolbar.append(this._unitsButton, refresh);

    this._content = h("div", { class: "content" });
    this.shadowRoot.replaceChildren(h("style", {}, STYLE), toolbar, this._content);
    this.toggleAttribute("embedded", this._embedded);
    this._updateUnitsButton();
  }

  _renderContent() {
    const root = this._content;
    if (!root) return;
    const t = this._t;
    if (this._loading && !this._data) {
      root.replaceChildren(h("div", { class: "card muted" }, t.loading));
      return;
    }
    if (this._error) {
      root.replaceChildren(h("div", { class: "card warn" }, `${t.error} : ${this._error}`));
      return;
    }
    if (!this._data) return;

    const legend = h(
      "div",
      { class: "legend" },
      Object.entries(t.roles).map(([role, label]) =>
        h(
          "span",
          {},
          role === "unallocated"
            ? h("span", { class: "dot gap" })
            : h("span", { class: "dot", style: { background: roleColor(role) } }),
          label,
        ),
      ),
    );
    const updated = this._data.updated ? new Date(this._data.updated).toLocaleString(this._hass.language) : "";
    root.replaceChildren(
      this._data.supervisor_free_space ? h("div", { class: "card warn" }, `⚠ ${t.blocked}`) : null,
      ...this._data.disks.map((d) => this._disk(d)),
      this._mounts(),
      this._backups(),
      legend,
      this._unitsNote(),
      h("div", { class: "muted" }, `${t.updated} : ${updated}`),
    );
  }

  _unitsNote() {
    const t = this._t;
    const disk = this._data.disks?.[0];
    const example = disk ? `${disk.device} = ${fmt(disk.size, true, this._lang)} = ${fmt(disk.size, false, this._lang)}` : "";
    const note = (this._binary ? t.note_bin : t.note_dec).replace("{example}", example);
    return h("div", { class: "muted note" }, `ⓘ ${note} ${t.note_rounding}`);
  }

  _mounts() {
    const t = this._t;
    const mounts = Object.values(this._data.storages || {}).filter((s) => s.kind === "mount");
    if (!mounts.length) return null;
    const rows = mounts.map((m) => {
      const pct = m.percent ?? 0;
      const color = pct >= 95 ? "var(--error-color)" : pct >= 85 ? "var(--warning-color)" : ROLE_COLORS.data;
      const label = `${num(pct, 1, this._lang)} %`;
      return h(
        "div",
        { class: "mount" },
        h(
          "div",
          { class: "head" },
          h("span", {}, h("span", { class: "dev" }, m.id), " ", h("span", { class: "muted" }, m.mount_type || "")),
          h("span", {}, `${this._fmt(m.used_bytes)} / ${this._fmt(m.total_bytes)} · ${this._fmt(m.free_bytes)} ${t.free}`),
        ),
        h(
          "div",
          { class: "bar", title: label },
          h("div", { class: "seg", style: { flex: Math.max(pct, 0.5), "background-color": color } }, pct >= 10 ? h("span", {}, label) : null),
          h("div", { class: "seg gap", style: { flex: Math.max(100 - pct, 0.5) } }),
        ),
      );
    });
    return h("div", { class: "card" }, h("div", { class: "head" }, h("span", { class: "dev" }, t.network)), rows);
  }

  _backups() {
    const t = this._t;
    const backups = this._data.backups;
    const title = h("span", { class: "dev" }, t.backups);
    if (backups == null) {
      return h("div", { class: "card" }, h("div", { class: "head" }, title), h("div", { class: "muted" }, t.backups_unavailable));
    }
    if (!backups.length) {
      return h("div", { class: "card" }, h("div", { class: "head" }, title), h("div", { class: "muted" }, t.backups_none));
    }
    const where = (loc) => (loc === "" ? t.backups_on_data : loc);
    const rows = backups.map((b) =>
      h(
        "tr",
        {},
        h("td", {}, b.name),
        h("td", {}, new Date(b.date).toLocaleString(this._hass.language)),
        h("td", { class: "hide-narrow" }, t.backup_types[b.type] || b.type),
        h(
          "td",
          {},
          Object.entries(b.locations).map(([loc, size], i) => [
            i ? h("br") : null,
            `${where(loc)} · ${this._fmt(size)}`,
          ]),
        ),
      ),
    );
    return h(
      "div",
      { class: "card" },
      h(
        "div",
        { class: "head" },
        title,
        h(
          "span",
          {},
          `${t.backups_on_data}${this._lang === "fr" ? " : " : ": "}${this._fmt(this._data.local_backups_bytes ?? 0)} · `,
          h("span", { class: "muted" }, t.backups_count.replace("{count}", backups.length)),
        ),
      ),
      h(
        "table",
        {},
        h(
          "thead",
          {},
          h(
            "tr",
            {},
            h("th", {}, t.backup_name),
            h("th", {}, t.backup_date),
            h("th", { class: "hide-narrow" }, t.backup_type),
            h("th", {}, t.backup_where),
          ),
        ),
        h("tbody", {}, rows),
      ),
    );
  }

  _disk(d) {
    const t = this._t;
    const usage = this._data.storages?.data;
    const items = [
      ...d.partitions.map((p) => ({ kind: "part", start: p.start, size: p.size, p })),
      ...d.gaps.map((g) => ({ kind: "gap", start: g.start, size: g.size })),
    ].sort((a, b) => a.start - b.start);

    const segs = items.map((it) => {
      const grow = Math.max(it.size / d.size, 0.002);
      if (it.kind === "gap") {
        return h(
          "div",
          { class: "seg gap", style: { flex: grow }, title: `${t.unallocated} · ${this._fmt(it.size)}` },
          grow >= 0.05 ? h("span", {}, t.unallocated) : null,
        );
      }
      const p = it.p;
      let fill = null;
      if (p.role === "data" && usage?.total_bytes) {
        const pct = Math.min(100, (usage.used_bytes / usage.total_bytes) * 100);
        fill = h("div", { class: "fill", style: { width: `${pct.toFixed(1)}%` } });
      }
      const label = p.fs_label || p.part_name || p.device;
      return h(
        "div",
        {
          class: p.role === "data_orphan" ? "seg orphan" : "seg",
          style: { flex: grow, "background-color": roleColor(p.role) },
          title: `${p.device} · ${label} · ${this._fmt(p.size)}`,
        },
        fill,
        grow >= 0.05 ? h("span", {}, `${label} ${this._fmt(p.size)}`) : null,
      );
    });

    const simple = this._data.detail_level === "simple";
    const shown = simple ? d.partitions.filter((p) => !SYSTEM_ROLES.has(p.role)) : d.partitions;
    const hiddenCount = d.partitions.length - shown.length;
    const hiddenNote = hiddenCount
      ? h("div", { class: "muted hidden-note" }, t.hidden_system.replace("{count}", hiddenCount))
      : null;

    const rows = shown.map((p) => {
      const role = t.roles[p.role] || p.role;
      const slot = p.slot ? ` ${p.slot} · ${p.active ? t.active : t.inactive}` : "";
      const used = p.role === "data" && usage?.total_bytes ? this._fmt(usage.used_bytes) : "—";
      const mount = p.mount_points.length
        ? [p.mount_points[0], p.mount_points.length > 1 ? [" ", h("span", { class: "muted" }, `+${p.mount_points.length - 1}`)] : null]
        : h("span", { class: "muted" }, t.not_mounted);
      return h(
        "tr",
        {},
        h("td", {}, h("span", { class: "dot", style: { background: roleColor(p.role) } }), p.device),
        h(
          "td",
          {},
          p.part_name,
          p.fs_label && p.fs_label !== p.part_name ? [" ", h("span", { class: "muted" }, `(${p.fs_label})`)] : null,
        ),
        h("td", { class: "hide-narrow" }, p.fs_type || "—"),
        h("td", { class: "num" }, this._fmt(p.size)),
        h("td", { class: "num hide-narrow" }, used),
        h("td", {}, `${role}${slot}`),
        h("td", { class: "hide-narrow" }, mount),
      );
    });

    const orphanBytes = d.partitions.filter((p) => p.role === "data_orphan").reduce((s, p) => s + p.size, 0);
    const header = [
      [t.partition, ""],
      [t.name, ""],
      [t.fs, "hide-narrow"],
      [t.size, "num"],
      [t.used, "num hide-narrow"],
      [t.role, ""],
      [t.mount, "hide-narrow"],
    ].map(([label, cls]) => h("th", { class: cls || null }, label));

    return h(
      "div",
      { class: "card" },
      h(
        "div",
        { class: "head" },
        h(
          "span",
          {},
          h("span", { class: "dev" }, d.device),
          " ",
          h("span", { class: "muted" }, `${d.vendor ?? ""} ${d.model ?? ""} · ${d.serial ?? ""}`),
          d.is_boot ? h("span", { class: "badge" }, t.boot) : null,
          d.is_data ? h("span", { class: "badge" }, t.data) : null,
        ),
        h("span", {}, `${this._fmt(d.size)} `, h("span", { class: "muted" }, `(${this._fmtAlt(d.size)})`)),
      ),
      h("div", { class: "bar" }, segs),
      orphanBytes ? h("div", { class: "warn" }, `⚠ ${t.orphan_warning} : ${this._fmt(orphanBytes)}`) : null,
      d.unallocated ? h("div", { class: "warn soft" }, `${t.unalloc_warning} : ${this._fmt(d.unallocated)}`) : null,
      h("table", {}, h("thead", {}, h("tr", {}, header)), h("tbody", {}, rows)),
      hiddenNote,
    );
  }
}

customElements.define("partition-map-panel", PartitionMapPanel);
