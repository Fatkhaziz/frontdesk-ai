import { useState } from "react";
import type { CatalogPhoto, Facts } from "./domain";
import { vehicleName } from "./domain";
import credits from "./vehicle-photos/credits.json";

const models = [
  { image: "civic", name: /^honda civic (?:hatchback|5dr)\b/i, first: 2017, last: 2021 },
  { image: "accord", name: /^honda accord hybrid\b/i, first: 2021, last: 2022 },
  { image: "outback", name: /^subaru outback\b/i, first: 2020, last: 2022 },
  { image: "highlander", name: /^toyota highlander\b/i, first: 2020, last: 2022 },
  { image: "bolt", name: /^chevrolet bolt ev\b/i, first: 2022, last: 2023 },
  { image: "telluride", name: /^kia telluride\b/i, first: 2020, last: 2022 },
  { image: "rav4", name: /^toyota rav4\b/i, first: 2019, last: 2021 },
  { image: "camry", name: /^toyota camry\b/i, first: 2021, last: 2024 },
] as const;

export function bundledPhoto(facts: Pick<Facts, "year" | "make" | "model">): CatalogPhoto | undefined {
  const model = models.find(({ first, last, name }) =>
    facts.year >= first && facts.year <= last && name.test(facts.make + " " + facts.model));
  const credit = model && (credits as Record<string, { author: string; license: string; url: string; licenseUrl: string }>)[model.image];
  if (!model || !credit) return;
  return { image_url: `/assets/vehicles/${model.image}.webp`, source_url: credit.url,
    author: credit.author, license: credit.license, license_url: credit.licenseUrl };
}

export default function VehiclePhoto({ facts }: { facts: Facts }) {
  const [failed, setFailed] = useState<string[]>([]);
  const bundled = bundledPhoto(facts);
  const photos = [facts.catalog_photo, bundled].filter((photo): photo is CatalogPhoto => !!photo);
  const choices: { source: string; credit?: CatalogPhoto }[] = [];
  if (facts.uploaded_photo?.startsWith("data:image/jpeg;base64,")) choices.push({ source: facts.uploaded_photo });
  if (facts.photo_url?.startsWith("https://")) choices.push({ source: facts.photo_url });
  for (const photo of photos) {
    choices.push({ source: photo.image_url, credit: photo });
    const original = photo.image_url.match(/^https:\/\/(?:thumb|upload)\.wikimedia\.org\/wikipedia\/commons\/thumb\/(.+)\/[^/]+$/);
    if (original) choices.push({ source: "https://upload.wikimedia.org/wikipedia/commons/" + original[1], credit: photo });
  }
  const { source, credit } = choices.find((choice) => !failed.includes(choice.source)) || {};
  if (!source) return null;
  return <figure className="vehicle-photo">
    <img
      src={source}
      alt={vehicleName(facts).trim()}
      loading="lazy"
      referrerPolicy="no-referrer"
      onError={() => setFailed((previous) => [...previous, source])}
    />
    {credit && <details className="photo-details">
      <summary aria-label="Photo details" title="Photo details">i</summary>
      <div className="photo-credit">
        <p>Catalog photo. Appearance may vary.</p>
        <a href={credit.source_url} target="_blank" rel="noreferrer">{credit.author || "Wikimedia Commons"}</a>
        {" · "}{credit.license_url ? <a href={credit.license_url} target="_blank" rel="noreferrer">{credit.license}</a> : credit.license}
        {bundled?.image_url === source && <small>Resized and converted to WebP.</small>}
      </div>
    </details>}
  </figure>;
}
