/* MedAI v2 assessment workspace - vanilla JS, builds to medai/CONTRACT.md */
(function () {
  'use strict';
  var API = '/api/v2';
  var LS_KEY = 'medai.v2.session';
  var S = {
    session: null, profile: null, tree: [], assessments: {}, registry: {},
    extracted: [], obsMap: {}, currentAid: null, specialty: null, lastResult: null, lastElig: null
  };

  // ---------- helpers ----------
  function $(id) { return document.getElementById(id); }
  function esc(v) {
    return String(v == null ? '' : v).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function el(tag, attrs, html) {
    var e = document.createElement(tag);
    if (attrs) Object.keys(attrs).forEach(function (k) { e.setAttribute(k, attrs[k]); });
    if (html != null) e.innerHTML = html;
    return e;
  }
  function loading(msg) { return '<span class="spinner" aria-hidden="true"></span>' + esc(msg || 'Loading'); }
  function errHtml(msg) { return '<div class="err">' + esc(msg) + '</div>'; }
  function fmtDate(d) { var m = /^(\d{4})-(\d{2})-(\d{2})/.exec(d || ''); return m ? m[3] + '/' + m[2] : (d || ''); }
  function fmtDateTime(d) { try { return new Date(d).toLocaleString(); } catch (e) { return d || ''; } }
  function list(arr) {
    if (!arr || !arr.length) return '';
    return '<ul class="clean">' + arr.map(function (x) { return '<li>' + esc(typeof x === 'string' ? x : JSON.stringify(x)) + '</li>'; }).join('') + '</ul>';
  }
  function bmName(id) { var b = S.registry[id]; return (b && b.name) || id; }
  function numOrNull(v) { return v === '' || v == null ? null : Number(v); }
  function round(v) {
    if (v == null || !isFinite(v)) return v;
    var a = Math.abs(v), d = a >= 100 ? 0 : a >= 10 ? 1 : a >= 1 ? 2 : 3;
    return Math.round(v * Math.pow(10, d)) / Math.pow(10, d);
  }
  function friendly(status, detail) {
    if (status === 401) return 'Your session key was not accepted. End the session and start a new one.';
    if (status === 404) return detail || 'Not found. This feature may not be available yet.';
    if (status === 409) return detail || 'Some required values are missing.';
    if (status === 413) return 'The file is too large.';
    if (status === 415) return 'This file type is not supported.';
    if (status === 422) return 'Some values are invalid: ' + (detail || 'check your input.');
    if (status >= 500) return 'The server had a problem (' + status + '). Try again shortly.' + (detail ? ' ' + detail : '');
    return detail || ('Request failed (' + status + ').');
  }
  function api(path, opts) {
    opts = opts || {};
    var headers = {};
    if (S.session && S.session.token) headers['X-Patient-Token'] = S.session.token;
    var body = opts.body;
    if (body && !(body instanceof FormData)) { headers['Content-Type'] = 'application/json'; body = JSON.stringify(body); }
    return fetch(API + path, { method: opts.method || 'GET', headers: headers, body: body }).then(function (r) {
      return r.text().then(function (t) {
        var data = null;
        try { data = t ? JSON.parse(t) : null; } catch (e) { data = null; }
        if (!r.ok) {
          var d = data && data.detail;
          if (d && typeof d === 'object' && !Array.isArray(d)) d = d.message || d.reason || 'Request could not be completed.';
          if (Array.isArray(d)) d = d.map(function (x) { return (x.loc ? x.loc.slice(-1)[0] + ': ' : '') + x.msg; }).join('; ');
          var err = new Error(friendly(r.status, typeof d === 'string' ? d : null));
          err.status = r.status; err.data = data;
          throw err;
        }
        return data;
      });
    }, function () { throw new Error('Cannot reach the server. Check that the MedAI gateway is running.'); });
  }
  function pp(path) { return '/patients/' + encodeURIComponent(S.session.patient_id) + path; }
  function showGlobal(msg) { $('globalMsg').innerHTML = msg ? errHtml(msg) : ''; }

  // ---------- units & reference ranges (registry: units.canonical/accepted/conversions, reference_ranges[]) ----------
  function canonUnit(bid) { var b = S.registry[bid]; return (b && b.units && b.units.canonical) || ''; }
  function unitOptions(bid, preferred) {
    var b = S.registry[bid] || {}, u = b.units || {}, opts = [];
    if (u.canonical) opts.push(u.canonical);
    Object.keys(u.conversions || {}).forEach(function (k) { if (opts.indexOf(k) < 0) opts.push(k); });
    if (preferred && opts.indexOf(preferred) < 0) opts.push(preferred);
    return opts;
  }
  // convert value between units via the canonical unit; null if not convertible
  function convert(bid, v, from, to) {
    if (v == null || !isFinite(v)) return null;
    if (!from || !to || from === to) return v;
    var u = (S.registry[bid] || {}).units || {}, conv = u.conversions || {}, c = u.canonical, x = v;
    if (from !== c) { var f = conv[from]; if (!f) return null; x = f.op === 'divide' ? v * f.factor : v / f.factor; }
    if (to === c) return x;
    var t = conv[to]; if (!t) return null;
    return t.op === 'divide' ? x / t.factor : x * t.factor;
  }
  function demographics() {
    var age = null, sex = null;
    var ga = document.querySelector('[data-prof="age"]'), gs = document.querySelector('[data-prof="sex"]');
    if (ga && ga.value !== '') age = Number(ga.value);
    if (gs && gs.value) sex = gs.value;
    if (age == null && $('pf_age').value !== '') age = Number($('pf_age').value);
    if (!sex && $('pf_sex').value) sex = $('pf_sex').value;
    var p = S.profile || {};
    if (age == null && p.age != null) age = Number(p.age);
    if (!sex && p.sex) sex = p.sex;
    return { age: age, sex: sex };
  }
  // best-matching reference range in canonical unit, or null
  function refRange(bid) {
    var b = S.registry[bid]; if (!b || !b.reference_ranges || !b.reference_ranges.length) return null;
    var d = demographics();
    var rs = b.reference_ranges.filter(function (r) { return r.low != null || r.high != null; });
    if (!rs.length) return null;
    function ageOk(r) { return d.age == null || ((r.age_min == null || d.age >= r.age_min) && (r.age_max == null || d.age < r.age_max || (r.age_max >= 120 && d.age <= 120))); }
    function sexOk(r) {
      if (r.sex === 'children') return d.age != null && d.age < 18;
      return !r.sex || r.sex === 'all' || (d.sex ? r.sex === d.sex : false);
    }
    var pick = rs.filter(function (r) { return sexOk(r) && ageOk(r); })[0]
      || rs.filter(function (r) { return (!r.sex || r.sex === 'all') && ageOk(r); })[0]
      || rs.filter(function (r) { return !r.sex || r.sex === 'all'; })[0];
    if (!pick) { // only sex-specific ranges exist and sex is unknown: report both, never guess
      var m = rs.filter(function (r) { return r.sex === 'male' && ageOk(r); })[0], f = rs.filter(function (r) { return r.sex === 'female' && ageOk(r); })[0];
      return (m || f) ? { needsSex: true, male: m, female: f, unit: (m || f).unit || b.units.canonical } : null;
    }
    return { low: pick.low, high: pick.high, unit: pick.unit || b.units.canonical, sexSpecific: pick.sex === 'male' || pick.sex === 'female' };
  }
  function rangeIn(bid, unit) {
    var r = refRange(bid); if (!r) return null;
    if (r.needsSex) {
      var cv = function (x) { if (!x) return null; var lo = x.low != null ? convert(bid, x.low, x.unit || r.unit, unit) : null, hi = x.high != null ? convert(bid, x.high, x.unit || r.unit, unit) : null; return { low: lo, high: hi, unit: unit }; };
      return { needsSex: true, male: cv(r.male), female: cv(r.female), unit: unit };
    }
    var lo = r.low != null ? convert(bid, r.low, r.unit, unit) : null;
    var hi = r.high != null ? convert(bid, r.high, r.unit, unit) : null;
    if ((r.low != null && lo == null) || (r.high != null && hi == null)) return null;
    return { low: lo, high: hi, unit: unit, sexSpecific: r.sexSpecific };
  }
  function rangeText(r) {
    if (!r) return null;
    if (r.needsSex) return [r.male ? 'men ' + rangeText(r.male) : '', r.female ? 'women ' + rangeText(r.female) : ''].filter(Boolean).join('; ') + ' (set sex for one range)';
    if (r.low != null && r.high != null) return round(r.low) + '–' + round(r.high) + ' ' + r.unit;
    if (r.high != null) return '< ' + round(r.high) + ' ' + r.unit;
    return '> ' + round(r.low) + ' ' + r.unit;
  }
  function statusOf(v, r) {
    if (v == null || !isFinite(v) || !r || r.needsSex) return null;
    if (r.low != null && v < r.low) return 'low';
    if (r.high != null && v > r.high) return 'high';
    return 'normal';
  }
  function sampleValue(r) {
    if (!r || r.needsSex) return null;
    if (r.low != null && r.high != null) return round((r.low + r.high) / 2);
    if (r.high != null) return round(r.high * 0.85);
    return round(r.low * 1.2);
  }
  // position (0..100) of v on a bar where normal band spans 25%..75%
  function barPos(v, r) {
    var lo = r.low, hi = r.high;
    if (lo == null) lo = hi != null ? 0 : v;
    if (hi == null) hi = lo * 2 || 1;
    var span = (hi - lo) || 1, p = 25 + ((v - lo) / span) * 50;
    return Math.max(2, Math.min(98, p));
  }

  // ---------- stepper ----------
  function updateStepper() {
    var step = !S.session ? 1 : S.lastResult && !$('resultCard').hidden ? 4 : S.currentAid ? 3 : 2;
    document.querySelectorAll('#stepper li').forEach(function (li) {
      var n = +li.dataset.step;
      li.classList.toggle('done', n < step); li.classList.toggle('current', n === step);
      if (n === step) li.setAttribute('aria-current', 'step'); else li.removeAttribute('aria-current');
    });
  }

  // ---------- session ----------
  function loadSession() {
    try { var s = JSON.parse(localStorage.getItem(LS_KEY) || 'null'); if (s && /^p_[0-9a-f]{12}$/.test(s.patient_id) && s.token) return s; } catch (e) {}
    return null;
  }
  function setSession(s) {
    S.session = s;
    if (s) localStorage.setItem(LS_KEY, JSON.stringify(s)); else localStorage.removeItem(LS_KEY);
    $('sessionNone').hidden = !!s; $('sessionActive').hidden = !s; $('workspace').hidden = !s;
    if (s) {
      $('pidName').textContent = s.display_name || 'Patient';
      $('pidLabel').textContent = 'Session ' + s.patient_id;
      $('avatar').textContent = (s.display_name || 'P').trim().charAt(0).toUpperCase();
      onSessionReady();
    }
    updateStepper();
  }
  $('createForm').addEventListener('submit', function (e) {
    e.preventDefault();
    var name = $('displayName').value.trim(); if (!name) return;
    var btn = e.target.querySelector('button'); btn.disabled = true;
    api('/patients', { method: 'POST', body: { display_name: name } }).then(function (r) {
      setSession({ patient_id: r.patient_id, token: r.token, display_name: name }); showGlobal('');
    }).catch(function (err) { showGlobal(err.message); }).then(function () { btn.disabled = false; });
  });
  $('endSession').addEventListener('click', function () {
    if (confirm('End this session? The access key will be removed from this browser.')) { setSession(null); location.reload(); }
  });
  function onSessionReady() {
    loadProfile().then(function () { return loadObservations(); }).then(function () { renderAllBiomarkers(); if (S.currentAid) selectAssessment(S.currentAid); });
    loadAvailable(); loadHistory();
  }

  // ---------- profile ----------
  function loadProfile() {
    return api(pp('/profile')).then(function (p) {
      S.profile = p || {};
      $('pf_age').value = p && p.age != null ? p.age : '';
      $('pf_sex').value = (p && p.sex) || '';
      $('pf_height').value = p && p.height_cm != null ? p.height_cm : '';
      $('pf_weight').value = p && p.weight_kg != null ? p.weight_kg : '';
    }).catch(function (err) {
      if (err.status === 401 || err.status === 404) { showGlobal('The saved session is no longer valid. Start a new session.'); setSession(null); }
      else $('profileMsg').textContent = err.message;
    });
  }
  $('profileForm').addEventListener('submit', function (e) {
    e.preventDefault();
    var body = { age: numOrNull($('pf_age').value), sex: $('pf_sex').value || null,
      height_cm: numOrNull($('pf_height').value), weight_kg: numOrNull($('pf_weight').value) };
    $('profileMsg').innerHTML = loading('Saving');
    api(pp('/profile'), { method: 'PATCH', body: body }).then(function (p) {
      S.profile = p || body; $('profileMsg').textContent = 'Profile saved.';
      refreshAfterDataChange();
    }).catch(function (err) { $('profileMsg').textContent = err.message; });
  });

  // ---------- observations ----------
  function loadObservations() {
    return api(pp('/observations')).then(function (r) {
      var obs = (r && r.observations) || (Array.isArray(r) ? r : []);
      var map = {};
      obs.forEach(function (o) {
        if (o.status !== 'confirmed') return;
        var cur = map[o.biomarker_id], k = (o.collected_at || '') + (o.created_at || '');
        if (!cur || k > (cur.collected_at || '') + (cur.created_at || '')) map[o.biomarker_id] = o;
      });
      S.obsMap = map;
      var pending = obs.filter(function (o) { return o.status === 'extracted'; });
      if (pending.length && !S.extracted.length) { S.extracted = pending.map(function (o) { return { obs: o, state: 'pending', edit: {} }; }); renderReview(); }
    }).catch(function () { S.obsMap = {}; });
  }

  // ---------- upload ----------
  var dz = $('dropZone'), fi = $('fileInput'), OK_EXT = /\.(pdf|png|jpe?g|csv|xlsx)$/i;
  dz.addEventListener('click', function () { fi.click(); });
  dz.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); fi.click(); } });
  ['dragenter', 'dragover'].forEach(function (t) { dz.addEventListener(t, function (e) { e.preventDefault(); dz.classList.add('over'); }); });
  ['dragleave', 'drop'].forEach(function (t) { dz.addEventListener(t, function (e) { e.preventDefault(); dz.classList.remove('over'); }); });
  dz.addEventListener('drop', function (e) { if (e.dataTransfer.files[0]) upload(e.dataTransfer.files[0]); });
  fi.addEventListener('change', function () { if (fi.files[0]) upload(fi.files[0]); fi.value = ''; });
  function upload(file) {
    var st = $('uploadStatus');
    if (!OK_EXT.test(file.name)) { st.innerHTML = errHtml('This file type is not supported. Upload a PDF, PNG, JPG, CSV or XLSX file.'); return; }
    st.innerHTML = loading('Reading "' + file.name + '"');
    var fd = new FormData(); fd.append('file', file);
    api(pp('/documents'), { method: 'POST', body: fd }).then(function (r) {
      var obs = (r && r.observations) || [], warn = (r && r.warnings) || [];
      var html = '<div class="okbox">Found ' + obs.length + ' value(s) in "' + esc(file.name) + '". Check them below, then confirm.</div>';
      if (warn.length) html += '<div class="warnbox"><b>Extraction warnings</b>' + list(warn) + '</div>';
      if (!obs.length) html += '<div class="note">No values could be read. Enter values in the assessment form instead.</div>';
      st.innerHTML = html;
      S.extracted = obs.map(function (o) { return { obs: o, state: 'pending', edit: {} }; });
      renderReview();
    }).catch(function (err) { st.innerHTML = errHtml(err.message); });
  }
  function confPill(c) {
    if (c == null) return '<span class="pill p-info">n/a</span>';
    var cls = c >= 0.85 ? 'p-ok' : c >= 0.6 ? 'p-mid' : 'p-bad', lbl = c >= 0.85 ? 'High' : c >= 0.6 ? 'Medium' : 'Low';
    return '<span class="pill ' + cls + '" title="Extraction confidence">' + lbl + ' ' + Math.round(c * 100) + '%</span>';
  }
  function refText(o) {
    if (o.ref_text) return o.ref_text;
    if (o.ref_low != null || o.ref_high != null) return (o.ref_low != null ? o.ref_low : '') + '–' + (o.ref_high != null ? o.ref_high : '');
    return '';
  }
  function renderReview() {
    var tb = $('reviewTable').querySelector('tbody');
    tb.innerHTML = '';
    $('reviewWrap').hidden = !S.extracted.length;
    S.extracted.forEach(function (row, i) {
      var o = row.obs, src = o.source || {};
      var tr = el('tr', { 'class': row.state === 'rejected' ? 'rejected' : '' });
      var val = row.edit.value != null ? row.edit.value : (o.value != null ? o.value : (o.value_text || ''));
      var unit = row.edit.unit != null ? row.edit.unit : (o.unit || '');
      var ref = refText(o) || (o.biomarker_id ? rangeText(rangeIn(o.biomarker_id, o.unit || canonUnit(o.biomarker_id))) : '') || 'range not available';
      var srcTxt = src.type === 'document' ? ('Report' + (src.page ? ', page ' + src.page : '')) : (src.type || '');
      tr.innerHTML =
        '<td><input type="checkbox" class="sel" data-i="' + i + '" aria-label="Select ' + esc(o.raw_name || o.biomarker_id) + '"' +
          (row.state !== 'pending' ? ' disabled' : (row.selected !== false && o.biomarker_id ? ' checked' : '')) + '></td>' +
        '<td>' + (o.biomarker_id ? esc(bmName(o.biomarker_id)) : '<em>Not recognised</em>') + '<div class="muted small">' + esc(o.raw_name || '') + '</div></td>' +
        '<td>' + (row.editing ? '<input data-f="value" data-i="' + i + '" value="' + esc(val) + '" aria-label="Value">' : '<b>' + esc(val) + '</b>') + '</td>' +
        '<td>' + (row.editing ? '<input data-f="unit" data-i="' + i + '" value="' + esc(unit) + '" aria-label="Unit">' : esc(unit)) + '</td>' +
        '<td>' + esc(ref) + (o.ref_source ? '<div class="muted small">' + esc(o.ref_source) + '</div>' : '') + '</td>' +
        '<td>' + confPill(src.confidence) + '</td>' +
        '<td><span title="' + esc(src.raw_text || '') + '">' + esc(srcTxt) + '</span>' + (o.collected_at ? '<div class="muted small">' + esc(fmtDate(o.collected_at)) + '</div>' : '') + '</td>' +
        '<td>' + (row.state === 'confirmed' ? '<span class="pill p-ok">Confirmed</span>' :
          '<button type="button" class="btn ghost sm" data-act="edit" data-i="' + i + '">' + (row.editing ? 'Done' : 'Edit') + '</button> ' +
          '<button type="button" class="btn ghost sm" data-act="' + (row.state === 'rejected' ? 'restore' : 'reject') + '" data-i="' + i + '">' + (row.state === 'rejected' ? 'Restore' : 'Reject') + '</button>') + '</td>';
      tb.appendChild(tr);
    });
  }
  $('reviewTable').addEventListener('click', function (e) {
    var b = e.target.closest('button[data-act]'); if (!b) return;
    var row = S.extracted[+b.dataset.i];
    if (b.dataset.act === 'edit') row.editing = !row.editing;
    if (b.dataset.act === 'reject') { row.state = 'rejected'; row.selected = false; }
    if (b.dataset.act === 'restore') { row.state = 'pending'; row.selected = true; }
    renderReview();
  });
  $('reviewTable').addEventListener('input', function (e) { var t = e.target; if (t.dataset.f) S.extracted[+t.dataset.i].edit[t.dataset.f] = t.value; });
  $('reviewTable').addEventListener('change', function (e) {
    var t = e.target;
    if (t.classList.contains('sel')) S.extracted[+t.dataset.i].selected = t.checked;
    if (t.id === 'selAll') { S.extracted.forEach(function (r) { if (r.state === 'pending') r.selected = t.checked; }); renderReview(); }
  });
  $('confirmSel').addEventListener('click', function () {
    var ids = [], corrections = {};
    S.extracted.forEach(function (r) {
      if (r.state !== 'pending' || r.selected === false || !r.obs.biomarker_id) return;
      ids.push(r.obs.id);
      var c = {};
      if (r.edit.value != null && r.edit.value !== String(r.obs.value != null ? r.obs.value : (r.obs.value_text || ''))) {
        var n = Number(r.edit.value);
        if (r.edit.value.trim() !== '' && isFinite(n)) { c.value = n; c.value_text = null; } else c.value_text = r.edit.value;
      }
      if (r.edit.unit != null && r.edit.unit !== (r.obs.unit || '')) c.unit = r.edit.unit;
      if (Object.keys(c).length) corrections[r.obs.id] = c;
    });
    if (!ids.length) { $('confirmMsg').textContent = 'Nothing selected. Values we could not recognise cannot be confirmed.'; return; }
    $('confirmMsg').innerHTML = loading('Confirming');
    api(pp('/observations/confirm'), { method: 'POST', body: { ids: ids, corrections: Object.keys(corrections).length ? corrections : null } }).then(function () {
      S.extracted.forEach(function (r) { if (ids.indexOf(r.obs.id) >= 0) r.state = 'confirmed'; });
      $('confirmMsg').textContent = ids.length + ' value(s) confirmed.';
      renderReview(); refreshAfterDataChange();
    }).catch(function (err) { $('confirmMsg').textContent = err.message; });
  });
  function refreshAfterDataChange() {
    return loadObservations().then(function () { renderAllBiomarkers(); if (S.currentAid) selectAssessment(S.currentAid); loadAvailable(); });
  }

  // ---------- classification: specialty cards + cascade ----------
  var SPEC_STYLE = {
    endocrinology: ['#D9822B', 'M12 3c3 4 6 7 6 11a6 6 0 0 1-12 0c0-4 3-7 6-11z'],
    hepatology_gi: ['#8A5A44', 'M5 8c0-3 4-5 8-4s6 4 5 8-4 8-9 7-4-6-4-11z'],
    nephrology: ['#3B6FB6', 'M9 4C5 4 4 9 5 13s4 7 6 5 0-5 1-7 3-3 2-5-3-2-5-2zM16 6c3 1 4 6 2 10'],
    cardiology: ['#C93A50', 'M12 20s-7-4.5-7-10a4 4 0 0 1 7-2.5A4 4 0 0 1 19 10c0 5.5-7 10-7 10z'],
    hematology: ['#A3243B', 'M12 3s6 7 6 11a6 6 0 0 1-12 0c0-4 6-11 6-11z'],
    immunology_rheumatology: ['#6D4BB0', 'M12 3l7 3v6c0 4-3 7-7 9-4-2-7-5-7-9V6z'],
    oncology: ['#5B6B76', 'M12 4a8 8 0 1 0 0 16 8 8 0 0 0 0-16zm0 4v4l3 2'],
    nutrition: ['#3E8E41', 'M6 18C6 10 11 5 19 5c0 8-5 13-13 13zm0 0l6-6'],
    geroscience: ['#0E7C7B', 'M12 4a8 8 0 1 0 8 8M12 8v4h4']
  };
  function arr(x) {
    if (!x) return [];
    if (Array.isArray(x)) return x;
    return Object.keys(x).map(function (k) { var v = x[k]; return (v && typeof v === 'object' && !Array.isArray(v)) ? Object.assign({ id: k }, v) : { id: k, assessments: v }; });
  }
  function label(n) { return n.name || n.label || String(n.id || '').replace(/[_.]/g, ' '); }
  function normaliseTree(c) {
    return arr(c && (c.specialties || c)).map(function (s) {
      var conds = [], subs = arr(s.subspecialties);
      function push(l, prefix) {
        arr(l).forEach(function (cn) {
          conds.push({ id: (prefix ? prefix + '/' : '') + cn.id, name: label(cn), assessments: arr(cn.assessments).map(function (a) { return typeof a === 'string' ? a : a.id; }) });
        });
      }
      subs.forEach(function (sb) { push(sb.conditions, sb.id); });
      push(s.conditions, '');
      return { id: s.id, name: label(s), conditions: conds };
    });
  }
  function fillSelect(sel, items, placeholder) {
    sel.innerHTML = '';
    if (items.length !== 1) sel.appendChild(el('option', { value: '' }, esc(placeholder)));
    items.forEach(function (it) { sel.appendChild(el('option', { value: it.id }, esc(it.name))); });
    if (items.length === 1) sel.value = items[0].id;
  }
  function renderSpecCards() {
    var box = $('specCards');
    box.innerHTML = S.tree.map(function (s, i) {
      var st = SPEC_STYLE[s.id] || ['#0E7C7B', 'M12 4v16M4 12h16'];
      var n = s.conditions.reduce(function (t, c) { return t + c.assessments.length; }, 0);
      return '<button type="button" class="spec" role="radio" aria-checked="false" tabindex="' + (i ? -1 : 0) + '" data-spec="' + esc(s.id) + '" style="--c:' + st[0] + '">' +
        '<span class="ic" aria-hidden="true"><svg width="20" height="20" viewBox="0 0 24 24"><path d="' + st[1] + '" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg></span>' +
        '<b>' + esc(s.name) + '</b><span>' + n + ' assessment' + (n === 1 ? '' : 's') + '</span></button>';
    }).join('');
  }
  function markSpecCard() {
    var id = $('selSpec').value, any = false;
    document.querySelectorAll('.spec').forEach(function (b) {
      var on = b.dataset.spec === id; any = any || on;
      b.setAttribute('aria-checked', String(on)); b.tabIndex = on ? 0 : -1;
    });
    if (!any && document.querySelector('.spec')) document.querySelector('.spec').tabIndex = 0;
  }
  $('specCards').addEventListener('click', function (e) {
    var b = e.target.closest('.spec'); if (!b) return;
    $('selSpec').value = b.dataset.spec; onSpec();
  });
  $('specCards').addEventListener('keydown', function (e) {
    var cards = Array.prototype.slice.call(document.querySelectorAll('.spec')), i = cards.indexOf(document.activeElement);
    if (i < 0) return;
    var k = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key];
    if (k) { e.preventDefault(); var n = cards[(i + k + cards.length) % cards.length]; n.focus(); n.click(); }
  });
  function loadClassification() {
    return Promise.all([
      api('/classification'),
      api('/assessments').catch(function () { return []; }),
      api('/registry/biomarkers').catch(function () { return []; })
    ]).then(function (r) {
      S.tree = normaliseTree(r[0]);
      arr(r[1] && (r[1].assessments || r[1])).forEach(function (a) { if (a && a.id) S.assessments[a.id] = a; });
      arr(r[2] && (r[2].biomarkers || r[2])).forEach(function (b) { if (b && b.id) S.registry[b.id] = b; });
      $('selSpec').innerHTML = '<option value=""></option>' + S.tree.map(function (s) { return '<option value="' + esc(s.id) + '">' + esc(s.name) + '</option>'; }).join('');
      renderSpecCards();
      onSpec();
    }).catch(function (err) { $('assessInfo').innerHTML = errHtml('The assessment catalogue is unavailable: ' + err.message); });
  }
  function curSpec() { var id = $('selSpec').value; return S.tree.filter(function (s) { return s.id === id; })[0]; }
  function curCond() { var s = curSpec(), id = $('selCond').value; return s && s.conditions.filter(function (c) { return c.id === id; })[0]; }
  function onSpec() {
    var s = curSpec(); S.specialty = s ? s.id : null;
    markSpecCard();
    fillSelect($('selCond'), s ? s.conditions : [], 'Select a condition');
    $('wrapCond').hidden = !s || s.conditions.length <= 1;
    onCond();
  }
  function onCond() {
    var c = curCond();
    var items = c ? c.assessments.map(function (aid) { return { id: aid, name: (S.assessments[aid] && S.assessments[aid].name) || aid }; }) : [];
    fillSelect($('selAssess'), items, 'Select an assessment');
    $('wrapAssess').hidden = !c || items.length <= 1;
    onAssess();
  }
  function onAssess() { var aid = $('selAssess').value; if (aid) selectAssessment(aid); else clearAssessment(); }
  $('selCond').addEventListener('change', onCond);
  $('selAssess').addEventListener('change', onAssess);
  function clearAssessment() {
    S.currentAid = null; $('assessInfo').innerHTML = ''; $('inputsForm').hidden = true; $('eligBox').innerHTML = ''; $('runBtn').disabled = true;
    updateStepper();
  }
  function selectAssessment(aid) {
    var prev = S.currentAid; S.currentAid = aid;
    var p = S.assessments[aid] && S.assessments[aid].required ? Promise.resolve(S.assessments[aid]) : api('/assessments/' + encodeURIComponent(aid));
    return p.then(function (a) {
      S.assessments[aid] = a;
      if (S.currentAid !== aid) return;
      $('assessInfo').innerHTML = '<p class="sub" style="margin-top:16px"><b>' + esc(a.name) + '.</b> ' + esc(a.description || '') + '</p>' +
        (a.clinical_review_status === 'unreviewed' ? '<div class="note">This assessment configuration has not yet been clinically reviewed.</div>' : '') +
        (a.output_type === 'unsupported' ? '<div class="warnbox">No validated model or formula exists for this assessment. You can still see what information is available.</div>' : '');
      var keep = prev === aid ? collectForm() : null;
      renderForm(a, keep);
      $('runBtn').disabled = false;
      updateStepper();
      loadEligibility(aid);
    }).catch(function (err) { $('assessInfo').innerHTML = errHtml(err.message); });
  }

  // ---------- dynamic form ----------
  var GENERAL = {
    age: { label: 'Age', unit: 'years', profile: 'age' }, sex: { label: 'Sex', profile: 'sex' },
    height: { label: 'Height', unit: 'cm', profile: 'height_cm' }, height_cm: { label: 'Height', unit: 'cm', profile: 'height_cm' },
    weight: { label: 'Weight', unit: 'kg', profile: 'weight_kg' }, weight_kg: { label: 'Weight', unit: 'kg', profile: 'weight_kg' }
  };
  function sharedCounts() {
    var counts = {};
    Object.keys(S.assessments).forEach(function (k) {
      var x = S.assessments[k]; (x.required || []).concat(x.optional || []).forEach(function (b) { counts[b] = (counts[b] || 0) + 1; });
    });
    return counts;
  }
  function fieldHtml(bid, a, required, keep) {
    var o = S.obsMap[bid];
    var pref = (a.units && a.units[bid]) || (o && o.unit) || canonUnit(bid);
    var opts = unitOptions(bid, pref);
    var unit = keep && keep[bid] ? keep[bid].unit : pref;
    var val = o ? (o.value != null ? o.value : (o.value_text || '')) : '';
    var origUnit = o ? (o.unit || unit) : unit;
    if (o && o.value != null && o.unit && o.unit !== unit) { var cv = convert(bid, o.value, o.unit, unit); if (cv != null) { val = round(cv); origUnit = unit; } }
    if (keep && keep[bid] && keep[bid].value !== '') val = keep[bid].value;
    var tag = o ? (o.source && o.source.type === 'document' ? '<span class="tag">from report ' + esc(fmtDate(o.collected_at)) + '</span>' : '<span class="tag">saved ' + esc(fmtDate(o.collected_at)) + '</span>') : '';
    var id = 'f_' + bid.replace(/[^\w-]/g, '_');
    var unitCtl = opts.length > 1
      ? '<select class="unit" data-unit-for="' + esc(bid) + '" aria-label="Unit for ' + esc(bmName(bid)) + '">' + opts.map(function (u) { return '<option' + (u === unit ? ' selected' : '') + '>' + esc(u) + '</option>'; }).join('') + '</select>'
      : (unit ? '<span class="suffix">' + esc(unit) + '</span>' : '');
    return '<div class="bm field' + (keep && keep[bid] && keep[bid].sample ? ' is-filled' : '') + '" data-bm="' + esc(bid) + '">' +
      '<label for="' + id + '" class="lab">' + esc(bmName(bid)) + (required ? ' <span class="tag req" aria-hidden="true">*</span><span class="sr">(required)</span>' : '') + tag +
      '<span class="tag filled"' + (keep && keep[bid] && keep[bid].sample ? '' : ' hidden') + '>normal-range</span></label>' +
      '<div class="inwrap"><input id="' + id + '" data-bid="' + esc(bid) + '" data-orig="' + esc(val) + '" data-orig-unit="' + esc(origUnit) + '" value="' + esc(val) + '" inputmode="decimal" aria-describedby="' + id + '_h"' + (required ? ' aria-required="true"' : '') + '>' + unitCtl + '</div>' +
      '<div class="hint" id="' + id + '_h"><span class="rng"></span><span class="status st-none" aria-live="polite"></span></div><div class="mini" hidden><i></i></div></div>';
  }
  function fieldUnit(box) {
    var s = box.querySelector('select.unit'), sf = box.querySelector('.suffix');
    return s ? s.value : (sf ? sf.textContent : canonUnit(box.dataset.bm));
  }
  function updateField(box) {
    var bid = box.dataset.bm, unit = fieldUnit(box), inp = box.querySelector('input');
    var r = rangeIn(bid, unit), rng = box.querySelector('.rng'), st = box.querySelector('.status'), mini = box.querySelector('.mini');
    rng.textContent = r ? 'Normal: ' + rangeText(r) + (r.sexSpecific ? '' : '') : (S.registry[bid] ? 'Range not available' : 'Not in registry, range not available');
    var v = inp.value.trim() === '' ? null : Number(inp.value);
    var s = statusOf(v, r);
    st.className = 'status ' + (s ? 'st-' + s : 'st-none');
    st.textContent = s ? s.charAt(0).toUpperCase() + s.slice(1) : '';
    mini.hidden = !s;
    if (s) mini.querySelector('i').style.left = barPos(v, r) + '%';
  }
  function generalHtml(a, keep) {
    var gen = (a.general_inputs || []).filter(function (g) { return GENERAL[g]; });
    ['age', 'sex'].forEach(function (g) { if (gen.indexOf(g) < 0) gen.push(g); });
    if (!gen.length) return '';
    var p = S.profile || {};
    return '<fieldset><legend>General patient info</legend><div class="bm-grid">' + gen.map(function (g) {
      var d = GENERAL[g], k = keep && keep['@' + d.profile], v = k ? k.value : (p[d.profile] != null ? p[d.profile] : '');
      var smp = k && k.sample;
      var tagS = '<span class="tag filled"' + (smp ? '' : ' hidden') + '>normal-range</span>';
      if (g === 'sex') return '<div class="field gen' + (smp ? ' is-filled' : '') + '"><label for="g_sex" class="lab">Sex ' + tagS + '</label><select id="g_sex" data-prof="sex"><option value="">Not specified</option><option value="male"' + (v === 'male' ? ' selected' : '') + '>Male</option><option value="female"' + (v === 'female' ? ' selected' : '') + '>Female</option></select><div class="hint"><span>Used to pick sex-specific ranges</span></div></div>';
      return '<div class="field gen' + (smp ? ' is-filled' : '') + '"><label for="g_' + g + '" class="lab">' + d.label + ' ' + tagS + '</label><div class="inwrap"><input id="g_' + g + '" type="number" data-prof="' + d.profile + '" value="' + esc(v) + '"><span class="suffix">' + d.unit + '</span></div></div>';
    }).join('') + '</div></fieldset>';
  }
  function renderForm(a, keep) {
    var counts = sharedCounts(), req = a.required || [], opt = a.optional || [];
    var alts = []; (a.alternatives || []).forEach(function (g) { g.forEach(function (x) { if (alts.indexOf(x) < 0) alts.push(x); }); });
    var mand = [], shared = [], optional = [];
    req.forEach(function (b) { if (GENERAL[b]) return; if (alts.indexOf(b) < 0 && (counts[b] || 0) > 1) shared.push([b, true]); else mand.push([b, alts.indexOf(b) < 0]); });
    alts.forEach(function (b) { if (req.indexOf(b) < 0) mand.push([b, false]); });
    opt.forEach(function (b) { if (!GENERAL[b] && req.indexOf(b) < 0 && alts.indexOf(b) < 0) optional.push([b, false]); });
    function sec(title, items, extra) {
      return items.length ? '<fieldset><legend>' + title + '</legend>' + (extra || '') + '<div class="bm-grid">' + items.map(function (x) { return fieldHtml(x[0], a, x[1], keep); }).join('') + '</div></fieldset>' : '';
    }
    var altNote = (a.alternatives || []).length ? '<p class="muted small" style="margin:-4px 0 12px">Provide at least one of: ' + esc(a.alternatives.map(function (g) { return g.map(bmName).join(' or '); }).join('; ')) + '</p>' : '';
    var html = generalHtml(a, keep) + sec('Shared biomarkers', shared) + sec('Required', mand, altNote) + sec('Optional', optional);
    $('formSections').innerHTML = html || '<p class="muted">This assessment has no input fields.</p>';
    $('inputsForm').hidden = false;
    $('inputsMsg').textContent = '';
    document.querySelectorAll('.bm').forEach(updateField);
    syncSampleBanner();
  }
  function collectForm() {
    var keep = {};
    document.querySelectorAll('.bm').forEach(function (b) {
      keep[b.dataset.bm] = { value: b.querySelector('input').value, unit: fieldUnit(b), sample: b.classList.contains('is-filled') };
    });
    document.querySelectorAll('#formSections [data-prof]').forEach(function (i) {
      keep['@' + i.dataset.prof] = { value: i.value, sample: i.closest('.field').classList.contains('is-filled') };
    });
    return keep;
  }
  function setSample(box, on) {
    box.classList.toggle('is-filled', on);
    var t = box.querySelector('.tag.filled'); if (t) t.hidden = !on;
  }
  function syncSampleBanner() { $('fillNote').hidden = !document.querySelector('.is-filled'); }
  function mirror(box) {
    // keep the same biomarker in sync between the assessment form and the all-biomarkers view
    var bid = box.dataset.bm, v = box.querySelector('input').value, u = fieldUnit(box);
    document.querySelectorAll('.bm[data-bm="' + bid + '"]').forEach(function (o) {
      if (o === box) return;
      var inp = o.querySelector('input'), ou = fieldUnit(o), n = Number(v);
      inp.value = v.trim() === '' ? '' : (ou === u || !isFinite(n) ? v : (convert(bid, n, u, ou) != null ? round(convert(bid, n, u, ou)) : v));
      setSample(o, box.classList.contains('is-filled'));
      updateField(o);
    });
  }
  var ws = $('workspace');
  ws.addEventListener('input', function (e) {
    var box = e.target.closest('.bm, .field');
    if (!box || !e.target.matches('input,select')) return;
    if (box.classList.contains('is-filled')) { setSample(box, false); syncSampleBanner(); }
    if (e.target.dataset.prof) document.querySelectorAll('.bm').forEach(updateField);
    else if (box.classList.contains('bm')) { updateField(box); mirror(box); }
  });
  ws.addEventListener('change', function (e) {
    var t = e.target;
    if (t.dataset.unitFor) {
      var box = t.closest('.bm'), inp = box.querySelector('input'), from = box.dataset.lastUnit || inp.dataset.origUnit;
      var v = inp.value.trim() === '' ? null : Number(inp.value);
      if (v != null && isFinite(v)) { var c = convert(box.dataset.bm, v, from, t.value); if (c != null) inp.value = round(c); }
      box.dataset.lastUnit = t.value;
      updateField(box);
    }
    if (t.dataset.prof === 'sex') { var f = t.closest('.field'); if (f.classList.contains('is-filled')) { setSample(f, false); syncSampleBanner(); } document.querySelectorAll('.bm').forEach(updateField); }
  });
  ws.addEventListener('focusin', function (e) {
    var box = e.target.closest('.bm'); if (box && e.target.matches('select.unit')) box.dataset.lastUnit = e.target.value;
  });
  ['pf_age', 'pf_sex'].forEach(function (id) {
    $(id).addEventListener('input', function () { $(id).classList.remove('is-filled-in'); document.querySelectorAll('.bm').forEach(updateField); });
    $(id).addEventListener('change', function () { document.querySelectorAll('.bm').forEach(updateField); });
  });
  function fillNormal() {
    var filled = 0, skipped = 0, p = S.profile || {};
    var setDemo = function (el, v) { if (el && (el.value === '' || el.value == null)) { el.value = v; var f = el.closest('.field'); if (f) setSample(f, true); return true; } return false; };
    if (p.age == null) { setDemo($('pf_age'), 45); setDemo(document.querySelector('[data-prof="age"]'), 45); }
    if (!p.sex) { setDemo($('pf_sex'), 'male'); setDemo(document.querySelector('[data-prof="sex"]'), 'male'); }
    var done = {};
    document.querySelectorAll('.bm').forEach(function (box) {
      var inp = box.querySelector('input'), bid = box.dataset.bm;
      if (inp.value.trim() !== '') return;
      var v = sampleValue(rangeIn(bid, fieldUnit(box)));
      if (v == null) { if (!done[bid]) skipped++; done[bid] = 1; return; }
      inp.value = v; setSample(box, true); if (!done[bid]) filled++; done[bid] = 1;
    });
    document.querySelectorAll('.bm').forEach(updateField);
    syncSampleBanner();
    var msg = filled ? 'Filled ' + filled + ' biomarker(s) from normal reference ranges.' + (skipped ? ' ' + skipped + ' without a known range were left empty.' : '') : 'No empty biomarkers with a known range to fill.';
    $('fillMsg').textContent = msg; if ($('inputsMsg')) $('inputsMsg').textContent = msg;
  }
  document.addEventListener('click', function (e) { if (e.target.closest('[data-fill]')) fillNormal(); });
  $('clearFilled').addEventListener('click', function () {
    document.querySelectorAll('.is-filled').forEach(function (box) {
      var i = box.querySelector('input,select'); if (i) i.value = ''; setSample(box, false);
    });
    document.querySelectorAll('.bm').forEach(updateField);
    syncSampleBanner(); $('fillMsg').textContent = '';
  });

  // ---------- all-biomarkers view ----------
  function renderAllBiomarkers() {
    var keep = {};
    document.querySelectorAll('#allBm .bm').forEach(function (b) {
      keep[b.dataset.bm] = { value: b.querySelector('input').value, unit: fieldUnit(b), sample: b.classList.contains('is-filled') };
    });
    var groups = {};
    Object.keys(S.registry).forEach(function (id) {
      var b = S.registry[id]; if (!b.units || b.flags && b.flags.covariate) return;
      var g = (b.specialties && b.specialties[0]) || 'Other';
      (groups[g] = groups[g] || []).push(id);
    });
    var open = {}; document.querySelectorAll('#allBm details[open]').forEach(function (d) { open[d.dataset.g] = 1; });
    $('allBm').innerHTML = Object.keys(groups).sort().map(function (g) {
      var ids = groups[g].sort(function (x, y) { return bmName(x).localeCompare(bmName(y)); });
      return '<details class="bm-group" data-g="' + esc(g) + '"' + (open[g] ? ' open' : '') + '><summary><span>' + esc(g) + '</span><span class="muted small cnt"></span></summary><div class="bm-grid">' +
        ids.map(function (id) { return fieldHtml(id, { units: {} }, false, keep[id] ? keep : null); }).join('') + '</div></details>';
    }).join('');
    document.querySelectorAll('#allBm .bm').forEach(updateField);
    countGroups();
  }
  function countGroups() {
    document.querySelectorAll('#allBm details').forEach(function (d) {
      var all = d.querySelectorAll('.bm'), n = 0; all.forEach(function (b) { if (b.querySelector('input').value.trim() !== '') n++; });
      d.querySelector('.cnt').textContent = n + ' of ' + all.length + ' entered';
    });
  }
  $('allBm').addEventListener('input', countGroups);
  document.addEventListener('click', function (e) { if (e.target.closest('[data-fill],#clearFilled')) setTimeout(countGroups, 0); });
  $('expandAll').addEventListener('click', function () {
    var ds = document.querySelectorAll('#allBm details'), anyClosed = Array.prototype.some.call(ds, function (d) { return !d.open; });
    ds.forEach(function (d) { d.open = anyClosed; }); this.textContent = anyClosed ? 'Collapse all' : 'Expand all';
  });
  $('bmFilter').addEventListener('input', function () {
    var q = this.value.trim().toLowerCase();
    document.querySelectorAll('#allBm .bm').forEach(function (b) {
      b.hidden = !!q && bmName(b.dataset.bm).toLowerCase().indexOf(q) < 0 && b.dataset.bm.indexOf(q) < 0;
    });
    document.querySelectorAll('#allBm details').forEach(function (d) {
      var vis = d.querySelectorAll('.bm:not([hidden])').length; d.hidden = !vis; if (q && vis) d.open = true;
    });
  });

  // save pending form values: returns Promise<{saved, profileChanged}>; rejects on validation error
  function saveForm() {
    var obs = [], prof = {}, profChanged = false, bad = [];
    var today = new Date().toISOString().slice(0, 10), p = S.profile || {};
    document.querySelectorAll('#formSections [data-prof]').forEach(function (inp) {
      var k = inp.dataset.prof, nv = k === 'sex' ? (inp.value || null) : numOrNull(inp.value);
      if (nv != null && p[k] !== nv) { prof[k] = nv; profChanged = true; }
    });
    [['age', 'pf_age'], ['sex', 'pf_sex'], ['height_cm', 'pf_height'], ['weight_kg', 'pf_weight']].forEach(function (x) {
      if (x[0] in prof) return;
      var v = $(x[1]).value, nv = x[0] === 'sex' ? (v || null) : numOrNull(v);
      if (nv != null && p[x[0]] !== nv) { prof[x[0]] = nv; profChanged = true; }
    });
    var seen = {};
    document.querySelectorAll('.bm').forEach(function (box) {
      if (seen[box.dataset.bm]) return;
      var inp = box.querySelector('input'), v = inp.value.trim(), unit = fieldUnit(box);
      if (v === '' || (v === inp.dataset.orig && unit === inp.dataset.origUnit)) return;
      seen[box.dataset.bm] = 1;
      var n = Number(v);
      var o = { biomarker_id: box.dataset.bm, raw_name: bmName(box.dataset.bm), unit: unit || null, collected_at: today, status: 'confirmed' };
      if (isFinite(n)) { o.value = n; o.value_text = null; } else { if (/^[\d.,\s-]+$/.test(v)) bad.push(bmName(box.dataset.bm)); o.value = null; o.value_text = v; }
      obs.push(o);
    });
    if (bad.length) return Promise.reject(new Error('Check the number format for: ' + bad.join(', ') + '. Use a dot for decimals.'));
    var jobs = [];
    if (profChanged) jobs.push(api(pp('/profile'), { method: 'PATCH', body: prof }).then(function (np) { S.profile = np || Object.assign({}, p, prof); return loadProfile(); }));
    if (obs.length) jobs.push(api(pp('/observations'), { method: 'POST', body: { observations: obs } }));
    return Promise.all(jobs).then(function () {
      document.querySelectorAll('.is-filled').forEach(function (b) { setSample(b, false); });
      syncSampleBanner();
      return { saved: obs.length, profileChanged: profChanged };
    });
  }
  $('inputsForm').addEventListener('submit', function (e) {
    e.preventDefault();
    $('inputsMsg').innerHTML = loading('Saving');
    saveForm().then(function (r) {
      if (!r.saved && !r.profileChanged) { $('inputsMsg').textContent = 'No new values to save.'; return; }
      $('inputsMsg').textContent = 'Saved ' + r.saved + ' value(s)' + (r.profileChanged ? ' and the profile' : '') + '.';
      return refreshAfterDataChange();
    }).catch(function (err) { $('inputsMsg').textContent = err.message; });
  });

  // ---------- eligibility ----------
  function chips(ids, cls) { return '<div class="chips">' + ids.map(function (m) { return '<span class="chip ' + (cls || '') + '">' + esc(typeof m === 'string' ? bmName(m) : bmName(m.biomarker_id || m.id || '') + (m.reason ? ': ' + m.reason : '')) + '</span>'; }).join('') + '</div>'; }
  function loadEligibility(aid) {
    $('eligBox').innerHTML = '<div class="elig">' + loading('Checking what is needed') + '</div>';
    return api(pp('/eligibility/' + encodeURIComponent(aid))).then(function (r) {
      if (S.currentAid !== aid) return;
      S.lastElig = r;
      var h = '<div class="elig"><h3 style="margin-top:0">Ready to run?</h3>';
      h += r.can_run ? '<div class="okbox">Yes. All required values are present and confirmed.</div>'
        : '<div class="warnbox">Not yet. ' + esc(r.reason || '') + '. Fill in the fields above (or use sample values), then run. Values are saved first.</div>';
      if (r.missing_required && r.missing_required.length) h += '<div class="small"><b>Missing</b></div>' + chips(r.missing_required, 'miss');
      if (r.invalid && r.invalid.length) h += '<div class="small"><b>Invalid</b></div>' + chips(r.invalid, 'miss');
      if (r.needs_confirmation && r.needs_confirmation.length) h += '<div class="small"><b>Waiting for your confirmation in the upload table</b></div>' + chips(r.needs_confirmation);
      if (r.available && r.available.length) h += '<div class="small"><b>Available</b></div>' + chips(r.available);
      $('eligBox').innerHTML = h + '</div>';
    }).catch(function (err) { $('eligBox').innerHTML = errHtml('Could not check eligibility: ' + err.message); });
  }

  // ---------- available dashboard ----------
  function loadAvailable() {
    var box = $('availBox'); box.innerHTML = loading();
    return api(pp('/available-assessments')).then(function (r) {
      var items = (r && r.assessments) || (Array.isArray(r) ? r : []);
      var groups = { available: [], partial: [], review: [], unsupported: [] };
      items.forEach(function (it) { (groups[it.status] || (groups[it.status] = [])).push(it); });
      var titles = { available: 'Ready now', partial: 'Some values missing', review: 'Needs your review', unsupported: 'No validated model' };
      var cls = { available: 'p-ok', partial: 'p-mid', review: 'p-info', unsupported: 'p-bad' };
      box.innerHTML = '<div class="groups">' + Object.keys(groups).filter(function (k) { return groups[k].length; }).map(function (k) {
        var g = groups[k];
        return '<div class="group"><h3>' + esc(titles[k] || k) + ' <span class="pill ' + (cls[k] || 'p-info') + '">' + g.length + '</span></h3><ul>' +
          g.map(function (it) {
            var nm = it.name || (S.assessments[it.assessment_id] && S.assessments[it.assessment_id].name) || it.assessment_id;
            return '<li><button type="button" class="link" data-aid="' + esc(it.assessment_id) + '">' + esc(nm) + '</button>' +
              (k === 'partial' && it.missing_required && it.missing_required.length ? '<div class="muted small">Missing: ' + esc(it.missing_required.map(function (m) { return String(m).replace(/^one of:\s*/i, '').split('|').map(bmName).join(' or '); }).join(', ')) + '</div>' : '') + '</li>';
          }).join('') + '</ul></div>';
      }).join('') + '</div>';
      if (!items.length) box.innerHTML = '<p class="muted">Nothing yet. Upload a report or enter values.</p>';
    }).catch(function (err) { box.innerHTML = errHtml(err.message); });
  }
  $('availBox').addEventListener('click', function (e) { var b = e.target.closest('[data-aid]'); if (b) jumpTo(b.dataset.aid); });
  function jumpTo(aid) {
    var found = S.tree.some(function (s) {
      return s.conditions.some(function (c) {
        if (c.assessments.indexOf(aid) < 0) return false;
        $('selSpec').value = s.id; onSpec(); $('selCond').value = c.id; onCond(); $('selAssess').value = aid; onAssess();
        return true;
      });
    });
    if (!found) selectAssessment(aid);
    $('sec-assess').scrollIntoView({ behavior: 'smooth' });
  }
  $('refreshAvail').addEventListener('click', loadAvailable);

  // ---------- run & results ----------
  $('runBtn').addEventListener('click', function () {
    var aid = S.currentAid; if (!aid) return;
    var a0 = S.assessments[aid] || {};
    if (a0.output_type === 'unsupported' || (a0.engine && a0.engine.type === 'unsupported')) {
      renderResult({ assessment_id: aid, created_at: new Date().toISOString(), output_type: 'unsupported', engine: a0.engine,
        result: { reason: a0.eligibility || a0.description, available_info: (S.lastElig && S.lastElig.available) || [] },
        limitations: a0.limitations || [], warnings: [] });
      return;
    }
    var btn = $('runBtn'); btn.disabled = true;
    $('resultCard').hidden = false; $('resultBox').innerHTML = loading('Saving values and running the assessment');
    saveForm().then(function () { return loadObservations(); }).then(function () {
      return api(pp('/assessments/' + encodeURIComponent(aid) + '/run'), { method: 'POST', body: {} });
    }).then(function (r) {
      renderResult(r); loadHistory(); loadAvailable(); selectAssessment(aid);
    }).catch(function (err) {
      var d = err.data && err.data.detail && err.data.detail.detail;
      var extra = d && d.missing_required && d.missing_required.length ? '<div class="small" style="margin-top:6px"><b>Missing</b></div>' + chips(d.missing_required, 'miss') : '';
      $('resultBox').innerHTML = errHtml(err.message) + extra;
      if (S.currentAid) loadEligibility(S.currentAid);
    }).then(function () { btn.disabled = false; });
  });

  function ageRing(ch, bio) {
    var max = Math.max(100, Math.ceil(Math.max(ch || 0, bio || 0) / 10) * 10);
    function arc(r, v) { var c = 2 * Math.PI * r, f = Math.max(0, Math.min(1, v / max)); return 'stroke-dasharray="' + (c * f).toFixed(1) + ' ' + c.toFixed(1) + '"'; }
    var diff = (bio != null && ch != null) ? bio - ch : null;
    var col = diff == null ? '#0E7C7B' : diff <= 0 ? '#22895F' : '#C93A50';
    return '<svg class="ring" viewBox="0 0 220 220" role="img" aria-label="Biological age ' + round(bio) + ' compared with chronological age ' + round(ch) + '">' +
      '<g transform="rotate(-90 110 110)" fill="none" stroke-linecap="round">' +
      '<circle cx="110" cy="110" r="96" stroke="#E6EEF0" stroke-width="14"/>' +
      (ch != null ? '<circle cx="110" cy="110" r="96" stroke="#9FB4BB" stroke-width="14" ' + arc(96, ch) + '/>' : '') +
      '<circle cx="110" cy="110" r="74" stroke="#E6EEF0" stroke-width="14"/>' +
      (bio != null ? '<circle cx="110" cy="110" r="74" stroke="' + col + '" stroke-width="14" ' + arc(74, bio) + '/>' : '') +
      '</g><text x="110" y="108" text-anchor="middle" font-size="40" font-weight="700" fill="#0F2A33">' + (bio != null ? round(bio) : '-') + '</text>' +
      '<text x="110" y="132" text-anchor="middle" font-size="13" fill="#46616B">biological age</text></svg>';
  }
  function egfrBar(v) {
    var st = [['G5', 0, 15, '#7A1F2E'], ['G4', 15, 30, '#C93A50'], ['G3b', 30, 45, '#E0703A'], ['G3a', 45, 60, '#E9A23B'], ['G2', 60, 90, '#7FBF6A'], ['G1', 90, 999, '#22895F']];
    return '<div class="stagebar" role="img" aria-label="eGFR stage scale">' + st.map(function (s) {
      var on = v >= s[1] && v < s[2];
      return '<div style="background:' + s[3] + '" class="' + (on ? 'on' : '') + '">' + s[0] + (on ? ' (you)' : '') + '</div>';
    }).join('') + '</div><div class="stage-scale"><span>&lt;15</span><span>15–29</span><span>30–44</span><span>45–59</span><span>60–89</span><span>≥90</span></div>';
  }
  function rangeRow(x) {
    var v = x.value, unit = x.unit || canonUnit(x.biomarker_id);
    var r = rangeIn(x.biomarker_id, unit);
    if ((!r || r.needsSex) && (x.ref_low != null || x.ref_high != null) && unit === canonUnit(x.biomarker_id)) r = { low: x.ref_low, high: x.ref_high, unit: unit };
    if (r && r.needsSex) r = null;
    var s = x.flag && x.flag !== 'unknown' ? x.flag : statusOf(v, r);
    var cls = { normal: 'p-ok', low: 'p-mid', high: 'p-bad', abnormal: 'p-bad' }[s] || 'p-info';
    return '<div class="rbar-row"><div><b>' + esc(x.name || bmName(x.biomarker_id)) + '</b><div class="muted small">' + esc(r ? 'Normal ' + rangeText(r) : (x.ref_text || 'Range not available')) + '</div></div>' +
      '<div class="v">' + esc(v != null ? v : (x.value_text || '-')) + ' <small>' + esc(unit) + '</small></div>' +
      '<div class="rb">' + (r && typeof v === 'number' ? '<div class="rbar" role="img" aria-label="' + esc(s || '') + '"><i style="left:' + barPos(v, r) + '%"></i></div><div class="rbar-lbl"><span style="left:25%">' + esc(r.low != null ? round(r.low) : '') + '</span><span style="left:75%">' + esc(r.high != null ? round(r.high) : '') + '</span></div>' : '<span class="muted small">No range to compare</span>') + '</div>' +
      '<div><span class="pill ' + cls + '">' + esc(s || 'unknown') + '</span></div></div>';
  }
  function renderResult(r) {
    S.lastResult = r;
    $('resultCard').hidden = false;
    var a = S.assessments[r.assessment_id] || {}, res = r.result || {};
    var p = (r.inputs_snapshot && r.inputs_snapshot.profile) || S.profile || {};
    var meta = [a.name || r.assessment_name || r.assessment_id, fmtDateTime(r.created_at)];
    if (S.session) meta.push(S.session.display_name || S.session.patient_id);
    if (p.age != null) meta.push('age ' + p.age);
    if (p.sex) meta.push(p.sex);
    var h = '<p class="res-meta">' + esc(meta.join(', ')) + '</p>';
    var ot = r.output_type || a.output_type;
    if (ot === 'biological_age') {
      var ch = res.chronological_age_years != null ? res.chronological_age_years : res.chronological_age;
      if (ch == null) ch = p.age;
      var bio = res.biological_age_years != null ? res.biological_age_years : (res.phenotypic_age_years != null ? res.phenotypic_age_years : res.biological_age);
      var diff = res.difference_years != null ? res.difference_years : res.age_acceleration_years != null ? res.age_acceleration_years : (typeof bio === 'number' && typeof ch === 'number' ? bio - ch : null);
      h += '<div class="age-viz">' + ageRing(ch != null ? Number(ch) : null, bio) + '<div class="age-facts">' +
        '<div class="fact"><span>Chronological age</span><b>' + (ch != null ? round(Number(ch)) : '-') + '</b></div>' +
        '<div class="fact"><span>Biological age</span><b>' + (bio != null ? round(bio) : '-') + '</b></div>' +
        '<div class="fact ' + (diff == null ? '' : diff <= 0 ? 'delta-good' : 'delta-bad') + '"><span>Difference</span><b>' + (diff != null ? (diff > 0 ? '+' : '') + round(diff) + ' yrs' : '-') + '</b></div>' +
        '</div></div>';
      if (res.formula || res.citation) h += '<p class="muted small">Formula: ' + esc(res.formula || '') + (res.citation ? '. ' + esc(res.citation) : '') + '</p>';
    } else if (ot === 'clinical_score') {
      var KEYS = { egfr_ml_min_1_73m2: ['eGFR (CKD-EPI 2021)', 'mL/min/1.73m²'], homa_ir: ['HOMA-IR', ''], phenotypic_age_years: ['Phenotypic age', 'years'] };
      var lbl = res.label || 'Score', score = res.score, unit = res.unit || '';
      Object.keys(KEYS).forEach(function (k) { if (score == null && res[k] != null) { score = res[k]; lbl = KEYS[k][0]; unit = KEYS[k][1]; } });
      h += '<div class="score-big"><b>' + (score != null ? esc(round(score)) : '-') + '</b><span class="muted">' + esc(unit) + '</span></div><div class="muted">' + esc(lbl) + '</div>';
      if (res.egfr_ml_min_1_73m2 != null) h += egfrBar(res.egfr_ml_min_1_73m2) + (res.kdigo_gfr_category ? '<p><b>KDIGO GFR category ' + esc(res.kdigo_gfr_category) + '.</b> Staging chronic kidney disease also needs albuminuria and a repeat test over 3 months.</p>' : '');
      if (res.formula || r.model_version) h += '<p class="muted small">Formula: ' + esc(res.formula || '') + ', version ' + esc(res.formula_version || r.model_version || '') + (res.citation ? '. ' + esc(res.citation) : '') + '</p>';
    } else if (ot === 'lab_panel') {
      var all = res.markers || res.items || [];
      var present = all.filter(function (x) { return x.status !== 'missing'; }), miss = all.filter(function (x) { return x.status === 'missing'; });
      if (res.summary) h += '<p><b>' + esc(res.summary.present) + '</b> present, <b>' + esc(res.summary.out_of_range) + '</b> outside range, <b>' + esc(res.summary.missing) + '</b> missing, <b>' + esc(res.summary.no_reference) + '</b> without a reference range.</p>';
      h += present.map(rangeRow).join('') || '<p class="muted">No panel values available.</p>';
      if (miss.length) h += '<div class="missing-list"><b class="small">Not measured</b>' + chips(miss.map(function (x) { return x.biomarker_id; }), 'miss') + '</div>';
    } else {
      h += '<div class="warnbox"><b>No validated model for this assessment.</b> ' + esc(res.reason || r.interpretation_text || '') + '</div>';
      var info = res.available_info || [];
      if (info.length) h += '<h3>Information on file</h3>' + info.map(function (m) {
        var o = S.obsMap[m]; return o ? rangeRow({ biomarker_id: m, value: o.value, value_text: o.value_text, unit: o.unit, ref_low: o.ref_low, ref_high: o.ref_high, flag: o.flag }) : '';
      }).join('');
    }
    if (r.interpretation_text && ot !== 'unsupported') h += '<h3>What this means</h3><p>' + esc(r.interpretation_text) + '</p>';
    if (r.model_version || (r.engine && r.engine.ref)) h += '<p class="muted small">Engine: ' + esc(r.engine ? (r.engine.type || '') + ' ' + (r.engine.ref || '') : '') + (r.model_version ? ', version ' + esc(r.model_version) : '') + '</p>';
    if (r.warnings && r.warnings.length) h += '<div class="warnbox"><b>Warnings</b>' + list(r.warnings) + '</div>';
    var lim = (r.limitations && r.limitations.length ? r.limitations : a.limitations) || [];
    h += '<h3>Limitations</h3>' + (lim.length ? list(lim) : '<p class="muted">No specific limitations were provided.</p>');
    var snap = (r.inputs_snapshot && r.inputs_snapshot.observations) || [];
    if (snap.length) h += '<details><summary>Inputs used (' + snap.length + ')</summary><ul class="clean">' + snap.map(function (v) {
      var val = v.used_value != null ? v.used_value + ' ' + (v.used_unit || '') : (v.value != null ? v.value : v.value_text) + ' ' + (v.unit || '');
      return '<li>' + esc(bmName(v.biomarker_id)) + ': ' + esc(val) + ' <span class="muted">(' + esc(v.source || '') + (v.collected_at ? ', ' + esc(fmtDate(v.collected_at)) : '') + ')</span></li>';
    }).join('') + '</ul></details>';
    h += '<div class="disclaimer"><b>Not a diagnosis.</b> This is an informational estimate based on the values provided. Discuss it with a qualified healthcare professional before making health decisions.</div>';
    $('resultBox').innerHTML = h;
    updateStepper();
    $('resultCard').scrollIntoView({ behavior: 'smooth', block: 'start' });
    $('h-result').focus({ preventScroll: true });
  }
  $('printBtn').addEventListener('click', function () { window.print(); });

  // ---------- full health report ----------
  var INSIGHT_FIELDS = ["urea","creatinine","uric_acid","calcium","phosphorus","sodium","potassium","chloride","amylase","lipase","bicarbonate","egfr","serum_osmolality","ionized_calcium","wbc","hemoglobin","mcv","rdw","lymphocytes","fasting_blood_sugar","hb1ac","insulin","c_peptide","homa_ir","total_cholesterol","ldl","hdl","cholesterol_hdl_ratio","triglycerides","apo_a1","apo_b","apo_ratio","albumin","total_protein","alt","ast","alp","ggt","ld","globulin","albumin_globulin_ratio","magnesium","total_bilirubin","direct_bilirubin","indirect_bilirubin","ammonia","hs_crp","ck","ck_mb","homocysteine","zinc","copper","selenium","iron","tibc","transferrin","vitamin_d","vitamin_b12","total_testosterone","free_testosterone","estrogen","progesterone","dhea_s","shbg","lh","fsh","tsh","free_t3","free_t4","total_t3","total_t4","reverse_t3","tpo_ab","tg_ab","cortisol","acth","igf1","leptin","adiponectin","ca125","ca15_3","ca19_9","psa","cea","calcitonin","afp","tnf","ana","ige","igg","anti_ccp","dsdna","ssa_ssb","rnp","sm_antibodies","anca","anti_ena","il6"];
  var BIOAGE = [['gero.bioage.bioage_xgb', 'XGBoost model'], ['gero.bioage.bioage_v2', 'Linear model v2'], ['gero.bioage.phenoage_levine_2018', 'PhenoAge (Levine 2018)']];
  // insight API expects the registry canonical units (US units: mg/dL, g/dL, mg/L ...)
  function insightBody() {
    var p = S.profile || {}, body = { id: S.session.patient_id };
    if (p.age != null) body.age = Math.round(Number(p.age));
    if (p.sex) body.gender = p.sex;
    if (p.height_cm != null) body.height = p.height_cm;
    if (p.weight_kg != null) body.weight = p.weight_kg;
    var n = 0;
    INSIGHT_FIELDS.forEach(function (id) {
      var o = S.obsMap[id]; if (!o || o.value == null) return;
      var cu = canonUnit(id), v = (o.canonical_value != null && (!o.canonical_unit || o.canonical_unit === cu)) ? o.canonical_value : convert(id, o.value, o.unit || cu, cu);
      if (v != null && isFinite(v)) { body[id] = round(v); n++; }
    });
    return { body: body, count: n };
  }
  function postInsight(body) {
    return fetch('/api/insight', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }).then(function (r) {
      return r.text().then(function (t) {
        var d = null; try { d = JSON.parse(t); } catch (e) { d = t; }
        if (!r.ok) throw new Error('The AI insight service returned an error (' + r.status + ')' + (d && d.detail ? ': ' + (typeof d.detail === 'string' ? d.detail : JSON.stringify(d.detail)).slice(0, 200) : '.'));
        return d;
      });
    }, function () { throw new Error('Cannot reach the AI insight service.'); });
  }
  function pretty(k) { return String(k).replace(/_/g, ' ').replace(/\b\w/g, function (c) { return c.toUpperCase(); }); }
  function renderInsight(d) {
    if (!d || typeof d !== 'object') return '<pre class="pre">' + esc(d) + '</pre>';
    if (d.insights && typeof d.insights === 'object') d = d.insights;
    var h = '', es = d.executive_summary || {};
    var summary = typeof es === 'string' ? es : (es.summary || es.overview || es.overall_assessment || d.summary || d.overall_summary || '');
    if (!summary && typeof es === 'object') Object.keys(es).some(function (k) { if (typeof es[k] === 'string' && es[k].length > 40) { summary = es[k]; return true; } return false; });
    if (summary) h += '<div class="ins-summary"><h4>Executive summary</h4><p>' + esc(summary) + '</p></div>';
    var cols = '';
    if ((es.top_priorities || []).length) cols += '<div class="ins-col pri"><h4>Top priorities</h4><ol>' + es.top_priorities.map(function (x) { return '<li>' + esc(typeof x === 'string' ? x : JSON.stringify(x)) + '</li>'; }).join('') + '</ol></div>';
    if ((es.key_strengths || []).length) cols += '<div class="ins-col str"><h4>Key strengths</h4><ul>' + es.key_strengths.map(function (x) { return '<li>' + esc(typeof x === 'string' ? x : JSON.stringify(x)) + '</li>'; }).join('') + '</ul></div>';
    if (cols) h += '<div class="ins-cols">' + cols + '</div>';
    var sa = d.system_analysis || {}, sys = Object.keys(sa).filter(function (k) { return sa[k]; });
    if (sys.length) h += '<h4 class="ins-h">System-by-system analysis</h4><div class="sys-grid">' + sys.map(function (k) {
      var v = sa[k], txt = typeof v === 'string' ? v : (v.explanation || v.summary || JSON.stringify(v));
      var st = (typeof v === 'object' && v.status) || ((/Status:\s*([A-Za-z -]+?)[.\n]/i.exec(txt) || [])[1] || '');
      st = String(st).trim();
      var cls = /normal|optimal|good/i.test(st) ? 'p-ok' : /border|mild|monitor|partial/i.test(st) ? 'p-mid' : st ? 'p-bad' : 'p-info';
      txt = txt.replace(/Status:\s*[A-Za-z -]+?[.\n]\s*/i, '').replace(/^Explanation:\s*/i, '');
      return '<div class="sys-card"><div class="sys-top"><b>' + esc(pretty(k)) + '</b>' + (st ? '<span class="pill ' + cls + '">' + esc(st) + '</span>' : '') + '</div><p>' + esc(txt) + '</p></div>';
    }).join('') + '</div>';
    var ap = d.personalized_action_plan;
    if (ap && typeof ap === 'object' && Object.keys(ap).length) h += '<h4 class="ins-h">Personalized action plan</h4><div class="sys-grid">' + Object.keys(ap).map(function (k) {
      var v = ap[k];
      return '<div class="sys-card plan"><div class="sys-top"><b>' + esc(pretty(k)) + '</b></div>' + (Array.isArray(v) ? '<ul>' + v.map(function (x) { return '<li>' + esc(typeof x === 'string' ? x : JSON.stringify(x)) + '</li>'; }).join('') + '</ul>' : '<p>' + esc(typeof v === 'string' ? v : JSON.stringify(v)) + '</p>') + '</div>';
    }).join('') + '</div>';
    if ((d.interaction_alerts || []).length) h += '<h4 class="ins-h">Interaction alerts</h4><div class="alerts">' + d.interaction_alerts.map(function (x) { return '<div class="alert-item">' + esc(typeof x === 'string' ? x : JSON.stringify(x)) + '</div>'; }).join('') + '</div>';
    if ((d.biomarker_table || []).length) h += '<details class="ins-table"><summary>Per-biomarker AI notes (' + d.biomarker_table.length + ')</summary><div class="tbl"><table><thead><tr><th scope="col">Biomarker</th><th scope="col">Value</th><th scope="col">Status</th><th scope="col">Note</th></tr></thead><tbody>' +
      d.biomarker_table.map(function (r) { return '<tr><td>' + esc(r.biomarker) + '</td><td>' + esc(r.value) + '</td><td>' + esc(r.status) + '</td><td class="small">' + esc(r.insight) + '</td></tr>'; }).join('') + '</tbody></table></div></details>';
    return h || '<pre class="pre">' + esc(JSON.stringify(d, null, 2)) + '</pre>';
  }
  function bioCard(label, res, err) {
    if (!res) return '<div class="bio-card na"><div class="bio-l">' + esc(label) + '</div><div class="bio-v">-</div><div class="muted small">' + esc(err || 'Not enough inputs') + '</div></div>';
    var r = res.result || {}, bio = r.biological_age_years != null ? r.biological_age_years : r.phenotypic_age_years;
    var diff = r.difference_years != null ? r.difference_years : r.age_acceleration_years;
    return '<div class="bio-card"><div class="bio-l">' + esc(label) + '</div><div class="bio-v">' + (bio != null ? round(bio) : '-') + '<small> yrs</small></div>' +
      (diff != null ? '<span class="delta ' + (diff <= 0 ? 'good' : 'bad') + '">' + (diff > 0 ? '+' : '') + round(diff) + ' yrs vs chronological</span>' : '') +
      '<div class="muted small">' + esc(res.model_version || '') + '</div></div>';
  }
  function bioBars(ch, items) {
    var vals = [ch].concat(items.map(function (x) { return x.v; })).filter(function (v) { return v != null; });
    var max = Math.ceil((Math.max.apply(null, vals) + 5) / 10) * 10, min = Math.max(0, Math.floor((Math.min.apply(null, vals) - 5) / 10) * 10);
    var pos = function (v) { return ((v - min) / (max - min) * 100).toFixed(1); };
    return '<div class="bio-axis" role="img" aria-label="Biological ages compared with chronological age on one axis"><div class="axis-line"></div>' +
      '<div class="axis-ch" style="left:' + pos(ch) + '%"><span>Chronological ' + round(ch) + '</span></div>' +
      items.filter(function (x) { return x.v != null; }).map(function (x, i) { return '<div class="axis-pt p' + i + '" style="left:' + pos(x.v) + '%" title="' + esc(x.l) + '"><span>' + esc(x.l.split(' ')[0]) + ' ' + round(x.v) + '</span></div>'; }).join('') +
      '<div class="axis-min">' + min + '</div><div class="axis-max">' + max + '</div></div>';
  }
  function biomarkerTable() {
    var groups = {};
    Object.keys(S.obsMap).forEach(function (id) {
      var b = S.registry[id] || {}, g = (b.specialties && b.specialties[0]) || 'Other';
      (groups[g] = groups[g] || []).push(id);
    });
    var keys = Object.keys(groups).sort();
    if (!keys.length) return '<p class="muted">No biomarkers saved yet.</p>';
    var counts = { low: 0, normal: 0, high: 0, none: 0 };
    var body = keys.map(function (g) {
      return '<div class="bt-group"><h4>' + esc(g) + ' <span class="muted small">(' + groups[g].length + ')</span></h4>' +
        groups[g].sort(function (x, y) { return bmName(x).localeCompare(bmName(y)); }).map(function (id) {
          var o = S.obsMap[id], unit = o.unit || canonUnit(id), r = rangeIn(id, unit);
          if (r && r.needsSex) r = null;
          var st = statusOf(o.value, r); counts[st || 'none']++;
          return rangeRow({ biomarker_id: id, value: o.value, value_text: o.value_text, unit: unit, flag: st || (o.flag !== 'unknown' ? o.flag : null) });
        }).join('') + '</div>';
    }).join('');
    return '<div class="bt-sum"><span class="pill p-ok">' + counts.normal + ' normal</span><span class="pill p-mid">' + counts.low + ' low</span><span class="pill p-bad">' + counts.high + ' high</span><span class="pill p-info">' + counts.none + ' no range</span></div>' + body;
  }
  $('genReport').addEventListener('click', function () {
    var btn = $('genReport'); btn.disabled = true;
    var box = $('reportBox'); $('reportCard').hidden = false;
    box.innerHTML = '<div class="progress">' + loading('Saving your values') + '</div>';
    $('reportCard').scrollIntoView({ behavior: 'smooth' });
    var runs = {}, errors = {};
    saveForm().then(function () { return loadProfile(); }).then(function () { return loadObservations(); }).then(function () {
      renderAllBiomarkers();
      if (!S.profile || S.profile.age == null) throw new Error('Enter the patient\'s age first (or use Fill normal values).');
      var ib = insightBody();
      var started = Date.now();
      box.innerHTML = '<div class="progress">' + loading('Running assessments and generating the AI insight report') + '</div>';
      var pInsight = ib.count ? postInsight(ib.body).then(function (d) { return { ok: true, d: d }; }, function (e) { return { ok: false, e: e.message }; }) : Promise.resolve({ ok: false, e: 'No biomarkers that the insight engine understands were entered.' });
      var pRuns = api(pp('/available-assessments')).then(function (r) {
        var items = (r && r.assessments) || [];
        var avail = {}; items.forEach(function (it) { avail[it.assessment_id] = it; });
        BIOAGE.forEach(function (b) { var it = avail[b[0]]; if (it && it.status !== 'available') errors[b[0]] = 'Missing: ' + (it.missing_required || []).map(function (m) { return String(m).split('|').map(bmName).join(' or '); }).join(', '); });
        var todo = items.filter(function (it) { return it.status === 'available' && it.output_type !== 'unsupported'; });
        return Promise.all(todo.map(function (it) {
          return api(pp('/assessments/' + encodeURIComponent(it.assessment_id) + '/run'), { method: 'POST', body: {} })
            .then(function (res) { runs[it.assessment_id] = res; }, function (e) { errors[it.assessment_id] = e.message; });
        }));
      });
      return pRuns.then(function () {
        renderReport(runs, errors, null, started);
        loadHistory(); loadAvailable();
        var tick = setInterval(function () { var t = $('insElapsed'); if (t) t.textContent = Math.round((Date.now() - started) / 1000) + ' s'; else clearInterval(tick); }, 1000);
        return pInsight.then(function (ins) { clearInterval(tick); $('insightBox').innerHTML = ins.ok ? renderInsight(ins.d) : errHtml(ins.e); });
      });
    }).catch(function (err) { box.innerHTML = errHtml(err.message); }).then(function () { btn.disabled = false; });
  });
  function renderReport(runs, errors, insight, started) {
    var p = S.profile || {}, ch = p.age != null ? Number(p.age) : null;
    var h = '<div class="rep-head"><div><div class="rep-name">' + esc((S.session && S.session.display_name) || 'Patient') + '</div>' +
      '<div class="rep-meta">' + esc([p.sex ? pretty(p.sex) : 'Sex not set', p.height_cm ? p.height_cm + ' cm' : '', p.weight_kg ? p.weight_kg + ' kg' : '', 'Report date ' + new Date().toLocaleDateString()].filter(Boolean).join(', ')) + '</div></div>' +
      '<div class="rep-age"><div class="rep-age-v">' + (ch != null ? round(ch) : '-') + '</div><div class="rep-age-l">Chronological age</div></div></div>';
    // biological age comparison
    var items = BIOAGE.map(function (b) { var r = runs[b[0]], x = r && r.result || {}; return { l: b[1], v: x.biological_age_years != null ? x.biological_age_years : x.phenotypic_age_years }; });
    h += '<section class="rep-sec"><h3>Biological age</h3><div class="bio-grid"><div class="bio-card ch"><div class="bio-l">Chronological age</div><div class="bio-v">' + (ch != null ? round(ch) : '-') + '<small> yrs</small></div><div class="muted small">From the profile</div></div>' +
      BIOAGE.map(function (b) { return bioCard(b[1], runs[b[0]], errors[b[0]]); }).join('') + '</div>' +
      (ch != null && items.some(function (x) { return x.v != null; }) ? bioBars(ch, items) : '') + '</section>';
    // clinical scores
    var scores = Object.keys(runs).filter(function (k) { return runs[k].output_type === 'clinical_score'; }).sort(function (a, b) { return ((runs[b].result || {}).egfr_ml_min_1_73m2 != null) - ((runs[a].result || {}).egfr_ml_min_1_73m2 != null); });
    var homaObs = S.obsMap.homa_ir;
    if (scores.length || homaObs) {
      h += '<section class="rep-sec"><h3>Kidney and metabolic scores</h3><div class="score-grid">' + scores.map(function (k) {
        var r = runs[k], x = r.result || {}, a = S.assessments[k] || {};
        if (x.egfr_ml_min_1_73m2 != null) return '<div class="score-card wide"><div class="bio-l">' + esc(a.name || 'eGFR') + '</div><div class="score-big"><b>' + round(x.egfr_ml_min_1_73m2) + '</b><span class="muted">mL/min/1.73m\u00b2</span></div>' + egfrBar(x.egfr_ml_min_1_73m2) + (x.kdigo_gfr_category ? '<p class="small">KDIGO GFR category <b>' + esc(x.kdigo_gfr_category) + '</b>. Staging chronic kidney disease also needs albuminuria and a repeat test.</p>' : '') + '</div>';
        if (x.homa_ir != null) return '<div class="score-card"><div class="bio-l">HOMA-IR (calculated)</div><div class="score-big"><b>' + round(x.homa_ir) + '</b></div><p class="small muted">From fasting glucose and insulin. No diagnostic cut-off is applied; thresholds vary by population.</p></div>';
        var key = Object.keys(x).filter(function (q) { return typeof x[q] === 'number'; })[0];
        return '<div class="score-card"><div class="bio-l">' + esc(a.name || k) + '</div><div class="score-big"><b>' + (key ? round(x[key]) : '-') + '</b></div><p class="small muted">' + esc(r.interpretation_text || '') + '</p></div>';
      }).join('') + (!runs['endo.diabetes.homa_ir'] && homaObs ? '<div class="score-card"><div class="bio-l">HOMA-IR (entered)</div><div class="score-big"><b>' + esc(homaObs.value) + '</b></div></div>' : '') + '</div></section>';
    }
    // biomarkers
    h += '<section class="rep-sec"><h3>Biomarker results</h3>' + biomarkerTable() + '</section>';
    // panels
    var panels = Object.keys(runs).filter(function (k) { return runs[k].output_type === 'lab_panel'; });
    if (panels.length) h += '<section class="rep-sec"><h3>Panels reviewed</h3><div class="panel-chips">' + panels.map(function (k) {
      var s = (runs[k].result || {}).summary || {};
      return '<div class="pchip"><b>' + esc((S.assessments[k] || {}).name || k) + '</b><span>' + esc(s.present) + ' present' + (s.out_of_range ? ', <em>' + esc(s.out_of_range) + ' outside range</em>' : ', all in range') + '</span></div>';
    }).join('').replace(/&lt;em&gt;|&lt;\/em&gt;/g, '') + '</div></section>';
    // insight
    h += '<section class="rep-sec insight"><h3>AI insight report</h3><p class="muted small">Generated by the language-model insight engine from the values above. Explanations only, not a diagnosis.</p><div id="insightBox"><div class="progress">' + loading('Writing your insight report. This usually takes 20 to 40 seconds') + ' <span id="insElapsed" class="muted small">0 s</span><div class="pbar"><i></i></div></div></div></section>';
    // limitations
    var lim = [], seen = {};
    Object.keys(runs).forEach(function (k) { (runs[k].limitations || []).forEach(function (l) { if (!seen[l]) { seen[l] = 1; lim.push(l); } }); });
    var errList = Object.keys(errors).filter(function (k) { return BIOAGE.every(function (b) { return b[0] !== k; }); });
    h += '<section class="rep-sec"><h3>Limitations</h3>' + list(lim) +
      (errList.length ? '<p class="small muted">Not run: ' + esc(errList.map(function (k) { return ((S.assessments[k] || {}).name || k) + ' (' + errors[k] + ')'; }).join('; ')) + '</p>' : '') +
      '<div class="disclaimer"><b>Not a diagnosis.</b> This report summarises the values provided and research or validated estimates. Discuss it with a qualified healthcare professional before making health decisions.</div></section>';
    $('reportBox').innerHTML = h;
    $('h-report').focus({ preventScroll: true });
  }
  $('printReport').addEventListener('click', function () { document.body.classList.add('print-report'); window.print(); });
  window.addEventListener('afterprint', function () { document.body.classList.remove('print-report'); });

  // ---------- history ----------
  function loadHistory() {
    var box = $('histBox'); box.innerHTML = loading();
    return api(pp('/assessments')).then(function (r) {
      var items = (r && r.assessments) || (Array.isArray(r) ? r : []);
      if (!items.length) { box.innerHTML = '<p class="muted">No assessments yet. Your runs will appear here.</p>'; return; }
      items.sort(function (x, y) { return (y.created_at || '').localeCompare(x.created_at || ''); });
      box.innerHTML = '<div class="tbl"><table><thead><tr><th scope="col">Date</th><th scope="col">Assessment</th><th scope="col"><span class="sr">Open</span></th></tr></thead><tbody>' +
        items.map(function (it) {
          return '<tr><td class="small">' + esc(fmtDateTime(it.created_at)) + '</td><td>' + esc(it.assessment_name || (S.assessments[it.assessment_id] && S.assessments[it.assessment_id].name) || it.assessment_id) + '</td>' +
            '<td><button type="button" class="btn ghost sm" data-hid="' + esc(it.id) + '">View</button></td></tr>';
        }).join('') + '</tbody></table></div>';
    }).catch(function (err) { box.innerHTML = errHtml(err.message); });
  }
  $('histBox').addEventListener('click', function (e) {
    var b = e.target.closest('[data-hid]'); if (!b) return;
    $('resultCard').hidden = false; $('resultBox').innerHTML = loading();
    api(pp('/assessments/' + encodeURIComponent(b.dataset.hid))).then(renderResult).catch(function (err) { $('resultBox').innerHTML = errHtml(err.message); });
  });
  $('refreshHist').addEventListener('click', loadHistory);

  // ---------- chat ----------
  function toggleChat(open) {
    $('chatPanel').hidden = !open; $('chatToggle').setAttribute('aria-expanded', String(open));
    if (open) $('chatInput').focus(); else $('chatToggle').focus();
  }
  $('chatToggle').addEventListener('click', function () { toggleChat($('chatPanel').hidden); });
  $('chatClose').addEventListener('click', function () { toggleChat(false); });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && !$('chatPanel').hidden) toggleChat(false); });
  function addMsg(cls, html) { var m = el('div', { 'class': 'msg ' + cls }, html); $('chatLog').appendChild(m); $('chatLog').scrollTop = 1e9; return m; }
  $('chatForm').addEventListener('submit', function (e) {
    e.preventDefault();
    var text = $('chatInput').value.trim(); if (!text) return;
    if (!S.session) { addMsg('bot', 'Start a patient session first.'); return; }
    addMsg('user', esc(text)); $('chatInput').value = '';
    var pending = addMsg('bot', loading('Thinking'));
    var ctx = {};
    if (S.lastResult && S.lastResult.id) ctx.assessment_id = S.lastResult.id; else if (S.currentAid) ctx.assessment_id = S.currentAid;
    if (S.specialty) ctx.specialty = S.specialty;
    api(pp('/chat'), { method: 'POST', body: { message: text, context: ctx, mode: 'text' } }).then(function (r) {
      var h = '';
      if (r.safety && r.safety.escalated) h += '<div class="escalate" role="alert">' + esc(r.safety.reason || 'This may need urgent medical attention.') + ' Contact a healthcare professional or emergency services.</div>';
      h += esc(r.reply || '');
      if (r.sources && r.sources.length) h += '<div class="src">Sources: ' + r.sources.map(function (s) { return esc(s.type) + (s.ref ? ' (' + esc(typeof s.ref === 'string' ? s.ref : JSON.stringify(s.ref)) + ')' : ''); }).join(', ') + '</div>';
      pending.innerHTML = h;
    }).catch(function (err) { pending.innerHTML = errHtml(err.message); });
  });

  // ---------- init ----------
  updateStepper();
  loadClassification().then(function () { var s = loadSession(); if (s) setSession(s); });
})();
