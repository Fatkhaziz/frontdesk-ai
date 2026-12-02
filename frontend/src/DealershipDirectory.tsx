import { useEffect, useState } from "react";
import type { Api } from "./domain";
import Icon from "./Icon";

type Dealership = {
  id: string;
  name: string;
  about: string;
  listing_count: number;
};

export default function DealershipDirectory({ api }: { api: Api }) {
  const [dealerships, setDealerships] = useState<Dealership[] | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    api("/shop").then(setDealerships).catch(() => setFailed(true));
  }, []);

  return (
    <div className="dealership-directory">
      <div className="directory-heading">
        <h1>Explore dealerships</h1>
        <p className="lead">Choose a dealership to browse its inventory, compare vehicles, or ask for help finding a fit.</p>
      </div>
      {failed ? (
        <p className="notice error-notice" role="alert">Dealerships could not be loaded. Please reload to try again.</p>
      ) : dealerships === null ? (
        <p role="status">Loading dealerships…</p>
      ) : dealerships.length === 0 ? (
        <p className="empty">No dealerships have published a profile or inventory yet.</p>
      ) : (
        <div className="directory-grid">
          {dealerships.map((dealer) => (
            <section key={dealer.id} className="directory-card">
              <div>
                <h2>{dealer.name}</h2>
                <p className="muted">{dealer.about || "Browse this dealership’s published inventory."}</p>
              </div>
              <div className="directory-card-actions">
                <span>{dealer.listing_count} {dealer.listing_count === 1 ? "published vehicle" : "published vehicles"}</span>
                <a className="button primary" aria-label={`Explore ${dealer.name}`} href={`/shop/${encodeURIComponent(dealer.id)}`}>
                  Explore dealership <Icon name="arrow" />
                </a>
              </div>
            </section>
          ))}
        </div>
      )}
    </div>
  );
}
