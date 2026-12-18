// Render poster.html to a print-ready 24 x 36 in PDF and a 2x PNG.
// Needs Node with Playwright (npm install playwright; npx playwright install chromium)
// and internet access for Google Fonts.   node poster/make_pdf.js
const path = require('path');
const { chromium } = require('playwright');

(async () => {
  const dir = __dirname;
  const out = path.join(dir, 'MAGICC_poster_24x36');
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 2304, height: 3456 }, deviceScaleFactor: 2 });
  await page.goto('file://' + path.join(dir, 'poster.html'));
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
    return { bad: bad.slice(0, 10), mainScroll: main.scrollHeight - main.clientHeight };
  });
  console.log('overflow check:', JSON.stringify(over));
  await page.screenshot({ path: out + '.png' });
  if (!process.argv.includes('--png-only'))
    await page.pdf({ path: out + '.pdf', width: '24in', height: '36in', printBackground: true,
      margin: { top: 0, right: 0, bottom: 0, left: 0 }, pageRanges: '1' });
  await browser.close();
  console.log('Wrote ' + out + '.png' + (process.argv.includes('--png-only') ? '' : ' and .pdf'));
})();
