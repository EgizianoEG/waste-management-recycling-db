// Use the same measured SVG geometry for screen and print.
const { chromium } = require('playwright');
const fs = require('node:fs');
const path = require('node:path');

// Draw keys below identifier underscores, allowing for individual glyph advances.
const finish = () => {
  const svg = document.querySelector('svg');
  // Graphviz positions each style run with Pango metrics. Browser advances
  // can be wider, especially before a separately underlined identifier.
  // Reflow adjacent runs only within the same cell and baseline, before
  // computing the key strokes. A shape or a new row breaks the sequence.
  for (const run of svg.querySelectorAll('text + text')) {
    const prev = run.previousElementSibling;
    if (run.getAttribute('y') !== prev.getAttribute('y') ||
        [prev, run].some(t => t.getAttribute('text-anchor') !== 'start')) continue;
    const end = +prev.getAttribute('x') + prev.getComputedTextLength();
    if (+run.getAttribute('x') < end) run.setAttribute('x', end);
  }
  for (const label of svg.querySelectorAll('text[text-decoration="underline"]')) {
    label.removeAttribute('text-decoration');
    const size = +label.getAttribute('font-size');
    const y = +label.getAttribute('y') + size * 0.30;
    for (const match of label.textContent.matchAll(/[^,\s]+/g)) {
      const line = document.createElementNS(svg.namespaceURI, 'line');
      const x = label.getStartPositionOfChar(match.index).x;
      const width = label.getSubStringLength(match.index, match[0].length);
      line.setAttribute('x1', x);
      line.setAttribute('x2', x + width);
      line.setAttribute('y1', y);
      line.setAttribute('y2', y);
      line.setAttribute('stroke', label.getAttribute('fill') || '#172132');
      line.setAttribute('stroke-width', size * 0.065);
      label.after(line);
    }
  }
  for (const node of svg.querySelectorAll('g.node')) {
    if (node.querySelector('ellipse') && node.textContent.trim().endsWith('*')) {
      for (const line of node.querySelectorAll('polyline, line'))
        line.setAttribute('stroke-dasharray','3 2');
    }
  }
  // Route captions above long inter-module connectors on the module map.
  for (const cluster of svg.querySelectorAll('g.cluster')) {
    const labels = [...cluster.querySelectorAll('text')];
    for (const label of labels) {
      const {x, y, width, height} = label.getBBox();
      const backing = document.createElementNS(svg.namespaceURI, 'rect');
      for (const [key, value] of Object.entries({x, y, width, height, fill: '#fbfbfd'}))
        backing.setAttribute(key, value);
      cluster.parentNode.append(backing);
    }
    cluster.parentNode.append(...labels);
  }
  return [new XMLSerializer().serializeToString(svg), svg.textContent];
};

async function render(browser, { svg, output, dpi }) {
  const page = await browser.newPage({ offline: true, deviceScaleFactor: dpi ? dpi / 96 : 1 });
  try {
    const raw = fs.readFileSync(svg, 'utf8');
    await page.setContent('<!doctype html><style>body{margin:0}svg{display:block}' +
      '*{-webkit-print-color-adjust:exact}</style>' + raw.slice(raw.indexOf('<svg')));
    const [xml, text] = await page.evaluate(finish);
    const bad = text.match(/[\p{Extended_Pictographic}\uFFFD\u2014]|\bLecture\s*\d/iu);
    if (bad) throw Error(svg + ' unexpected symbol ' + bad[0]);
    fs.writeFileSync(svg, xml + '\n');
    const {width, height} = await page.locator('svg').boundingBox();
    if (dpi) {
      await page.setViewportSize({width: Math.ceil(width), height: Math.ceil(height)});
      await page.screenshot({path:output});
    } else {
      const poster = /^(08|15|16)_/.test(path.basename(svg));
      const before = path.basename(svg).startsWith('09_');
      const dims = poster ? [594, 841] : before ? [420, 594] : [297, 420];
      const [w, h] = width > height ? dims.reverse() : dims;
      await page.addStyleTag({content:
        `@page { size: ${w}mm ${h}mm; margin: 0 }
         body { padding: 10mm }
         svg { width: ${w-20}mm; height: ${h-20}mm }`});
      await page.pdf({path:output, preferCSSPageSize:true, printBackground:true});
    }
  } finally {
    await page.close();
  }
}

async function main() {
  const channel = process.env.DIAGRAM_BROWSER ?? (process.platform === 'win32' ? 'msedge' : '');
  const browser = await chromium.launch({channel: channel || undefined});
  try {
    for (const job of JSON.parse(fs.readFileSync(0, 'utf8'))) await render(browser, job);
  } finally {
    await browser.close();
  }
}

main().catch(error => { console.error(error); process.exitCode = 1; });
