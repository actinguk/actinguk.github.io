import { ordinalDateLabel } from './editorial-date-labels.mjs';

const escape = value => String(value ?? '').replace(/&/g, '&amp;')
  .replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

export function archiveCard({ r, image = r.image }) {
  const media = image ? '<span class="archive-media"><img class="newsroom-thumb" src="' +
    escape(image.src) + '" alt="' + escape(image.alt) + '" width="' + escape(image.width) +
    '" height="' + escape(image.height) + '" loading="lazy" decoding="async">' +
    '<span class="newsroom-credit">' + escape(image.credit) + '</span></span>' : '';
  return '<a class="tile" href="' + escape(r.url) + '"><span class="eyebrow">' +
    escape(r.category) + ' · <time datetime="' + escape(r.date) + '">' +
    escape(ordinalDateLabel(r.date)) + '</time></span><strong>' + escape(r.title) +
    '</strong><p>' + escape(r.description) + '</p>' + media +
    '<span class="archive-read">Read article</span></a>';
}
