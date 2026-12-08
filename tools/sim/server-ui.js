// A stand-in for @minecraft/server-ui. Forms are recorded in `shown` (action and message forms) and `modalShown`.
// The answers come from `script` (a button index, or a function of the form returning one; undefined cancels) and
// `modalScript` (form values, or a function of the form returning them).
export const script = []; export const shown = []; export const modalShown = [];
const answer = (queue, form) => { const s = queue.shift(); return typeof s === "function" ? s(form) : s; };
export class ActionFormData { constructor() { this.b = []; this.icons = []; this.parts = []; }
  title(t) { this.t = t; return this; } body(t) { this.bd = t; return this; }
  button(t, icon) { this.b.push(t); this.icons.push(icon); this.parts.push({ kind: "button", text: t }); return this; }
  header(t) { this.parts.push({ kind: "header", text: t }); return this; } label(t) { this.parts.push({ kind: "label", text: t }); return this; }
  divider() { this.parts.push({ kind: "divider" }); return this; }
  show() { const form = { title: this.t, body: this.bd, buttons: this.b, icons: this.icons, parts: this.parts }; shown.push(form); const s = answer(script, form);
    if (typeof s === "number" && s < 0) { script.length = 0; return Promise.reject(new Error(`no such button on "${this.t}": ${JSON.stringify(this.b)}`)); }
    return Promise.resolve(s === undefined ? { canceled: true } : { canceled: false, selection: s }); } }
export class MessageFormData { title(t) { this.t = t; return this; } body(t) { this.bd = t; return this; } button1(t) { this.b1 = t; return this; } button2(t) { this.b2 = t; return this; }
  show() { const form = { title: this.t, body: this.bd, buttons: [this.b1, this.b2] }; shown.push(form); const s = answer(script, form); return Promise.resolve(s === undefined ? { canceled: true } : { canceled: false, selection: s }); } }
export const modalScript = [];
export class ModalFormData { constructor() { this.c = []; }
  title(t) { this.t = t; return this; } textField(l, p, o) { this.c.push({ kind: "text", label: l, options: o }); return this; }
  dropdown(l, items, o) { this.c.push({ kind: "dropdown", label: l, items, options: o }); return this; }
  slider(l, min, max, o) { this.c.push({ kind: "slider", label: l, min, max, options: o }); return this; }
  toggle(l, o) { this.c.push({ kind: "toggle", label: l, options: o }); return this; }
  submitButton(t) { this.submit = t; return this; } header() { return this; } label() { return this; } divider() { return this; }
  show() { const form = { title: this.t, controls: this.c }; modalShown.push(form); const v = answer(modalScript, form);
    return Promise.resolve(v === undefined ? { canceled: true } : { canceled: false, formValues: v }); } }
