import { useEffect, useState, useRef } from 'react';
import VehiclePhoto from './VehiclePhoto';
import { Api, Config, Facts, money, vehicleName } from './domain';
export default function PublicListing({ id, api, config }: {
    id: string;
    api: Api;
    config: Config;
}) {
    const [listing, setListing] = useState<{
        facts: Facts;
        description: string;
        shop_url?: string;
        business_name: string;
    } | null>(null), [error, setError] = useState('');
    const [question, setQuestion] = useState(''), [messages, setMessages] = useState<{
        question: string;
        answer: string;
    }[]>([]);
    const [busy, setBusy] = useState(false), [handoff, setHandoff] = useState(''), [contact, setContact] = useState(''), [notice, setNotice] = useState('');
    const requestKey = useRef(crypto.randomUUID());
    useEffect(() => { api('/public/' + id).then(setListing).catch(() => setError('This listing is unavailable. It may have been removed from sale.')); }, [id]);
    async function ask(e: React.FormEvent) {
        e.preventDefault();
        if (busy || !question.trim())
            return;
        setBusy(true);
        setError('');
        setNotice('');
        setHandoff('');
        try {
            const q = question.trim();
            const result = await api('/public/' + id + '/questions', 'POST', { question: q });
            setMessages(m => [...m, { question: q, answer: result.answer }]);
            setQuestion('');
            if (result.handoff) {
                setHandoff(q);
                requestKey.current = crypto.randomUUID();
            }
        }
        catch {
            setError('We could not check the approved facts. You can send your question to staff.');
            setHandoff(question.trim());
        }
        finally {
            setBusy(false);
        }
    }
    return <>{error && <p role="alert" className="notice">{error}</p>}{listing ? <>
  {listing.shop_url && <p><a href={listing.shop_url}>← Back to {listing.business_name}</a></p>}
  <div className="public-hero">
    <h1>{vehicleName(listing.facts)}</h1>
    <div className="price">{money(listing.facts.price)} <small>USD</small></div>
    <div className="vehicle-meta">
      <span>{listing.facts.mileage.toLocaleString()} miles</span>
      <span className={listing.facts.synthetic ? "badge" : "badge green"}>
        {listing.facts.synthetic ? "Sample listing" : listing.facts.availability}
      </span>
    </div>
  </div>
  <div className="public-layout"><section>
    <h2>Vehicle details</h2>
    <VehiclePhoto facts={listing.facts} />
    <p className="description">{listing.facts.synthetic ? 'Price and mileage are illustrative.' : listing.description}</p>
    <dl className="specs">
      <div><dt>Model year</dt><dd>{listing.facts.year}</dd></div>
      <div><dt>Mileage</dt><dd>{listing.facts.mileage.toLocaleString()} miles</dd></div>
      {listing.facts.seats && <div><dt>Seats</dt><dd>{listing.facts.seats}</dd></div>}
      {listing.facts.fuel_type && <div><dt>Fuel</dt><dd>{listing.facts.fuel_type.replaceAll('_', ' ')}</dd></div>}
      {listing.facts.mpg_combined && <div><dt>Combined MPG</dt><dd>{listing.facts.mpg_combined}</dd></div>}
      {listing.facts.mpge_combined && <div><dt>Combined MPGe</dt><dd>{listing.facts.mpge_combined}</dd></div>}
      {listing.facts.drivetrain && <div><dt>Drivetrain</dt><dd>{listing.facts.drivetrain.toUpperCase()}</dd></div>}
    </dl>
    {listing.facts.epa_vehicle_id && <p><a href={`https://www.fueleconomy.gov/feg/Find.do?action=sbs&id=${listing.facts.epa_vehicle_id}`} target="_blank" rel="noreferrer">FuelEconomy.gov estimate</a></p>}
  </section>
  <section className="chat"><h2>Ask about this vehicle</h2><p>Get an answer about price or mileage from the published listing.</p><p className="privacy">{config.questionMode === 'ai' ? 'Questions are processed by xAI. ' : ''}Use the staff inquiry form to share contact details.</p>
   <div className="conversation" role="log" aria-live="polite">{messages.length === 0 && <p className="empty">Try “What is the price?” or “How many miles does it have?”</p>}{messages.map((m, i) => <div key={i}><p className="bubble customer"><strong>You</strong>{m.question}</p><p className="bubble assistant"><strong>Vehicle assistant</strong>{m.answer}</p></div>)}</div>
   <form onSubmit={ask}><label>Your question<input value={question} maxLength={1000} onChange={e => setQuestion(e.target.value)}/></label><button className="primary" disabled={busy || !question.trim()}>{busy ? 'Checking approved facts…' : 'Ask question'}</button></form>
   {handoff && <form className="handoff" onSubmit={async (e) => { e.preventDefault(); if (busy)
            return; setBusy(true); setError(''); try {
            await api('/public/' + id + '/inquiries', 'POST', { contact: contact.trim(), message: handoff, request_key: requestKey.current });
            setHandoff('');
            setContact('');
            setNotice('Your inquiry has reached the dealership’s staff inbox. Staff can follow up using the contact you provided.');
        }
        catch {
            setError('Your inquiry was not saved. Please try again.');
        }
        finally {
            setBusy(false);
        } }}><h3>Let our staff help</h3><p>Question: {handoff}</p><label>Your email or phone<input required minLength={3} maxLength={300} value={contact} onChange={e => setContact(e.target.value)}/></label><small>Your contact details go to the dealership’s staff inbox.</small><button disabled={busy || contact.trim().length < 3} className="primary">Send inquiry to staff</button></form>}
   {notice && <p role="status" className="notice success">{notice}</p>}
  </section></div>
 </> : !error && <p role="status">Loading vehicle…</p>}</>;
}
