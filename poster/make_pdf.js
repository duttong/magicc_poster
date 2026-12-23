// Render poster.html to a print-ready 24 x 36 in PDF and a 2x PNG, or with the
// argument "landscape", poster_landscape.html to 36 x 24 in.
// Needs Node with Playwright (npm install playwright; npx playwright install chromium)
// and internet access for Google Fonts.   node poster/make_pdf.js
const path = require('path');
const { chromium } = require('playwright');

(async () => {
  const dir = __dirname;
  const land = process.argv.includes('landscape');
  const [w, h] = land ? [36, 24] : [24, 36];
  const out = path.join(dir, `MAGICC_poster_${w}x${h}`);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: w * 96, height: h * 96 }, deviceScaleFactor: 2 });
  await page.goto('file://' + path.join(dir, land ? 'poster_landscape.html' : 'poster.html'));
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(800);
  // report anything that spills out of the page or its box
  const over = await page.evaluate(() => {
    const root = document.body.firstElementChild, r = root.getBoundingClientRect(), bad = [];
    for (const el of root.querySelectorAll('*')) {
      const b = el.getBoundingClientRect();
      if (b.width && (b.bottom > r.bottom + 1 || b.right > r.right + 1)) bad.push(el.tagName + ' ' + (el.textContent || '').slice(0, 40));
    }
    const main = document.querySelector('main');
    const panels = [...document.querySelectorAll('section.panel')].map(s => {
      const free = s.clientHeight - parseFloat(getComputedStyle(s).paddingTop) - [...s.children].reduce((n, c) => n + c.offsetHeight, 0);
      return Math.round(free);   // px left over for the gaps between blocks
    });
    return { bad: bad.slice(0, 10), mainScroll: main.scrollHeight - main.clientHeight, panelFree: panels };
  });
  console.log('overflow check:', JSON.stringify(over));
  await page.screenshot({ path: out + '.png' });
  if (!process.argv.includes('--png-only'))
    await page.pdf({ path: out + '.pdf', width: w + 'in', height: h + 'in', printBackground: true,
      margin: { top: 0, right: 0, bottom: 0, left: 0 }, pageRanges: '1' });
  await browser.close();
  console.log('Wrote ' + out + '.png' + (process.argv.includes('--png-only') ? '' : ' and .pdf'));
})();
