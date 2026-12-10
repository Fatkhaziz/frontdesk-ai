import { test } from 'node:test';
import assert from 'node:assert/strict';
import { JSDOM } from 'jsdom';
const dom = new JSDOM('<div id="root"></div>', { url: 'http://localhost/' });
for (const key of ['window', 'document', 'HTMLElement', 'Event']) globalThis[key] = dom.window[key];
globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const { createElement, act } = await import('react');
const { createRoot } = await import('react-dom/client');
const { default: VehiclePhoto } = await import('../src/VehiclePhoto.tsx');
const root = createRoot(document.getElementById('root'));

test('vehicle images have no caption below the photo and credit details start closed', async () => {
  await act(async () => root.render(createElement(VehiclePhoto, {
    facts: { make: 'Honda', model: 'Accord Hybrid', year: 2022 },
  })));
  assert.equal(document.querySelector('figcaption'), null);
  assert.equal(document.querySelector('details').open, false);
  assert.equal(document.querySelector('summary').getAttribute('aria-label'), 'Photo details');
  assert.ok(document.querySelector('.photo-credit a').href.startsWith('https://commons.wikimedia.org/'));
});

test('failed catalog thumbnails fall back to the original image with attribution', async () => {
  await act(async () => root.render(createElement(VehiclePhoto, { key: 'remote', facts: {
    make: 'Mazda', model: 'CX-5', year: 2021,
    catalog_photo: { image_url: 'https://thumb.wikimedia.org/wikipedia/commons/thumb/a/ab/Car.jpg/960px-Car.jpg',
      source_url: 'https://commons.wikimedia.org/wiki/File:Car.jpg', author: 'Test photographer',
      license: 'CC BY 4.0', license_url: 'https://creativecommons.org/licenses/by/4.0' },
  } })));
  await act(async () => document.querySelector('img').dispatchEvent(new Event('error')));
  assert.equal(document.querySelector('img').getAttribute('src'), 'https://upload.wikimedia.org/wikipedia/commons/a/ab/Car.jpg');
  assert.match(document.querySelector('.photo-credit').textContent, /Test photographer/);
});
