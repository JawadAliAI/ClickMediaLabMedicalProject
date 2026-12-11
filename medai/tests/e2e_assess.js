// Headless end-to-end check of combined/static/assess.html against a running gateway.
// Usage: node e2e_assess.js [outDir]   (needs playwright-core resolvable + a Chromium; set CHROME_EXE to override)
const path = require('path');
let chromium;
try { ({ chromium } = require('playwright-core')); } catch (e) { ({ chromium } = require(path.resolve(process.env.PW_DIR || '.', 'node_modules/playwright-core'))); }
const exe = process.env.CHROME_EXE || process.env.LOCALAPPDATA + '/ms-playwright/chromium-1208/chrome-win64/chrome.exe';
const BASE = process.env.BASE || 'http://127.0.0.1:9100';
const out = process.argv[2] || '.';
const shot = n => path.join(out, n);
(async () => {
  const b = await chromium.launch({ executablePath: exe });
  const page = await (await b.newContext({ viewport: { width: 1280, height: 900 } })).newPage();
  const errs = [];
  page.on('pageerror', e => errs.push('PAGEERR ' + e.message));
  page.on('response', r => { if (r.status() >= 400 && !/favicon/.test(r.url())) errs.push(r.status() + ' ' + r.url()); });
  await page.goto(BASE + '/static/assess.html');
  await page.fill('#displayName', 'Alex Morgan'); await page.click('#createForm button');
  await page.waitForSelector('#allBm .bm', { state: 'attached' });
  const total = await page.$$eval('#allBm .bm', x => x.length);
  await page.click('.report-cta [data-fill]');
  const filled = await page.$$eval('#allBm .bm', x => x.filter(b => b.querySelector('input').value !== '').length);
  const tagged = await page.$$eval('#allBm .bm.is-filled', x => x.length);
  const words = await page.evaluate(() => /\b(sample|demo)\b/i.test(document.body.innerText));
  console.log(`all-biomarkers fields: ${total}, filled: ${filled}, tagged normal-range: ${tagged}, note visible: ${await page.isVisible('#fillNote')}, words sample/demo present: ${words}`);
  console.log('profile age/sex:', await page.inputValue('#pf_age'), await page.inputValue('#pf_sex'));
  await page.click('#expandAll');
  await page.screenshot({ path: shot('e2e_form.png'), fullPage: false });
  await page.locator('#sec-all').screenshot({ path: shot('e2e_all.png') });
  const t0 = Date.now();
  await page.click('#genReport');
  await page.waitForSelector('#reportBox .rep-head', { timeout: 120000 });
  console.log('report skeleton after', Math.round((Date.now() - t0) / 1000), 's');
  await page.waitForFunction(() => { const b = document.getElementById('insightBox'); return b && !b.querySelector('.spinner'); }, null, { timeout: 180000 });
  console.log('insight done after', Math.round((Date.now() - t0) / 1000), 's');
  const r = await page.evaluate(() => ({
    chrono: document.querySelector('.rep-age-v')?.textContent,
    bio: [...document.querySelectorAll('.bio-card')].map(c => c.querySelector('.bio-l').textContent + '=' + c.querySelector('.bio-v').textContent + ' ' + (c.querySelector('.delta')?.textContent || c.querySelector('.muted')?.textContent || '')),
    rows: document.querySelectorAll('.bt-group .rbar-row').length, groups: document.querySelectorAll('.bt-group').length,
    summary: document.querySelector('.bt-sum')?.textContent,
    egfr: document.querySelector('.stagebar .on')?.textContent, scores: [...document.querySelectorAll('.score-card .bio-l')].map(x => x.textContent),
    insight: [...document.querySelectorAll('#insightBox h4')].map(x => x.textContent), insightErr: document.querySelector('#insightBox .err')?.textContent,
    sys: document.querySelectorAll('#insightBox .sys-card').length, lim: document.querySelectorAll('#reportBox .rep-sec:last-child li').length
  }));
  console.log(JSON.stringify(r, null, 1));
  await page.locator('#reportCard').screenshot({ path: shot('e2e_report.png') });
  await page.emulateMedia({ media: 'print' }); await page.evaluate(() => document.body.classList.add('print-report'));
  await page.pdf({ path: shot('e2e_report.pdf') }).catch(e => console.log('pdf', e.message));
  console.log('ERRORS:', errs);
  await b.close();
})();
