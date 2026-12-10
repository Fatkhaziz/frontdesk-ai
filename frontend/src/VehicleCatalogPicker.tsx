import { useState } from "react";
import { bundledPhoto } from "./VehiclePhoto";
import type { Api, CatalogPhoto, Facts, Run } from "./domain";

type MenuItem = { value: string; text: string };
type Configuration = { id: number; label: string };
type CatalogFacts = Pick<Facts, "epa_vehicle_id" | "mpg_combined" | "mpge_combined" | "fuel_type" | "drivetrain" | "transmission"> & {
  catalog_year: number;
  catalog_make: string;
  catalog_model: string;
};

const newestYear = new Date().getFullYear() + 1;
const years = Array.from({ length: newestYear - 1983 }, (_, index) => newestYear - index);

export default function VehicleCatalogPicker({ api, run, busy, onSelect }: {
  api: Api;
  run: Run;
  busy: boolean;
  onSelect: (facts: Partial<Facts>) => void;
}) {
  const [year, setYear] = useState("");
  const [make, setMake] = useState("");
  const [model, setModel] = useState("");
  const [choice, setChoice] = useState("");
  const [makes, setMakes] = useState<MenuItem[]>([]);
  const [models, setModels] = useState<MenuItem[]>([]);
  const [configurations, setConfigurations] = useState<Configuration[]>([]);

  function query(values: Record<string, string>) {
    return new URLSearchParams(values).toString();
  }

  return <fieldset className="vehicle-catalog" disabled={busy}>
    <legend>Find a vehicle in the EPA catalog</legend>
    <div className="field-grid">
      <label>Catalog year
        <select value={year} onChange={(event) => {
          const nextYear = event.target.value;
          setYear(nextYear);
          setMake("");
          setModel("");
          setChoice("");
          setMakes([]);
          setModels([]);
          setConfigurations([]);
          if (nextYear) run(async () => setMakes(await api("/vehicle-specs/makes?" + query({ year: nextYear }))));
        }}>
          <option value="">Choose year</option>
          {years.map((entry) => <option key={entry}>{entry}</option>)}
        </select>
      </label>
      <label>Catalog make
        <select disabled={!makes.length} value={make} onChange={(event) => {
          const nextMake = event.target.value;
          setMake(nextMake);
          setModel("");
          setChoice("");
          setModels([]);
          setConfigurations([]);
          if (nextMake) run(async () => setModels(await api("/vehicle-specs/models?" + query({ year, make: nextMake }))));
        }}>
          <option value="">Choose make</option>
          {makes.map((item) => <option key={item.value} value={item.value}>{item.text}</option>)}
        </select>
      </label>
      <label>Catalog model
        <select disabled={!models.length} value={model} onChange={(event) => {
          const nextModel = event.target.value;
          setModel(nextModel);
          setChoice("");
          setConfigurations([]);
          if (nextModel) run(async () => setConfigurations(await api("/vehicle-specs/options?" +
            query({ year, make, model: nextModel }))));
        }}>
          <option value="">Choose model</option>
          {models.map((item) => <option key={item.value} value={item.value}>{item.text}</option>)}
        </select>
      </label>
      <label>Trim or EPA configuration
        <select disabled={!configurations.length} value={choice} onChange={(event) => {
          const id = event.target.value;
          setChoice("");
          if (id) run(async () => {
            const { catalog_year, catalog_make, catalog_model, ...specs }: CatalogFacts = await api("/vehicle-specs/" + id);
            const vehicle = { year: catalog_year, make: catalog_make, model: catalog_model };
            let photo: CatalogPhoto | null = null;
            if (!bundledPhoto(vehicle)) {
              photo = await api("/vehicle-specs/photo?" + query({ year: String(catalog_year),
                make: catalog_make, model: catalog_model })).catch(() => null);
            }
            onSelect({ ...vehicle, ...specs, catalog_photo: photo });
            setChoice(id);
          });
        }}>
          <option value="">Choose engine and transmission</option>
          {configurations.map((item) => <option key={item.id} value={item.id}>{item.label}</option>)}
        </select>
      </label>
    </div>
    <small>Choosing a configuration fills the available EPA specs and shows a representative photo when available. You can also enter vehicle details manually.</small>
    {year && !busy && !makes.length && <p>No makes loaded for this year. Choose a different year or enter vehicle details manually.</p>}
    {model && !busy && !configurations.length && <p>No matching configurations loaded. You can enter the details manually.</p>}
  </fieldset>;
}
