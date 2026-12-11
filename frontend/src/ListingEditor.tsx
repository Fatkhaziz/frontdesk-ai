import { useRef, useState } from "react";
import VehiclePhoto, { bundledPhoto } from "./VehiclePhoto";
import VehicleCatalogPicker from "./VehicleCatalogPicker";
import { prepareVehiclePhoto } from "./vehiclePhotoUpload";
import {
  Api,
  Run,
  Car,
  Facts,
  blank,
  CatalogPhoto,
  money,
  vehicleName,
  dollarsToCents,
  validateFacts,
} from "./domain";
type Props = {
  stage: number;
  setStage: (n: number) => void;
  car: Car | null;
  api: Api;
  run: Run;
  busy: boolean;
  aiEnabled: boolean;
  isOwner: boolean;
  refresh: () => Promise<void>;
  onSaved: (c: Car) => void;
  onDeleted: () => void;
  notify: (s: string) => void;
};
export default function ListingEditor({
  stage,
  setStage,
  car,
  api,
  run,
  busy,
  aiEnabled,
  isOwner,
  refresh,
  onSaved,
  onDeleted,
  notify,
}: Props) {
  const [facts, setFacts] = useState<Facts>(car?.facts || blank);
  const [price, setPrice] = useState(
    car ? String(car.facts.price / 100) : "",
  );
  const photoLookup = useRef(0);
  const [photoSearching, setPhotoSearching] = useState(false);
  const [photoNotice, setPhotoNotice] = useState("");
  const [description, setDescription] = useState(car?.description || "");
  const [featureText, setFeatureText] = useState(
    (car?.facts.features || []).join(", "),
  );
  const [approved, setApproved] = useState(false),
    [generating, setGenerating] = useState(false);
  const dirty =
    !car ||
    JSON.stringify(facts) !== JSON.stringify(car.facts) ||
    price !== String(car.facts.price / 100) ||
    description !== car.description ||
    featureText !== (car.facts.features || []).join(", ");
  function update(key: string, value: string) {
    const identityChanged = ["year", "make", "model"].includes(key);
    if (identityChanged) {
      photoLookup.current += 1;
      setPhotoSearching(false);
      setPhotoNotice("");
    }
    setFacts({
      ...facts,
      ...(identityChanged ? { catalog_photo: null } : {}),
      ...(identityChanged && facts.epa_vehicle_id ? {
        epa_vehicle_id: null, mpg_combined: null, mpge_combined: null,
        fuel_type: null, drivetrain: null, transmission: null,
      } : {}),
      [key]: ["year", "mileage"].includes(key)
        ? value === ""
          ? NaN
          : Number(value)
        : value,
    });
    setApproved(false);
  }
  async function findPhoto() {
    if (facts.uploaded_photo || facts.photo_url || facts.catalog_photo || bundledPhoto(facts)) return;
    if (!facts.make.trim() || !facts.model.trim() || !Number.isInteger(facts.year) || facts.year < 1984) return;
    const request = ++photoLookup.current;
    const identity = { year: facts.year, make: facts.make.trim(), model: facts.model.trim() };
    setPhotoSearching(true);
    setPhotoNotice("");
    try {
      const query = new URLSearchParams({ year: String(identity.year), make: identity.make, model: identity.model });
      const photo: CatalogPhoto | null = await api("/vehicle-specs/photo?" + query);
      if (request !== photoLookup.current) return;
      if (photo) {
        setFacts((current) => current.year === identity.year && current.make.trim() === identity.make &&
          current.model.trim() === identity.model && !current.photo_url && !current.uploaded_photo ? { ...current, catalog_photo: photo } : current);
        setApproved(false);
      } else {
        setPhotoNotice("No matching catalog photo found. Upload your photo below.");
      }
    } catch {
      if (request === photoLookup.current) setPhotoNotice("Photo search is temporarily unavailable. Try again or upload your photo.");
    } finally {
      if (request === photoLookup.current) setPhotoSearching(false);
    }
  }
  function currentFacts() {
    const features = new Map<string, string>();
    for (const item of featureText.split(",")) {
      const label = item.trim();
      if (label && !features.has(label.toLowerCase())) features.set(label.toLowerCase(), label);
    }
    const next = {
      ...facts,
      make: facts.make.trim(),
      model: facts.model.trim(),
      price: dollarsToCents(price),
      features: [...features.values()],
      photo_url: facts.photo_url?.trim() || null,
    };
    validateFacts(next);
    if (next.photo_url) {
      const url = new URL(next.photo_url, location.origin);
      if (!next.photo_url.startsWith("https://") || url.protocol !== "https:" || url.username || url.password)
        throw Error("Enter a valid HTTPS photo URL.");
    }
    return next;
  }
  async function saveDraft() {
    const next = currentFacts();
    if (car && !dirty) return car;
    const saved = await api(
      car ? "/listings/" + car.id : "/listings",
      car ? "PATCH" : "POST",
      {
        facts: next,
        description,
        ...(car ? { expected_revision: car.revision } : {}),
      },
    );
    onSaved(saved);
    await refresh();
    return saved as Car;
  }
  return (
    <div className="editor">
      <div className="section-heading">
        <div>
          <p className="eyebrow">Listing workspace</p>
          <h2>{car ? vehicleName(car.facts) : "New listing"}</h2>
        </div>
        <span className={"badge " + (car?.published_revision ? "green" : "")}>
          {car?.published_revision ? "Published" : "Draft"}
        </span>
      </div>
      <div className="stage-nav" aria-label="Listing stages">
        {["Vehicle details", "AI description", "Review and publish"].map(
          (name, i) => (
            <button
              key={name}
              disabled={busy}
              aria-current={stage === i + 1 ? "step" : undefined}
              onClick={() => setStage(i + 1)}
            >
              <span className="step">{i + 1}</span>
              {name}
            </button>
          ),
        )}
      </div>
      <section hidden={stage !== 1} className="stage">
        <h3>
          <span className="step">1</span>Vehicle details
        </h3>
        <p>Enter the facts customers can rely on. Prices are in US dollars.</p>
        <VehicleCatalogPicker api={api} run={run} busy={busy} onSelect={(selected) => {
          photoLookup.current += 1;
          setPhotoSearching(false);
          setPhotoNotice(selected.catalog_photo || bundledPhoto(selected as Facts) ? "" : "No matching catalog photo found. Upload your photo below.");
          setFacts((prior) => ({
            ...prior,
            ...((prior.year !== selected.year || prior.make !== selected.make || prior.model !== selected.model) ?
              { photo_url: null, uploaded_photo: null } : {}),
            ...selected,
          }));
          setApproved(false);
          notify("EPA details added. Review them before saving.");
        }} />
        <div className="field-grid">
          <label>
            Make
            <input
              value={facts.make}
              maxLength={80}
              onChange={(e) => update("make", e.target.value)}
              onBlur={findPhoto}
            />
          </label>
          <label>
            Model
            <input
              value={facts.model}
              maxLength={80}
              onChange={(e) => update("model", e.target.value)}
              onBlur={findPhoto}
            />
          </label>
          <label>
            Year
            <input
              type="number"
              min={1886}
              max={new Date().getFullYear() + 1}
              value={Number.isNaN(facts.year) ? "" : facts.year}
              onChange={(e) => update("year", e.target.value)}
              onBlur={findPhoto}
            />
          </label>
          <label>
            Price (USD)
            <input
              aria-label="Price (USD)"
              inputMode="decimal"
              value={price}
              onChange={(e) => {
                setPrice(e.target.value);
                setApproved(false);
              }}
              aria-describedby="price-help"
            />
            <small id="price-help">For example, 23500 means $23,500.</small>
          </label>
          <label>
            Mileage (miles)
            <input
              type="number"
              min={0}
              max={10000000}
              step={1}
              value={Number.isNaN(facts.mileage) ? "" : facts.mileage}
              onChange={(e) => update("mileage", e.target.value)}
            />
          </label>
          <label>
            Availability
            <select
              value={facts.availability}
              onChange={(e) => update("availability", e.target.value)}
            >
              {["available", "reserved", "sold"].map((v) => (
                <option key={v}>{v}</option>
              ))}
            </select>
          </label>
          {(
            [
              [
                "body_style",
                "Body style",
                ["sedan", "suv", "hatchback", "truck", "coupe", "wagon", "van"],
              ],
              [
                "fuel_type",
                "Fuel type",
                ["gasoline", "diesel", "hybrid", "electric", "plug_in_hybrid"],
              ],
              ["drivetrain", "Drivetrain", ["fwd", "rwd", "awd", "4wd"]],
              ["transmission", "Transmission", ["automatic", "manual"]],
            ] as const
          ).map(([key, label, options]) => (
            <label key={key}>
              {label}
              <select
                value={facts[key] || ""}
                onChange={(e) => {
                  setFacts({ ...facts, [key]: e.target.value || null });
                  setApproved(false);
                }}
              >
                <option value="">Not provided</option>
                {options.map((v) => (
                  <option key={v} value={v}>
                    {v.replaceAll("_", " ").toUpperCase()}
                  </option>
                ))}
              </select>
            </label>
          ))}
          {(
            [
              ["seats", "Seats", 1, 15],
              ["mpg_combined", "Documented combined MPG", 1, 150],
              ["mpge_combined", "Documented combined MPGe", 1, 250],
              ["cargo_cubic_feet", "Cargo space (cubic feet)", 1, 500],
            ] as const
          ).map(([key, label, min, max]) => (
            <label key={key}>
              {label}
              <input
                type="number"
                aria-label={label}
                min={min}
                max={max}
                step={key === "seats" ? 1 : "any"}
                value={facts[key] ?? ""}
                onChange={(e) => {
                  setFacts({
                    ...facts,
                    ...(["mpg_combined", "mpge_combined"].includes(key) ? { epa_vehicle_id: null } : {}),
                    [key]:
                      e.target.value === "" ? null : Number(e.target.value),
                  });
                  setApproved(false);
                }}
              />
              <small>
                Leave blank when unknown. Enter documented values only.
              </small>
            </label>
          ))}
          <div className="full-width">
            {facts.epa_vehicle_id && <a href={"https://www.fueleconomy.gov/feg/Find.do?action=sbs&id=" + facts.epa_vehicle_id}
              target="_blank" rel="noreferrer">EPA source for these estimates ↗</a>}
          </div>
          <div className="full-width photo-upload">
            <label>
              Upload photo
              <input type="file" accept="image/jpeg,image/png,image/webp" disabled={busy}
                onChange={(event) => {
                  const file = event.currentTarget.files?.[0];
                  event.currentTarget.value = "";
                  if (file) run(async () => {
                    const uploaded = await prepareVehiclePhoto(file);
                    photoLookup.current += 1;
                    setPhotoSearching(false);
                    setPhotoNotice("Photo added. Save the listing to keep it.");
                    setFacts((current) => ({ ...current, uploaded_photo: uploaded, photo_url: null }));
                    setApproved(false);
                  });
                }} />
              <small>Choose a JPG, PNG or WebP image from your device.</small>
            </label>
            {facts.uploaded_photo && <button type="button" disabled={busy} onClick={() => {
              setFacts((current) => ({ ...current, uploaded_photo: null }));
              setApproved(false);
              setPhotoNotice("");
            }}>Remove uploaded photo</button>}
          </div>
          <div className="full-width">
            <VehiclePhoto facts={facts} />
            {photoSearching && <small role="status">Finding vehicle photo…</small>}
            {photoNotice && <small role="status">{photoNotice}</small>}
            {!facts.uploaded_photo && !facts.photo_url && !facts.catalog_photo && !bundledPhoto(facts) &&
              <button type="button" disabled={busy || photoSearching || !facts.make.trim() || !facts.model.trim() || !Number.isInteger(facts.year)}
                onClick={findPhoto}>Find vehicle photo</button>}
          </div>
          <label className="full-width">
            Documented features
            <input
              value={featureText}
              maxLength={1000}
              onChange={(e) => {
                setFeatureText(e.target.value);
                setApproved(false);
              }}
            />
            <small>
              Comma-separated. These facts become available for comparison only
              after publication.
            </small>
          </label>
        </div>
        <button
          disabled={busy}
          onClick={() =>
            run(async () => {
              await saveDraft();
              setStage(2);
              notify(
                "Private draft saved. Review its saved revision before publishing.",
              );
            })
          }
        >
          Save vehicle details
        </button>
      </section>
      <section hidden={stage !== 2} className="stage">
        <h3>
          <span className="step">2</span>AI description
        </h3>
        <p>
          Grok drafts from your facts. You review the wording and decide what
          goes public.
        </p>
        <div className="actions">
          <button
            className="primary"
            disabled={busy || !aiEnabled}
            onClick={() =>
              run(async () => {
                currentFacts();
                setGenerating(true);
                try {
                  const saved = await saveDraft();
                  const result = await api(
                    "/listings/" + saved.id + "/draft",
                    "POST",
                    { expected_revision: saved.revision },
                  );
                  onSaved(result);
                  await refresh();
                  notify(
                    "Grok description saved as a private draft. Review or edit it before publishing.",
                  );
                } finally {
                  setGenerating(false);
                }
              })
            }
          >
            {generating ? "Grok is drafting…" : "Generate with Grok"}
          </button>
          <button
            disabled={busy}
            onClick={() =>
              run(async () => {
                const f = currentFacts();
                setDescription(
                  `${vehicleName(f)}. Listed at ${money(f.price)} USD with ${f.mileage.toLocaleString()} miles. Availability: ${f.availability}.`,
                );
                setApproved(false);
                notify(
                  "Formatted from entered facts without AI. Save the description when ready.",
                );
              })
            }
          >
            Format facts without AI
          </button>
        </div>
        <small>
          Each Grok click can make one paid API request. The formatter is free
          and does not use AI.
        </small>
        {!aiEnabled && (
          <p>
            Grok drafting is unavailable. You can still write or format a
            description.
          </p>
        )}
        <label>
          Listing description
          <textarea
            value={description}
            maxLength={3000}
            onChange={(e) => {
              setDescription(e.target.value);
              setApproved(false);
            }}
          />
        </label>
        <button
          disabled={busy}
          onClick={() =>
            run(async () => {
              await saveDraft();
              setStage(3);
              notify("Description saved. Review the saved revision below.");
            })
          }
        >
          Save description
        </button>
      </section>
      <section hidden={stage !== 3} className="stage review">
        <h3>
          <span className="step">3</span>Review and publish
        </h3>
        {!isOwner && <p className="notice">A business owner must review, publish or unpublish listings.</p>}
        {car ? (
          <>
            <p>
              <strong>Saved revision {car.revision}</strong>
              <span className="separator">·</span>Public revision{" "}
              {car.published_revision ?? "none"}
            </p>
            <div className="saved-summary">
              <h4>{vehicleName(car.facts)}</h4>
              <VehiclePhoto facts={car.facts} />
              <p>
                {money(car.facts.price)} USD ·{" "}
                {car.facts.mileage.toLocaleString()} miles ·{" "}
                {car.facts.availability}
              </p>
              <p>
                {car.description || "Customers will see the vehicle details above. A description is optional."}
              </p>
            </div>
            {dirty && (
              <div className="notice">
                <p>Save your changes before approving this revision.</p>
                <button disabled={busy} onClick={() => run(async () => {
                  await saveDraft();
                  notify("Changes saved. Review and approve this revision.");
                })}>Save changes for review</button>
              </div>
            )}
            <label className="checkbox">
              <input
                type="checkbox"
                checked={approved}
                disabled={busy || dirty || !isOwner}
                onChange={(e) => setApproved(e.target.checked)}
              />
              I reviewed the saved revision and approve these facts and
              description.
            </label>
            <div className="actions">
              <button
                className="primary"
                disabled={busy || dirty || !approved || !isOwner}
                onClick={() =>
                  run(async () => {
                    await api("/listings/" + car.id + "/publish", "POST", {
                      expected_revision: car.revision,
                      confirm_approval: true,
                    });
                    onSaved(await api("/listings/" + car.id));
                    await refresh();
                    notify(
                      "Approved revision published. Customers can now see it.",
                    );
                  })
                }
              >
                Publish approved revision
              </button>
              {car.published_revision !== null && (
                <a
                  className="button primary"
                  target="_blank"
                  rel="noreferrer"
                  href={"/listing/" + car.id}
                >
                  View public page ↗
                </a>
              )}
            </div>
          </>
        ) : (
          <button disabled={busy} onClick={() => run(async () => {
            await saveDraft();
            notify("Draft saved. Review and approve it here.");
          })}>Save listing for review</button>
        )}
      </section>
      {car && (
        <details className="danger-zone">
          <summary>Listing management</summary>
          <p>
            Unpublish hides this listing. Delete permanently removes its saved
            facts, public page, vehicle-specific inquiries and linked vehicle AI history. Saved shopping consultations retain their submitted details.
          </p>
          <div className="actions">
            {car.published_revision !== null && (
              <button
                disabled={busy || !isOwner}
                onClick={() =>
                  run(async () => {
                    await api("/listings/" + car.id + "/unpublish", "POST");
                    onSaved(await api("/listings/" + car.id));
                    await refresh();
                    notify("Listing unpublished.");
                  })
                }
              >
                Unpublish
              </button>
            )}
            <button
              className="danger"
              disabled={busy || !isOwner}
              onClick={() => {
                if (
                  window.confirm(
                    `Delete ${vehicleName(car.facts)} permanently? Its vehicle-specific inquiries and linked vehicle AI history will also be deleted. Shopping consultations retain their submitted snapshots.`,
                  )
                )
                  run(async () => {
                    await api("/listings/" + car.id, "DELETE");
                    onDeleted();
                    await refresh();
                    notify("Listing deleted.");
                  });
              }}
            >
              Delete listing
            </button>
          </div>
        </details>
      )}
    </div>
  );
}
